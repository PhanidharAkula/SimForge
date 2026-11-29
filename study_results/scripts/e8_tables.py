"""Demand robustness (T-ITS revision, E8), analysis step 1: per-trip tables and measures for the five draws, with E1's extract.py,
metrics.py and ladder.py unchanged, as the sweep did (sweep_analysis/make_roots.py, extract_sweep.py, metrics_sweep.py).

Runs inside the published container with the rev3 code mounted (adapters, pipeline, evaluation) and E1's scripts at
/workspace/step4. Usage: python e8_tables.py <workers>
Writes, under ~/simforge_e8_runs/analysis:
  roots/     links <engine>/<config>/<scenario> to the run folders (e8_common.sumo_run, matsim_run), without copying
  tables/    static/, routes/, runs/, summary.csv, checks.txt: E1's extract.py over the 55 bundles (draws 42-46), engine seed 42
  results/   per_seed.csv, per_cell.csv, per_engine.csv: E1's metrics.py, rows B0, C1 and C2, windows 30:00 and
             "original" = 10:00 at every level, as in the sweep
  results/ladder/   E1's ladder.py with the sweep's settings set (B0, C1, C2): ladder_per_seed.csv, decomposition.csv,
             interaction.csv. Its seed-to-seed noise and sensitivity parts have nothing to read with one engine seed and no
             sensitivity rows, so they are skipped, as the sweep skipped the sensitivity part.
"""
import csv, gzip, os, sys
import xml.etree.ElementTree as ET
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, "/workspace/step4")
from e8_common import A, ALL_SCENARIOS, COMPARISON, END_10, MATSIM_CONFIGS, ROWS, SUMO_CONFIGS, matsim_run, sumo_run  # noqa: E402
import extract  # noqa: E402  (E1's, unchanged)
import ladder  # noqa: E402  (E1's, unchanged)
import metrics  # noqa: E402  (E1's, unchanged)


def export_routes(scen):
    """E1's routes_export.py for one bundle, as extract_sweep.py does it: each trip's shared route, for GEH."""
    rows = []
    for _ev, el in ET.iterparse(A / "roots/sumo/ladder_B0_sumo" / scen / "sumo/meso/seed_42/routes.rou.xml"):
        if el.tag == "vehicle":
            rows.append((el.get("id")[len("veh_"):], el.find("route").get("edges")))
            el.clear()
    rows.sort()
    with gzip.open(A / "tables/routes" / f"{scen}.csv.gz", "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(["trip", "edges"])
        w.writerows(rows)
    return f"{scen}: {len(rows)} routes exported"


def make_roots():
    """make_roots.py's links: a run folder is linked only if it has its results file; a missing one stops the analysis."""
    missing = []
    for kind, configs, source in (("sumo", SUMO_CONFIGS, sumo_run), ("matsim", MATSIM_CONFIGS, matsim_run)):
        for cfg in configs:
            (A / "roots" / kind / cfg).mkdir(parents=True, exist_ok=True)
            for scen in ALL_SCENARIOS:
                target, link = source(cfg, scen), A / "roots" / kind / cfg / scen
                if not (target / f"benchmark_results_{cfg}.json").exists():
                    missing.append(f"{kind} {cfg}/{scen}")
                    continue
                if link.is_symlink():
                    link.unlink()
                os.symlink(target, link)
    print(f"roots: {len(ALL_SCENARIOS) * (len(SUMO_CONFIGS) + len(MATSIM_CONFIGS)) - len(missing)} links; missing: {missing}", flush=True)
    if missing:
        raise SystemExit("run folders without a results file")


def main():
    workers = int(sys.argv[1])
    make_roots()
    extract.SCENARIOS, extract.SEEDS = ALL_SCENARIOS, [42]
    sys.argv = ["extract.py", str(A / "roots/sumo"), str(A / "roots/matsim"), str(A / "tables"), str(workers)]
    extract.main()
    (A / "tables/routes").mkdir(exist_ok=True)
    with Pool(min(workers, len(ALL_SCENARIOS))) as p:
        for line in p.map(export_routes, ALL_SCENARIOS):
            print(line, flush=True)
    metrics.SCENARIOS, metrics.SEEDS = ALL_SCENARIOS, [42]
    metrics.COMPARISONS = [(COMPARISON[r], s, m, ALL_SCENARIOS) for r, s, m in ROWS]
    metrics.ORIGINAL_END = {s: END_10 for s in ALL_SCENARIOS}
    sys.argv = ["metrics.py", str(A / "tables"), str(A / "results")]
    metrics.main()
    ladder.SCENARIOS, ladder.SENS_SCENARIOS, ladder.SEEDS = ALL_SCENARIOS, [], [42]
    ladder.ORIGINAL_END = {s: END_10 for s in ALL_SCENARIOS}
    ladder.ROWS = [(r, s, m, "baseline" if r == "B0" else "cumulative", None if r == "B0" else prev)
                   for (r, s, m), prev in zip(ROWS, [None] + [x[0] for x in ROWS])]
    ladder.SETTINGS_ROWS, ladder.SENS_ROWS = [r for r, _, _ in ROWS], []
    sys.argv = ["ladder.py", str(A / "tables"), str(A / "tables"), str(A / "tables"), str(A / "results/ladder")]
    try:
        ladder.main()
    except KeyError as e:
        # the noise part, which runs after the files below are written, has no seed pairs with one engine seed
        written = all((A / "results/ladder" / n).exists() for n in ("ladder_per_seed.csv", "decomposition.csv", "interaction.csv"))
        if str(e) not in ("'scenario'", "'gap_s'") or not written:
            raise
        print(f"ladder: noise and sensitivity parts skipped (KeyError {e}): one engine seed, no sensitivity rows", flush=True)


if __name__ == "__main__":
    main()
