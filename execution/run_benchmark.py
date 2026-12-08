"""
Benchmark execution harness for SimForge.

Orchestrates:
1. Loading run specifications
2. Validating scenario bundles
3. Running adapters to generate engine inputs
4. Executing simulations
5. Collecting outputs and computing metrics

Usage:
    python -m execution.run_benchmark runspecs/benchmark_small.yaml
    python -m execution.run_benchmark runspecs/benchmark_small.yaml --dry-run
    python -m execution.run_benchmark runspecs/benchmark_small.yaml --scenario chicago_1k_car
"""

import hashlib
import json
import os
import shutil
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional
import logging

from execution.cli_format import format_error_oneline as _format_error_oneline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    stream=sys.stdout,
    force=True,
)
logger = logging.getLogger(__name__)


# Every engine_options key a runspec may set, per engine. A misspelled key
# (say "end_time" for "end_time_s") would otherwise be ignored and the cell
# would quietly run on defaults, so run_single fails the cell instead.
_KNOWN_ENGINE_OPTIONS: Dict[str, frozenset] = {
    # end_time_s overrides the scenario end; sumo_args are appended to the
    # sumo command line as given.
    "sumo": frozenset({"end_time_s", "sumo_args"}),
    # See adapters.matsim.MATSimConfig for what each one does.
    "matsim": frozenset({
        "iterations", "heap_gb", "end_time_s", "qsim_params",
        "link_capacity_tau_s", "end_link_mode",
        "strategies", "max_plan_memory", "innovation_off_fraction", "write_interval",
    }),
    "dtalite": frozenset({
        "iterations", "column_updating_iterations", "simulation_output",
    }),
}

# Part of every prepared-input cache key. Bump it when an adapter starts
# writing different prepared files for the same bundle, so a cache built by
# older code gets rebuilt rather than reused. "2026-09-28-route-end": MATSim
# trips now end on the shared route's last link (end_link_mode "route").
# "2026-10-20-fastest-routes": the shared routes are fastest free-flow
# routes instead of fewest-link BFS routes. "2026-10-22-route-connections":
# SUMO's net.net.xml carries a connection for every route move (U-turns
# included) and prep fails if one is missing.
_PREP_VERSION = "2026-10-22-route-connections"


def _matsim_config_from_options(opts: Optional[dict]):
    """Build the MATSimConfig a runspec's engine_options ask for."""
    from adapters.matsim import MATSimConfig
    opts = opts or {}
    kwargs = {
        "iterations": opts.get("iterations", 0),
        "java_heap_gb": opts.get("heap_gb", 4),
    }
    if "end_time_s" in opts:
        kwargs["end_time_s"] = int(opts["end_time_s"])
    if "qsim_params" in opts:
        kwargs["qsim_params"] = dict(opts["qsim_params"])
    if "link_capacity_tau_s" in opts:
        tau = opts["link_capacity_tau_s"]
        kwargs["link_capacity_tau_s"] = None if tau is None else float(tau)
    if "end_link_mode" in opts:
        kwargs["end_link_mode"] = opts["end_link_mode"]
    # Replanning (all run-time options, so none goes into the prep cache key).
    if "strategies" in opts:
        kwargs["strategies"] = [(str(n), float(w)) for n, w in opts["strategies"]]
    if "max_plan_memory" in opts:
        kwargs["max_plan_memory"] = int(opts["max_plan_memory"])
    if "innovation_off_fraction" in opts:
        kwargs["innovation_off_fraction"] = float(opts["innovation_off_fraction"])
    if "write_interval" in opts:
        kwargs["write_interval"] = int(opts["write_interval"])
    return MATSimConfig(**kwargs)


def _prep_fingerprint(engine: str, opts: Optional[dict]) -> str:
    """The engine options that change the prepared input files, as a string.

    Only these belong in the cache key: options applied at run time (the
    SUMO command line, MATSim's per-cell config.xml) never touch the cache.
    """
    opts = opts or {}
    keyed: Dict[str, object] = {"prep_version": _PREP_VERSION}
    if engine == "matsim":
        tau = opts.get("link_capacity_tau_s")
        keyed["link_capacity_tau_s"] = None if tau is None else float(tau)
        keyed["end_link_mode"] = opts.get("end_link_mode", "route")
    return json.dumps(keyed, sort_keys=True)


@dataclass
class RunResult:
    """Result of a single simulation run.

    Three timing fields, all in seconds:
      • runtime_s     : back-compat alias for engine_wall_s. The thesis tools
                        (analyze_benchmark, generate_plots) key off this.
      • engine_wall_s : the engine subprocess only (mobsim / assignment).
                        The thesis study's Chapter 5 runtime tables cite it.
      • cell_wall_s   : the full per-cell wall: adapter prep (including the
                        per-trip routing when not cached) + engine subprocess + output
                        parse. Adds up to the harness "Wall time" total.
    """
    scenario: str                       # Base scenario name (e.g. "chicago_1k_car")
    engine: str                         # "sumo", "matsim", "dtalite"
    mode: str                           # "micro" or "meso"
    seed: int
    repeat_index: int                   # 0-based
    status: str                         # "success", "failed", "timeout"
    runtime_s: float                    # engine subprocess only (back-compat)
    output_dir: Path
    tripinfo_path: Optional[Path] = None
    error_message: Optional[str] = None
    metrics: dict = field(default_factory=dict)
    engine_wall_s: float = 0.0          # engine subprocess only (== runtime_s on success)
    cell_wall_s: float = 0.0            # full per-cell wall (prep + engine + parse)

    @property
    def scenario_id(self) -> str:
        """Composite unique ID: <scenario>_<engine>_<mode>."""
        return f"{self.scenario}_{self.engine}_{self.mode}"

    @property
    def repeat(self) -> int:
        """1-based repeat number for display/compat with run.py output."""
        return self.repeat_index + 1

    def to_dict(self) -> dict:
        return {
            "scenario": self.scenario,
            "scenario_id": self.scenario_id,
            "engine": self.engine,
            "mode": self.mode,
            "seed": self.seed,
            "repeat": self.repeat,
            "repeat_index": self.repeat_index,
            "status": self.status,
            "runtime_s": self.runtime_s,
            "wall_time_s": self.runtime_s,
            "engine_wall_s": self.engine_wall_s,
            "cell_wall_s": self.cell_wall_s,
            "output_dir": str(self.output_dir),
            "tripinfo_path": str(self.tripinfo_path) if self.tripinfo_path else None,
            "error_message": self.error_message,
            "metrics": self.metrics,
        }


@dataclass
class BenchmarkResult:
    """Aggregated results from a benchmark run."""
    runspec_name: str
    started_at: str
    completed_at: str
    total_runs: int
    successful_runs: int
    failed_runs: int
    results: list[RunResult] = field(default_factory=list)

    @property
    def summary(self) -> dict:
        return {
            "total": self.total_runs,
            "completed": self.successful_runs,
            "failed": self.failed_runs,
        }

    def to_dict(self) -> dict:
        return {
            "runspec_name": self.runspec_name,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "total_runs": self.total_runs,
            "successful_runs": self.successful_runs,
            "failed_runs": self.failed_runs,
            "summary": self.summary,
            "results": [r.to_dict() for r in self.results]
        }

    def save(self, path: Path) -> None:
        """Save results to JSON file."""
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2)


class BenchmarkHarness:
    """The main benchmark execution harness.

    `output_base` decides where every artefact lands: per-cell engine output
    at ``<output_base>/<scenario_id>/<engine>/<mode>/seed_<N>/`` and the
    aggregate JSON at ``<output_base>/benchmark_results_<runspec>.json``.

    Pass ``output_base`` to override the runspec's ``output_dir:`` field, for
    instance when a SLURM sbatch fans out parallel-by-scenario workers and
    each needs its own per-scenario output dir so the JSONs don't collide.
    Pass ``None`` (the default) to use the runspec's ``output_dir`` instead.
    """

    def __init__(self, output_base: Path | None = None):
        # When output_base is provided here (typically from `--output` on the
        # CLI), it is the source of truth and run_benchmark() must NOT
        # overwrite it with the runspec's value. Tracked via the explicit flag.
        self._explicit_output = output_base is not None
        self.output_base = Path(output_base) if output_base else Path("runs")
        self.output_base.mkdir(parents=True, exist_ok=True)

        # Phase 14: canonical-routes cache, keyed by bundle_hash so a
        # single harness call across the SUMO + MATSim adapters runs
        # the routing once. On-disk JSONL persistence via
        # ``adapters.common.canonical_routes`` survives harness restarts
        # too; the in-memory dict is just a fast path for the second adapter
        # within the same process.
        self._canonical_routes_cache: Dict[str, Dict[str, List[str]]] = {}

    # -- Prep cache (Phase 12+) -------------------------------------------
    #
    # `prepare_<engine>_inputs` does per-trip routing on the canonical
    # node graph (fastest path since 2026-10; BFS before, which the timings
    # below describe) as part of converting a SimForge bundle to engine-native
    # format. For 1K-trip bundles that's ~30 s; for 50K-trip bundles on a
    # 159K-node network it can run ~10 hours. The routes are deterministic
    # given (scenario, engine): they don't depend on seed, mode, or run
    # number, so benchmarks used to repeat the whole routing cost N times for
    # N reps. At N=5 reps across 3 engines that's 15x the inherent cost.
    #
    # The cache stores prepared inputs at:
    #     <output_base>/.cache/<scenario_id>/<engine>/
    # First call to `_ensure_prepared_cache` for each (scenario, engine)
    # populates it; subsequent calls return immediately. Per-cell run dirs
    # are populated by `_mirror_cache_to_run_dir`, which hardlinks from
    # the cache (falling back to copy on cross-filesystem errors). Hard-
    # links keep total disk use ~the same as a single prepped dir
    # regardless of repeat count.
    #
    # Seed dependencies: SUMO and DTALite consume `seed` only at run time
    # (`--seed` flag / settings.yml RNG), so their entire prep is cache-
    # safe. MATSim writes the seed into `config.xml`'s
    # `global.randomSeed` param; that one file is regenerated per cell
    # in `_mirror_cache_to_run_dir` after the hardlink mirror so each
    # rep gets its own seed.
    # ---------------------------------------------------------------------

    def _scoped_base(self, scenario_id: str) -> Path:
        """Where (per-cell + per-cache) artefacts for ``scenario_id`` live.

        Phase 12.2: when ``output_base`` already ends in the scenario name
        (the usual case for parallel-by-scenario sbatch wrappers that pass
        ``--output runs/<runspec>/<scenario>`` per worker), collapse the
        otherwise doubly-nested path. So instead of:

            runs/<runspec>/<scenario>/<scenario>/<engine>/<mode>/seed_<N>/

        we get:

            runs/<runspec>/<scenario>/<engine>/<mode>/seed_<N>/

        Otherwise (single ``--output`` for a multi-scenario run, or no
        override at all so output_base = ``runs/`` from the runspec)
        the scenario_id segment is still inserted to keep scenarios
        distinct under the shared output_base.
        """
        if self.output_base.name == scenario_id:
            return self.output_base
        return self.output_base / scenario_id

    @staticmethod
    def _bundle_hash(scenario_path: Path) -> str:
        """SHA-256 of the bundle's manifest.xml, a cheap proxy for "did the
        canonical bundle change since the last prep". manifest.xml carries a
        SHA-256 of every other canonical file, so any data change flows into
        manifest.xml and therefore into this hash. Returns an empty string
        when the bundle has no manifest (synthetic or partial bundles), and
        then the cache is best-effort and won't invalidate.
        """
        manifest = Path(scenario_path) / "manifest.xml"
        if not manifest.is_file():
            return ""
        return hashlib.sha256(manifest.read_bytes()).hexdigest()

    @staticmethod
    def _bfs_worker_count() -> int:
        """How many subprocesses canonical_routes should spawn for routing.

        Prefers ``SLURM_CPUS_PER_TASK`` (the SBATCH-allocated CPU count) so
        Cardinal/Pitzer jobs use exactly the cores they reserved. For local
        dev it falls back to ``os.cpu_count() - 1`` (leaving one core for the
        OS and the progress UI). Capped at 32, since past that the per-worker
        init cost dominates on our typical bundle sizes.
        """
        env = os.environ.get("SLURM_CPUS_PER_TASK")
        if env and env.isdigit():
            return max(1, min(32, int(env)))
        cpu = os.cpu_count() or 1
        return max(1, min(32, cpu - 1)) if cpu > 1 else 1

    @staticmethod
    def _canonical_routes_cache_root() -> Path:
        """Phase 14.13: global, content-addressable canonical-routes cache.

        Hoisted from the per-output-dir ``<scoped_base>/.canonical_routes/``
        (Phase 14.4-14.12 behaviour) to a single shared location
        ``cache/canonical_routes/``. The cache filename itself is a
        SHA256 hash of (network.xml + demand.csv + feasible_trip_ids),
        so identical inputs map to one cache file regardless of which
        runspec/output dir invokes the routing.

        Before the hoist (Phase 14.4-14.12): the SUMO micro pilot
        running in ``runs/pilots/chicago_200k_sumo_micro/`` would miss
        the cache built earlier in ``runs/benchmark_large/chicago_200k_car/``
        and pay a redundant cold routing pass (~3 h on chicago_200k tier with the v1 BFS;
        empirically measured on Cardinal job 9980007). After the hoist:
        any future run of the same scenario hits the existing cache.

        Matches the existing ``cache/<type>/[<scope>/]<filename>`` layout
        used by ``cache/census/``, ``cache/tiger_roads/``,
        ``cache/osm_ways/``, ``cache/events/``.
        """
        return Path("cache") / "canonical_routes"

    def _migrate_legacy_canonical_routes_cache(
        self, scenario_id: str, target_root: Path,
    ) -> None:
        """Phase 14.13: move any pre-hoist cache files for this scenario to
        the global location. Idempotent: a no-op if the target already has
        the file. Logs each move at WARNING so the operator sees the one-time
        migration.

        It looks at ``<scoped_base>/.canonical_routes/canonical_routes_*.jsonl``
        and moves each file (keeping its content-hash name) into
        ``cache/canonical_routes/``. It uses ``rename``, so the move is atomic
        and costs O(directory entry), not O(file size), which matters because
        the cache file can be GB-scale.
        """
        legacy_root = self._scoped_base(scenario_id) / ".canonical_routes"
        if not legacy_root.is_dir():
            return
        target_root.mkdir(parents=True, exist_ok=True)
        for legacy_file in sorted(legacy_root.glob("canonical_routes_*.jsonl")):
            target_file = target_root / legacy_file.name
            if target_file.exists():
                # Global cache already has this content-hash; the
                # legacy file is redundant. Leave it in place rather
                # than deleting, so a human can verify before manual
                # cleanup if anything looks off.
                continue
            try:
                legacy_file.rename(target_file)
                logger.warning(
                    "[routes] migrated   : %s -> %s (Phase 14.13 cache hoist)",
                    legacy_file, target_file,
                )
            except OSError as e:
                # A cross-filesystem rename can fail; we'd fall back to
                # copy + delete, but never block the routing over it. If the
                # migration fails, the cache miss just triggers a recompute,
                # which is correct, if slow.
                logger.warning(
                    "[routes] migration failed (%s): %s -> %s",
                    type(e).__name__, legacy_file, target_file,
                )

    def _canonical_routes_for(
        self,
        scenario_path: Path,
        scenario_id: str,
    ) -> Dict[str, List[str]]:
        """Compute (or recall) the canonical shared routes for a scenario.

        Phase 14: SUMO and MATSim both need per-trip paths through the
        canonical network (fastest at free flow since 2026-10; BFS before).
        Before Phase 14 each adapter ran its own routing,
        paying the full cost twice per scenario. This helper runs the routes
        once and memoizes them by bundle hash, so the second adapter (say
        MATSim after SUMO) gets the dict from memory instead of redoing the
        routing.

        Phase 14.5 spreads the routing across the SBATCH-allocated CPUs via
        ``multiprocessing.Pool``, roughly 12-15x faster at 16 cores, with
        determinism intact (Pool.imap order + sorted chunks).

        ``compute_canonical_routes`` handles cross-process persistence: it
        also writes the result to a JSONL under ``cache/canonical_routes/``
        (Phase 14.13 hoisted this from the per-output-dir
        ``<scoped_base>/.canonical_routes/`` to a global content-addressable
        cache, so every run of a scenario shares one cache regardless of
        output dir). The next harness call (a later sbatch, a pilot, a micro
        re-run) reads it back from disk in seconds.

        DTALite skips all of this: its UE assignment finds its own paths, so
        the SimForge shared routing doesn't apply to it.
        """
        from adapters.common.canonical_routes import (
            compute_canonical_routes_for_scenario,
        )
        bundle_hash = self._bundle_hash(scenario_path)
        cached = self._canonical_routes_cache.get(bundle_hash)
        if cached is not None:
            return cached

        cache_root = self._canonical_routes_cache_root()
        self._migrate_legacy_canonical_routes_cache(scenario_id, cache_root)
        workers = self._bfs_worker_count()
        # WARNING level so the routing-prep banner is visible without
        # --verbose (mirrors the existing convention in
        # adapters/common/canonical_routes.py: routing lifecycle events
        # are always-on, INFO is reserved for verbose-only chatter).
        logger.warning(
            "[routes] start      : scenario=%s workers=%d cache=%s",
            scenario_id, workers, cache_root,
        )
        routes = compute_canonical_routes_for_scenario(
            scenario_dir=scenario_path,
            workers=workers,
            cache_root=cache_root,
            supported_modes={"car"},
        )
        self._canonical_routes_cache[bundle_hash] = routes
        return routes

    def _ensure_prepared_cache(
        self,
        scenario_path: Path,
        scenario_id: str,
        engine: str,
        engine_options: Optional[dict],
    ) -> Path:
        """Run prepare_*_inputs once per (scenario, engine) into a cache dir.

        The cache invalidates when the bundle's manifest.xml SHA changes, so
        if you regenerate ``scenarios/<scenario>/`` and reuse the same
        ``--output``, the next call here wipes the stale cache and re-preps on
        its own. No manual ``rm -rf .cache`` needed.

        Phase 14+: for SUMO and MATSim, the canonical shared routes are computed
        once per scenario (via ``_canonical_routes_for``) and handed to each
        adapter's prepare function, which then skips its own inline routing.
        DTALite ignores them and runs its own UE assignment.
        """
        cache_dir = self._scoped_base(scenario_id) / ".cache" / engine
        sentinel = cache_dir / ".prepared"
        bundle_hash = self._bundle_hash(scenario_path)
        # The key also carries the prep-relevant engine options and the
        # adapter prep version, so a different MATSim capacity or end-link
        # mode, or a cache written by older adapter code, forces a rebuild.
        cache_key = f"{bundle_hash}\n{_prep_fingerprint(engine, engine_options)}"

        if sentinel.is_file():
            cached_key = sentinel.read_text().strip()
            if cached_key == cache_key:
                return cache_dir
            # The bundle, the prep options or the adapter prep version no
            # longer match what the cache was built from. Wipe and re-prep so
            # we don't serve stale prepped inputs.
            logger.info(
                "Cache stale for %s/%s (bundle, prep options or prep version "
                "changed); rebuilding",
                scenario_id, engine,
            )
            shutil.rmtree(cache_dir, ignore_errors=True)

        cache_dir.mkdir(parents=True, exist_ok=True)
        opts = engine_options or {}

        # Phase 14: compute the shared canonical routes once per scenario
        # before the adapter prep step. Only SUMO and MATSim care; DTALite
        # finds its own paths.
        canonical_routes: Optional[Dict[str, List[str]]] = None
        if engine in ("sumo", "matsim"):
            canonical_routes = self._canonical_routes_for(scenario_path, scenario_id)

        if engine == "matsim":
            from adapters.matsim import prepare_matsim_inputs
            cfg = _matsim_config_from_options(opts)
            # The seed in the cached config.xml is a placeholder; every cell
            # rewrites config.xml with its own in _mirror_cache_to_run_dir.
            prepare_matsim_inputs(
                scenario_path, cache_dir, cfg, random_seed=42,
                canonical_routes=canonical_routes,
            )
        elif engine == "dtalite":
            from adapters.dtalite import prepare_dtalite_inputs, DTALiteConfig
            cfg = DTALiteConfig(
                iterations=opts.get("iterations", 5),
                column_updating_iterations=opts.get(
                    "column_updating_iterations", 5
                ),
                simulation_output=opts.get("simulation_output", 1),
            )
            prepare_dtalite_inputs(scenario_path, cache_dir, cfg)
        elif engine == "sumo":
            # The `seed` arg to prepare_sumo_inputs goes unused; SUMO takes
            # the seed at run time via the --seed flag.
            self.prepare_sumo_inputs(
                scenario_path, cache_dir, seed=0,
                canonical_routes=canonical_routes,
            )
        else:
            raise ValueError(f"Unknown engine for cache prep: {engine}")

        # Write the cache key into the sentinel so subsequent calls can
        # detect a regenerated bundle or changed prep options and rebuild
        # instead of serving stale.
        sentinel.write_text(cache_key)
        logger.info(
            "Prepared %s inputs cached at %s (subsequent reps will reuse)",
            engine, cache_dir,
        )
        return cache_dir

    def _mirror_cache_to_run_dir(
        self,
        cache_dir: Path,
        run_dir: Path,
        engine: str,
        seed: int,
        engine_options: Optional[dict],
    ) -> None:
        """Hardlink (or copy) cache contents into the cell's run dir.

        For MATSim, the per-cell ``config.xml`` is rewritten with the
        cell's seed *after* the mirror, since that's the only seed-
        dependent file in MATSim's prepared inputs.
        """
        run_dir.mkdir(parents=True, exist_ok=True)
        for src in cache_dir.rglob("*"):
            if src.name == ".prepared":
                continue
            rel = src.relative_to(cache_dir)
            dst = run_dir / rel
            if src.is_dir():
                dst.mkdir(parents=True, exist_ok=True)
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            if dst.exists() or dst.is_symlink():
                dst.unlink()
            try:
                os.link(src, dst)
            except OSError:
                shutil.copy2(src, dst)

        if engine == "matsim":
            from adapters.matsim.matsim_adapter import build_matsim_config_xml
            cfg = _matsim_config_from_options(engine_options)
            config_xml = build_matsim_config_xml(
                cfg,
                network_file="network.xml",
                plans_file="plans.xml",
                vehicles_file="vehicles.xml",
                output_dir="./output",
                random_seed=seed,
            )
            config_path = run_dir / "config.xml"
            if config_path.exists():
                # Break the hardlink to the cache before writing per-cell.
                config_path.unlink()
            config_path.write_text(config_xml, encoding="utf-8")
    
    def validate_bundle(self, scenario_path: Path) -> bool:
        """Validate a canonical scenario bundle."""
        from pipeline.validation.validate_bundle import validate_bundle
        
        try:
            # validate_bundle returns True if valid, False otherwise
            # and prints errors to stdout
            valid = validate_bundle(scenario_path)
            if not valid:
                logger.error("Validation failed for %s", scenario_path)
            return valid
        except (OSError, ValueError) as e:
            logger.error("Validation error for %s: %s", scenario_path, e)
            return False
    
    def prepare_sumo_inputs(
        self,
        scenario_path: Path,
        output_dir: Path,
        seed: int,
        canonical_routes: Optional[Dict[str, List[str]]] = None,
    ) -> dict:
        """Prepare SUMO inputs from canonical bundle.

        Phase 14: passes ``canonical_routes`` (the shared routes dict)
        through to the adapter so the inline routing pass is skipped
        when the harness has pre-computed the routes.
        """
        _ = seed  # SUMO adapter handles seeds at runtime, not during input prep
        from adapters.sumo.sumo_adapter import prepare_sumo_inputs

        return prepare_sumo_inputs(
            scenario_path, output_dir,
            canonical_routes=canonical_routes,
        )
    
    def run_sumo(
        self,
        config_path: Path,
        timeout_s: int = 3600,
        seed: Optional[int] = None,
        ignore_route_errors: bool = True,
        mesoscopic: bool = False,
        end_time_s: Optional[int] = None,
        extra_args: Optional[List[str]] = None,
    ) -> tuple[bool, float, Optional[str]]:
        """Delegates to ``adapters.sumo.sumo_adapter.run_sumo``.

        Kept as a thin method on BenchmarkHarness for API back-compat;
        the real implementation lives in the adapter to satisfy the
        three-function adapter contract (`prepare_<engine>_inputs`,
        `run_<engine>`, `parse_<engine>_output`).
        """
        from adapters.sumo.sumo_adapter import run_sumo as _adapter_run_sumo
        return _adapter_run_sumo(
            config_path=config_path,
            timeout_s=timeout_s,
            seed=seed,
            ignore_route_errors=ignore_route_errors,
            mesoscopic=mesoscopic,
            end_time_s=end_time_s,
            extra_args=extra_args,
        )

    def compute_metrics(self, output_dir: Path) -> dict:
        """Compute metrics from simulation outputs (SUMO path).

        Delegates to ``adapters.sumo.sumo_adapter.parse_sumo_output``
        for consistency with the matsim/dtalite adapter contracts.
        """
        from adapters.sumo.sumo_adapter import parse_sumo_output
        return parse_sumo_output(output_dir)
    
    def run_single(
        self,
        scenario_id: str,
        scenario_path: Path,
        engine: str,
        seed: int,
        repeat_index: int,
        timeout_s: int = 3600,
        engine_options: dict = None,
        mesoscopic: bool = False
    ) -> RunResult:
        """Execute a single simulation run."""

        mode = "meso" if mesoscopic else "micro"
        # The per-cell directory has to include `mode`. Without it, sumo meso
        # and sumo micro for the same seed both write to <engine>/seed_<N>/ and
        # the second call overwrites the first's tripinfo.xml +
        # feasibility_report.json + cfgs (Phase 12).
        # _scoped_base() collapses the redundant <scenario>/<scenario>
        # doubling when output_base already ends in scenario_id (Phase 12.2).
        run_dir = self._scoped_base(scenario_id) / engine / mode / f"seed_{seed}"
        run_dir.mkdir(parents=True, exist_ok=True)

        mode_str = " (mesoscopic)" if mesoscopic else ""
        logger.info("Starting run: %s / %s / seed=%d%s", scenario_id, engine, seed, mode_str)

        # Handle different engines
        supported_engines = ["sumo", "matsim", "dtalite"]
        if engine not in supported_engines:
            return RunResult(
                scenario=scenario_id,
                engine=engine,
                mode=mode,
                seed=seed,
                repeat_index=repeat_index,
                status="failed",
                runtime_s=0,
                output_dir=run_dir,
                error_message=f"Unsupported engine: {engine}. Supported: {supported_engines}"
            )

        unknown = sorted(set(engine_options or {}) - _KNOWN_ENGINE_OPTIONS[engine])
        if unknown:
            return RunResult(
                scenario=scenario_id,
                engine=engine,
                mode=mode,
                seed=seed,
                repeat_index=repeat_index,
                status="failed",
                runtime_s=0,
                output_dir=run_dir,
                error_message=(
                    f"Unknown engine_options for {engine}: {unknown}. "
                    f"Known: {sorted(_KNOWN_ENGINE_OPTIONS[engine])}"
                ),
            )

        # Prepare inputs once per (scenario, engine) into a cache dir, then
        # mirror into this cell's run_dir. Cuts the routing cost from
        # O(N_reps * N_cells) back to O(1) per (scenario, engine). For
        # MATSim, _mirror_cache_to_run_dir rewrites config.xml with this
        # cell's seed (the one MATSim file that depends on seed).
        try:
            cache_dir = self._ensure_prepared_cache(
                scenario_path, scenario_id, engine, engine_options
            )
            self._mirror_cache_to_run_dir(
                cache_dir, run_dir, engine, seed, engine_options
            )
        except Exception as e:
            # Any adapter-prep failure becomes a failed cell, never an
            # uncaught exception that aborts the whole benchmark. The common
            # cases are OSError/ValueError/RuntimeError, but raw ET.parse calls
            # in the adapters can surface xml.etree.ElementTree.ParseError (a
            # SyntaxError subclass) and a malformed bundle can raise
            # KeyError/TypeError; catching Exception keeps one bad cell from
            # discarding every result collected so far in a long run.
            return RunResult(
                scenario=scenario_id,
                engine=engine,
                mode=mode,
                seed=seed,
                repeat_index=repeat_index,
                status="failed",
                runtime_s=0,
                output_dir=run_dir,
                error_message=f"Adapter failed: {type(e).__name__}: {e}"
            )
        
        # Find config file and run simulation based on engine
        if engine == "matsim":
            # MATSim uses config.xml
            config_path = run_dir / "config.xml"
            if not config_path.exists():
                return RunResult(
                    scenario=scenario_id,
                    engine=engine,
                    mode=mode,
                    seed=seed,
                    repeat_index=repeat_index,
                    status="failed",
                    runtime_s=0,
                    output_dir=run_dir,
                    error_message="No config.xml file generated for MATSim"
                )

            from adapters.matsim import run_matsim, parse_matsim_output
            matsim_opts = engine_options or {}
            success, runtime, error = run_matsim(
                config_path,
                timeout_s=timeout_s,
                java_heap_gb=matsim_opts.get("heap_gb", 4)
            )

            # Parse MATSim-specific metrics
            metrics = {}
            tripinfo_path = None
            if success:
                output_subdir = run_dir / "output"
                stats = parse_matsim_output(output_subdir)
                if stats:
                    metrics["travel_time"] = {
                        "mean": stats.get("mean_travel_time_s", 0),
                        "p95": stats.get("p95_travel_time_s", 0),
                        "trip_count": stats.get("trip_count", 0)
                    }
        elif engine == "dtalite":
            # DTALite reads settings.csv + node.csv + link.csv + demand.csv
            # from CWD; the adapter writes them under run_dir during
            # prepare_dtalite_inputs.
            settings_path = run_dir / "settings.csv"
            if not settings_path.exists():
                return RunResult(
                    scenario=scenario_id,
                    engine=engine,
                    mode=mode,
                    seed=seed,
                    repeat_index=repeat_index,
                    status="failed",
                    runtime_s=0,
                    output_dir=run_dir,
                    error_message="No settings.csv generated for DTALite"
                )

            from adapters.dtalite import run_dtalite, parse_dtalite_output
            dtalite_opts = engine_options or {}
            success, runtime, error = run_dtalite(
                run_dir,
                timeout_s=timeout_s,
                iterations=dtalite_opts.get("iterations", 5),
                column_updating_iterations=dtalite_opts.get(
                    "column_updating_iterations", 5
                ),
            )

            metrics = {}
            tripinfo_path = None
            if success:
                stats = parse_dtalite_output(run_dir)
                if stats is not None and stats.completed_count > 0:
                    metrics["travel_time"] = {
                        "mean": stats.mean_travel_time_s,
                        "p95": stats.p95_travel_time_s,
                        "trip_count": stats.completed_count,
                    }
        else:
            # SUMO uses .sumocfg
            config_files = list(run_dir.glob("*.sumocfg"))
            if not config_files:
                return RunResult(
                    scenario=scenario_id,
                    engine=engine,
                    mode=mode,
                    seed=seed,
                    repeat_index=repeat_index,
                    status="failed",
                    runtime_s=0,
                    output_dir=run_dir,
                    error_message="No .sumocfg file generated"
                )

            config_path = config_files[0]
            sumo_opts = engine_options or {}
            end_time_s = sumo_opts.get("end_time_s")
            success, runtime, error = self.run_sumo(
                config_path, timeout_s, seed, mesoscopic=mesoscopic,
                end_time_s=None if end_time_s is None else int(end_time_s),
                extra_args=sumo_opts.get("sumo_args"),
            )

            # Compute metrics if successful
            metrics = {}
            tripinfo_path = None
            if success:
                tripinfo_path = run_dir / "tripinfo.xml"
                if tripinfo_path.exists():
                    metrics = self.compute_metrics(run_dir)
                else:
                    tripinfo_path = None
        
        # Determine status
        # Adapters report timeouts with either "timeout" or "timed out"; match
        # both so a timed-out cell is never mislabeled as a generic failure.
        _err_lower = (error or "").lower()
        if success:
            status = "success"
        elif "timeout" in _err_lower or "timed out" in _err_lower:
            status = "timeout"
        else:
            status = "failed"

        return RunResult(
            scenario=scenario_id,
            engine=engine,
            mode=mode,
            seed=seed,
            repeat_index=repeat_index,
            status=status,
            runtime_s=runtime,
            output_dir=run_dir,
            tripinfo_path=tripinfo_path,
            error_message=error,
            metrics=metrics
        )
    
    def run_benchmark(
        self,
        runspec_path: Path,
        scenario_filter: Optional[str] = None,
        dry_run: bool = False,
        force_mesoscopic: bool = False,
        verbose: bool = False,
    ) -> BenchmarkResult:
        """
        Execute a full benchmark from a runspec file.

        Args:
            runspec_path: Path to the runspec YAML file
            scenario_filter: Only run scenarios matching this ID
            dry_run: If True, only validate and print what would run
            force_mesoscopic: If True, override runspec and use mesoscopic for all runs
            verbose: If True, route adapter INFO logs above the sticky bar

        Returns:
            BenchmarkResult with all run results
        """
        from execution.runspec import RunSpec

        runspec = RunSpec.from_file(runspec_path)
        # Honor an explicit CLI override (passed to __init__) over the
        # runspec's `output_dir:`. Without this guard, parallel-by-scenario
        # sbatchs that pass distinct --output paths all silently collapse to
        # the runspec's single value and clobber each other's aggregate JSON.
        if not self._explicit_output:
            self.output_base = Path(runspec.global_output_dir)
            self.output_base.mkdir(parents=True, exist_ok=True)

        started_at = datetime.now(timezone.utc).isoformat()
        results: list[RunResult] = []

        runs_to_execute = runspec.runs
        if scenario_filter:
            runs_to_execute = [r for r in runs_to_execute if r.scenario_id == scenario_filter]
            if not runs_to_execute:
                available = sorted({r.scenario_id for r in runspec.runs})
                print(
                    f"\n  No runs matched --scenario '{scenario_filter}'.\n"
                    f"  Available scenario ids in this runspec: {', '.join(available)}\n"
                )
                return BenchmarkResult(
                    runspec_name=runspec.name,
                    started_at=started_at,
                    completed_at=datetime.now(timezone.utc).isoformat(),
                    total_runs=0,
                    successful_runs=0,
                    failed_runs=0,
                    results=[],
                )

        total_runs = sum(r.repeats for r in runs_to_execute)
        distinct_scenarios = list(dict.fromkeys(r.scenario_id for r in runs_to_execute))
        distinct_engines = list(dict.fromkeys(r.engine for r in runs_to_execute))
        modes_used: list[str] = []
        for r in runs_to_execute:
            m = "meso" if (force_mesoscopic or r.is_mesoscopic) else "micro"
            if m not in modes_used:
                modes_used.append(m)
        distinct_repeats = sorted({r.repeats for r in runs_to_execute})

        # Matrix banner, same look as run.py
        print("\n" + "=" * 60)
        print("  SimForge Benchmark")
        print("=" * 60)
        print("\n📊 EXPERIMENTAL MATRIX:")
        print("-" * 60)
        print(f"  Runspec:   {runspec.name}")
        print(f"  Scenarios: {len(distinct_scenarios)} ({', '.join(distinct_scenarios)})")
        print(f"  Engines:   {len(distinct_engines)} ({', '.join(distinct_engines)})")
        print(f"  Modes:     {len(modes_used)} ({', '.join(modes_used)})")
        if len(distinct_repeats) == 1:
            print(f"  Repeats:   {distinct_repeats[0]}")
        else:
            print(f"  Repeats:   {distinct_repeats[0]}-{distinct_repeats[-1]} (varies per row)")
        if force_mesoscopic:
            print("  Override:  --mesoscopic (every row forced to meso)")
        if scenario_filter:
            print(f"  Filter:    --scenario {scenario_filter}")
        print("-" * 60)
        print(f"  Total:     {len(runs_to_execute)} cells × repeats = {total_runs} runs")
        print("-" * 60)

        if dry_run:
            print("\n🔍 DRY RUN MODE - No simulations will be executed")
            # Pre-validate each unique bundle once (validate_bundle prints
            # its own ✓ VALID / ✗ INVALID line); cache the result so the
            # per-row "Would run" block stays purely formatted.
            print("\n📋 Validating scenario bundles...")
            dry_validation: dict[str, bool] = {}
            for run_config in runs_to_execute:
                scenario_path = Path(run_config.scenario_path)
                if str(scenario_path) not in dry_validation:
                    dry_validation[str(scenario_path)] = self.validate_bundle(scenario_path)

            print()
            for run_config in runs_to_execute:
                scenario_path = Path(run_config.scenario_path)
                mode = "meso" if run_config.is_mesoscopic or force_mesoscopic else "micro"
                bundle_ok = dry_validation.get(str(scenario_path), False)
                marker = "✓" if bundle_ok else "✗"
                print(f"  {marker} {run_config.scenario_id}")
                print(f"      path:    {scenario_path}")
                print(f"      engine:  {run_config.engine} ({mode})")
                print(f"      repeats: {run_config.repeats}")
                print(f"      seeds:   {run_config.get_seeds()}\n")
            return BenchmarkResult(
                runspec_name=runspec.name,
                started_at=started_at,
                completed_at=datetime.now(timezone.utc).isoformat(),
                total_runs=total_runs,
                successful_runs=0,
                failed_runs=0,
                results=[]
            )

        # Pre-validate all bundles. validate_bundle() already prints its
        # own ✓ VALID / ✗ INVALID line per scenario, so we don't echo a
        # second status line here.
        print("\n📋 Validating scenario bundles...")
        validation_status: dict[str, bool] = {}
        for run_config in runs_to_execute:
            scenario_path = Path(run_config.scenario_path)
            if str(scenario_path) not in validation_status:
                validation_status[str(scenario_path)] = self.validate_bundle(scenario_path)

        print(f"\n  Output: {self.output_base}")
        print("\n" + "=" * 60)
        print("  Running Simulations")
        print("=" * 60)

        # Fixed-width columns for the per-cell rows (same as run.py).
        sc_w = max((len(s) for s in distinct_scenarios), default=1)
        eng_w = max((len(e) for e in distinct_engines), default=1)
        mode_w = max((len(m) for m in modes_used), default=4)
        cell_idx_w = len(str(max(total_runs, 1)))

        # Always route logs through print_above() so WARNING+ records
        # don't collide with the sticky bar's no-newline writes. Level
        # threshold: WARNING+ in default mode, INFO+ when --verbose.
        import logging as _logging
        from pipeline.progress import StickyProgress
        progress = StickyProgress(
            total_runs, unit="run",
            capture_logs=True,
            capture_log_level=_logging.INFO if verbose else _logging.WARNING,
            capture_log_names=("", "adapters", "adapters.sumo",
                               "adapters.matsim", "adapters.dtalite",
                               "adapters.common", "pipeline"),
        )
        progress.start()

        # The aggregate JSON path is known up front so we can checkpoint
        # partial results after every cell. A crash or interrupt partway
        # through a long multi-cell run then leaves a recoverable JSON with
        # everything completed so far, instead of losing the whole run.
        results_path = self.output_base / f"benchmark_results_{runspec.name}.json"

        def _save_partial() -> None:
            BenchmarkResult(
                runspec_name=runspec.name,
                started_at=started_at,
                completed_at=datetime.now(timezone.utc).isoformat(),
                total_runs=total_runs,
                successful_runs=sum(1 for r in results if r.status == "success"),
                failed_runs=sum(1 for r in results if r.status != "success"),
                results=results,
            ).save(results_path)

        bench_started_at = time.perf_counter()
        last_scenario: Optional[str] = None
        cell_idx = 0

        for run_config in runs_to_execute:
            scenario_path = Path(run_config.scenario_path)
            mesoscopic = force_mesoscopic or run_config.is_mesoscopic
            mode_label = "meso" if mesoscopic else "micro"
            seeds = run_config.get_seeds()
            bundle_ok = validation_status.get(str(scenario_path), False)

            for i, seed in enumerate(seeds):
                cell_idx += 1

                if run_config.scenario_id != last_scenario:
                    progress.print_above(f"\n▶ {run_config.scenario_id}")
                    last_scenario = run_config.scenario_id

                if not bundle_ok:
                    results.append(RunResult(
                        scenario=run_config.scenario_id,
                        engine=run_config.engine,
                        mode=mode_label,
                        seed=seed,
                        repeat_index=i,
                        status="failed",
                        runtime_s=0,
                        output_dir=self._scoped_base(run_config.scenario_id)
                        / run_config.engine / mode_label / f"seed_{seed}",
                        error_message="Bundle validation failed",
                    ))
                    progress.print_above(
                        f"  [{cell_idx:>{cell_idx_w}}/{total_runs}]  "
                        f"{run_config.engine:<{eng_w}}  "
                        f"{mode_label:<{mode_w}}  "
                        f"seed={seed}  "
                        f"✗  FAIL  bundle validation failed"
                    )
                    progress.advance(ok=False)
                    _save_partial()  # checkpoint after every cell
                    continue

                progress.set_label(f"{run_config.scenario_id}/{run_config.engine}/{mode_label} seed={seed}")
                cell_started_at = time.perf_counter()
                try:
                    result = self.run_single(
                        scenario_id=run_config.scenario_id,
                        scenario_path=scenario_path,
                        engine=run_config.engine,
                        seed=seed,
                        repeat_index=i,
                        timeout_s=run_config.timeout_s,
                        engine_options=run_config.engine_options,
                        mesoscopic=mesoscopic,
                    )
                except Exception as e:  # noqa: BLE001
                    # run_single already turns prep/run failures into failed
                    # RunResults; this is a last-resort guard so an unforeseen
                    # raise in one cell still can't abort the whole matrix.
                    result = RunResult(
                        scenario=run_config.scenario_id,
                        engine=run_config.engine,
                        mode=mode_label,
                        seed=seed,
                        repeat_index=i,
                        status="failed",
                        runtime_s=0,
                        output_dir=self._scoped_base(run_config.scenario_id)
                        / run_config.engine / mode_label / f"seed_{seed}",
                        error_message=f"Cell crashed: {type(e).__name__}: {e}",
                    )
                elapsed = time.perf_counter() - cell_started_at
                cell_wall_s = round(elapsed, 2)
                engine_wall_s = round(result.runtime_s or 0.0, 2)
                # Backfill wall fields the harness now exposes.
                result.cell_wall_s = cell_wall_s
                result.engine_wall_s = engine_wall_s
                results.append(result)
                _save_partial()  # checkpoint after every cell

                ok = result.status == "success"
                if ok:
                    mark = "✓"
                    if engine_wall_s > 0:
                        tail = f"{cell_wall_s:>6.1f}s wall  ({engine_wall_s:>5.1f}s engine)"
                    else:
                        tail = f"{cell_wall_s:>6.1f}s wall"
                else:
                    mark = "✗"
                    tail = f"FAIL  {_format_error_oneline(result.error_message, max_len=72)}"

                progress.print_above(
                    f"  [{cell_idx:>{cell_idx_w}}/{total_runs}]  "
                    f"{run_config.engine:<{eng_w}}  "
                    f"{mode_label:<{mode_w}}  "
                    f"seed={seed}  "
                    f"{mark}  {tail}"
                )
                progress.advance(ok=ok)

        progress.stop()
        bench_wall = time.perf_counter() - bench_started_at

        completed_at = datetime.now(timezone.utc).isoformat()
        successful = sum(1 for r in results if r.status == "success")
        failed = len(results) - successful

        benchmark_result = BenchmarkResult(
            runspec_name=runspec.name,
            started_at=started_at,
            completed_at=completed_at,
            total_runs=total_runs,
            successful_runs=successful,
            failed_runs=failed,
            results=results,
        )

        # results_path was defined before the loop (used for per-cell
        # checkpointing); this final save writes the authoritative complete run.
        benchmark_result.save(results_path)

        # Final summary, same look as run.py
        print("\n" + "=" * 60)
        print("  Summary")
        print("=" * 60)
        pct = 100.0 * successful / max(total_runs, 1)
        mins, secs = divmod(int(bench_wall), 60)
        print(f"\n  Wall time:    {mins}m {secs:02d}s")
        print(f"  ✓ Completed:  {successful}/{total_runs} ({pct:.1f}%)")
        print(f"  ✗ Failed:     {failed}/{total_runs}")

        from evaluation.metrics.confidence import confidence_interval_95
        import statistics
        by_cell_wall: dict[tuple, list[float]] = {}
        by_cell_engine: dict[tuple, list[float]] = {}
        for r in results:
            if r.status != "success":
                continue
            key = (r.scenario, r.engine, r.mode)
            by_cell_wall.setdefault(key, []).append(r.cell_wall_s or r.runtime_s)
            by_cell_engine.setdefault(key, []).append(r.engine_wall_s or r.runtime_s)

        failed_results = [r for r in results if r.status != "success"]
        if failed_results:
            print(f"\n  ✗ Failed cells (full error in {results_path.name} `error_message` field):")
            for r in failed_results:
                msg = _format_error_oneline(r.error_message, max_len=72)
                print(f"    {r.scenario:<{sc_w}}  {r.engine:<{eng_w}}  "
                      f"{r.mode:<{mode_w}}  seed={r.seed}  {msg}")

        if by_cell_wall:
            print("\n  Per-cell wall time (full prep + engine + parse, mean ± 95 % CI across reps;")
            print("  engine-only mean in parens — that's the number Chapter 5 tables cite):")
            for (sc, eng, md), wall_times in by_cell_wall.items():
                eng_times = by_cell_engine.get((sc, eng, md), [])
                ci = confidence_interval_95(wall_times)
                eng_mean = statistics.mean(eng_times) if eng_times else 0.0
                note = "" if ci.n >= 2 else "  (N=1, no CI)"
                print(f"    {sc:<{sc_w}}  {eng:<{eng_w}}  {md:<{mode_w}}  "
                      f"{ci.mean:>7.1f}s ± {ci.half_width:>5.1f}s wall  "
                      f"(engine {eng_mean:>5.1f}s)  ({ci.n} runs){note}")

        print(f"\n  📁 Results:    {results_path}")

        # Reproducibility scorecard: a one-shot Markdown summary of
        # provenance, environment, Q1 fairness, and R per cell. Guarded
        # because the generator shells out to `git rev-parse` and reads
        # OSM/scenario manifests that may be missing on cluster nodes, and a
        # scorecard failure must not take the benchmark down with it.
        try:
            from tools.generate_scorecard import _render
            scorecard_path = self.output_base / "reproducibility_scorecard.md"
            scorecard_path.write_text(_render(results_path))
            print(f"  📋 Scorecard:  {scorecard_path}\n")
        except Exception as e:  # noqa: BLE001 (cosmetic artefact, never block on it)
            logger.warning("Skipped reproducibility scorecard: %s", e)
            print()
        print("=" * 60 + "\n")

        return benchmark_result


def compute_reproducibility_from_results(results: list[RunResult]) -> dict:
    """
    Compute reproducibility metrics across repeated runs.
    
    Groups results by scenario_id and computes R index for travel time.
    """
    from evaluation.metrics.reproducibility import compute_reproducibility_metrics
    from collections import defaultdict
    
    # Group by scenario
    by_scenario = defaultdict(list)
    for r in results:
        if r.status == "success" and r.metrics.get("travel_time"):
            by_scenario[r.scenario_id].append(r)
    
    reproducibility = {}
    for scenario_id, runs in by_scenario.items():
        if len(runs) < 2:
            continue
        
        # Extract mean travel times from each run
        mean_travel_times = [r.metrics["travel_time"]["mean"] for r in runs]
        
        try:
            r_metrics = compute_reproducibility_metrics(mean_travel_times, "mean_travel_time")
            reproducibility[scenario_id] = {
                "R_index": r_metrics.reproducibility_index,
                "interpretation": r_metrics.interpretation,
                "n_runs": len(runs),
                "values": mean_travel_times
            }
        except (ValueError, ZeroDivisionError) as e:
            logger.warning("Could not compute reproducibility for %s: %s", scenario_id, e)
    
    return reproducibility


def main():
    """CLI entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Run SimForge benchmark from a runspec file"
    )
    parser.add_argument(
        "runspec", type=str,
        help="Path to runspec YAML file (see runspecs/ for examples)"
    )
    parser.add_argument(
        "--scenario", "-s", type=str, default=None,
        help="Only run scenarios matching this ID"
    )
    parser.add_argument(
        "--dry-run", "-n", action="store_true",
        help="Validate and show what would run without executing"
    )
    parser.add_argument(
        "--output", "-o", type=str, default=None,
        help="Override output directory"
    )
    parser.add_argument(
        "--mesoscopic", "-m", action="store_true",
        help="Use mesoscopic simulation mode (10-100x faster, less detailed)"
    )
    parser.add_argument(
        "--verbose", action="store_true",
        help="Show adapter INFO logs (default: WARNING and above only). "
             "Bar stays visible; logs routed above it."
    )

    args = parser.parse_args()

    # Quiet the adapter INFO chatter by default; the per-cell summary lines
    # are enough. Same convention as run.py.
    if args.verbose:
        logging.basicConfig(level=logging.INFO, force=True)
    else:
        logging.basicConfig(level=logging.WARNING, force=True)
        for _name in ("adapters", "adapters.sumo", "adapters.matsim",
                      "adapters.dtalite", "adapters.common", "pipeline"):
            logging.getLogger(_name).setLevel(logging.WARNING)

    harness = BenchmarkHarness(output_base=Path(args.output) if args.output else None)

    # Runspec problems (missing file, bad YAML, unknown engine, invalid
    # repeats/seed combinations) raise with remediation text already written
    # for the user; print that text as a clean error instead of a traceback.
    try:
        result = harness.run_benchmark(
            runspec_path=Path(args.runspec),
            scenario_filter=args.scenario,
            dry_run=args.dry_run,
            force_mesoscopic=args.mesoscopic,
            verbose=args.verbose,
        )
    except (FileNotFoundError, ValueError) as e:
        print(f"Error: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        # Ctrl-C mid-benchmark: the per-cell checkpoint already wrote every
        # completed cell to benchmark_results_<runspec>.json.
        print("\n⚠ Interrupted (Ctrl-C). Completed cells are checkpointed in "
              "benchmark_results_<runspec>.json under the output directory.")
        sys.exit(130)
    
    # Print reproducibility analysis if we have successful runs
    if result.successful_runs > 0:
        repro = compute_reproducibility_from_results(result.results)
        if repro:
            print("\n📈 Reproducibility Analysis:")
            for scenario_id, metrics in repro.items():
                r_val = metrics['R_index']
                interp = metrics['interpretation']
                icon = "🟢" if r_val > 0.95 else "🟡" if r_val > 0.8 else "🔴"
                print(f"  {icon} {scenario_id}: R={r_val:.4f} ({interp})")
    
    if result.failed_runs > 0:
        print("\n❌ Failed runs:")
        for r in result.results:
            if r.status != "success":
                print(f"  • {r.scenario_id} seed={r.seed}: "
                      f"{_format_error_oneline(r.error_message, max_len=70)}")
    
    # Exit with error code if any failures
    sys.exit(0 if result.failed_runs == 0 else 1)


if __name__ == "__main__":
    main()
