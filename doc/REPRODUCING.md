# Reproducing SimForge Runs

This guide covers installing SimForge, running its canonical small-tier benchmark, and regenerating scenarios.

- **The 2026 paper** (Akula and Rao, *Attributable Cross-Simulator Benchmarking for Urban Traffic Simulation*): its result files, run configurations, analysis and figure scripts, and how each number is rebuilt are in [`study_results/README.md`](../study_results/README.md). Start there to reproduce the paper.
- **The M.S. thesis study** (Miami University, 2026) ran on the code of the v1.0 releases. From v1.2.0 the networks hold only roads open to cars, the shared routes are the fastest at free flow, and SUMO and MATSim run to the same end time, so the current release gives different numbers from the thesis study; see [Thesis-study results](#thesis-study-results-v10-code) below.

## Prerequisites

### Hardware Requirements

**Minimum (for the bundled 1K scenarios + full unit suite):**

- Any modern laptop/desktop
- 8 GB RAM
- 5 GB disk space (caches included)

**Recommended (regenerating the larger 50K – 500K tiers):**

- 16+ GB RAM
- 50+ GB disk space
- (No GPU required, all three primary engines (SUMO, MATSim, DTALite) are CPU-only)

### Software Requirements

| Software   | Version       | Required For                                            |
| ---------- | ------------- | ------------------------------------------------------- |
| Python     | 3.10+         | Framework                                               |
| SUMO       | 1.26+ (via `eclipse-sumo` in `requirements.lock`) | SUMO simulation                                         |
| Java       | 17+           | MATSim simulation                                       |
| Git        | 2.0+          | Repository cloning                                      |
| osmium-tool| 1.14+ (opt)   | Optional CLI sanity checks on PBFs; not required        |

Python dependencies (installed via `requirements.txt`):

| Package     | Version pin        | Used For                                                          |
| ----------- | ------------------ | ----------------------------------------------------------------- |
| `osmnx`     | `>=2.0,<3`         | OSM graph parsing + bbox truncation (network stage); v2.x positional `bbox=(W,S,E,N)` API |
| `osmium`    | `>=4.0` (pyosmium) | PBF slicing (`FileProcessor` + `BackReferenceWriter`)             |
| `networkx`  | (latest)           | Graph representation between osmnx and the canonical writer       |
| `geopandas` | `>=1.0,<2`         | Transitive dep of osmnx 2.x (we don't import it directly)          |
| `pandas`    | (latest)           | Demand + census data frames                                       |

---

## Quick Setup (5 minutes)

The canonical install path uses **`uv` + [`requirements.lock`](../requirements.lock)** so every machine ends up on byte-identical dep versions (Python 3.13.13 + 36 lockfile-pinned packages, including the `eclipse-sumo==1.26.0` wheel that ships the SUMO binaries). The lock is version-pinned (not hash-pinned), so pip resolves the right platform wheel on macOS arm64 and Linux x86_64 alike, the same way it does for numpy, lxml, and the other platform-specific wheels.

> **Alternative:** to run on the same engines and toolchain as the published runs, pull the pinned container instead of installing host-side. See [`doc/CONTAINER_USAGE.md`](CONTAINER_USAGE.md) for the workflow. Every benchmark run of the 2026 paper used `ghcr.io/phanidharakula/simforge:db8d786` (registry digest and SIF hash in [`study_results/README.md`](../study_results/README.md)), with each run's code commit mounted over the image; the image is also recorded in [`lib/container/manifest.json`](../lib/container/manifest.json).

```bash
# Install uv (manages Python + venv; user-space, no admin)
curl -LsSf https://astral.sh/uv/install.sh | sh
source ~/.local/bin/env

git clone https://github.com/PhanidharAkula/SimForge.git
cd SimForge

uv python install 3.13                          # downloads Python 3.13.13
uv venv --python 3.13 .venv
source .venv/bin/activate

uv pip install --upgrade pip
uv pip install -r requirements.lock             # 36 pinned deps, eclipse-sumo included

# Fetch the hash-pinned OSM PBFs (~2.1 GB across IL / NY / CA state extracts).
# Required before regenerating any scenario; skipped if files are already present.
python tools/download_osm.py

# Confirm the bundled scenario validates cleanly
python -m pipeline.validation.validate_bundle scenarios/chicago_1k_car
# Expected: ✓ VALID

# Print the toolchain report (used to verify cross-machine parity, see §Cross-Platform Reproducibility below)
python tools/env_report.py
```

> **Why `uv` and the lockfile?** `requirements.txt` declares loose dep ranges for development; `requirements.lock` records the exact versions used to produce the bundles. `uv` additionally installs the exact Python interpreter (3.13.13), so `python --version` matches across machines without depending on whatever the system Python happens to be.

(For a deeper install walkthrough, see [SETUP.md](../SETUP.md). For the OSM data source, coverage, and hash-pinning, see [doc/SCENARIO_GENERATION.md §4](SCENARIO_GENERATION.md).)

### Running vs. regenerating, PBF requirement

The committed bundles (`scenarios/chicago_1k_car`, `nyc_10k_car`, `la_50k_car`) and the two large bundles archived in [`study_results/bundles/`](../study_results/bundles/) already contain every input file, so running them does **not** require any OSM data. You only need the PBFs when:

- Regenerating any scenario (e.g. `scripts/02_nyc_10k_car.py` onwards); census demand also needs the CITYSCAPE ModelGen files, which are gitignored and not distributed with the repository, **or**
- Running `python -m pipeline.network.warmup` against a scenario whose network was removed.

### Optional: pre-warm a scenario that was regenerated

The network stage is fully deterministic, so pre-warming is only necessary when a bundle has been (re)generated from scratch on a machine without a warm disk cache:

```bash
python -m pipeline.network.warmup            # warm every scenarios/* bundle
python -m pipeline.network.warmup --dry-run  # report only
```

If `osm_data/<state>-<date>.osm.pbf` is missing for a target city, the pipeline falls back to the Overpass API (slower, not hash-pinned). The fallback is intentionally preserved for cities we have not yet committed a PBF for.

---

## Installing Simulators

### SUMO

**Already done.** `eclipse-sumo==1.26.0` is in [`requirements.lock`](../requirements.lock); the `uv pip install -r requirements.lock` step above installs the SUMO binary into `.venv/bin/sumo` and `.venv/bin/netconvert` automatically. No `brew install sumo` or `apt install sumo` needed. Same wheel works on macOS arm64 and Linux x86_64.

Verify:

```bash
sumo --version       # Eclipse SUMO sumo 1.26.0
netconvert --version # Eclipse SUMO netconvert 1.26.0
```

### MATSim

The MATSim 15.0 release JAR lives under `lib/matsim-15.0/` (gitignored). Download once:

```bash
mkdir -p lib
curl -L -o matsim-15.0-release.zip https://github.com/matsim-org/matsim-libs/releases/download/15.0/matsim-15.0-release.zip
unzip matsim-15.0-release.zip -d lib/
rm matsim-15.0-release.zip
```

Verify Java + the JAR:

```bash
java -version                                 # openjdk 17.x or newer
ls lib/matsim-15.0/matsim-15.0.jar            # should exist
```

### DTALite (CPU)

DTALite is the 3rd primary engine (Apache 2.0, bundled inside [`path4gmns`](https://github.com/jdlph/Path4GMNS)). SimForge runs it through `DTALiteClassic` in its static path-based user-equilibrium assignment mode, with a fixed budget of five column-generation and five column-updating iterations over one demand period; it reports no convergence gap, so its results are those of that budget, not a demonstrated equilibrium.

**Pinned for reproducibility** in [`lib/dtalite/manifest.json`](../lib/dtalite/manifest.json):

```json
{"dtalite": {
  "path4gmns_version": "0.10.0",
  "upstream_repo":    "https://github.com/jdlph/Path4GMNS",
  "dtalite_repo":     "https://github.com/asu-trans-ai-lab/DTALite",
  "binary":           "DTALiteMM (path-based UE)",
  "format_standard":  "GMNS",
  "license":          "Apache-2.0"
}}
```

Install:

```bash
uv pip install path4gmns
# On macOS the bundled binary needs the OpenMP runtime:
brew install libomp
```

The pinned version also lives in `requirements.lock` so a fresh `uv pip sync requirements.lock` brings it in. The adapter at `adapters/dtalite/` auto-detects the bundled binary via `is_dtalite_available()`. With path4gmns not installed, every `dtalite` cell records a clean failure with the install command, there is no silent fallback.

> LPSim (GPU mesoscopic) was evaluated for this slot and ruled out after exhaustive Pitzer debugging: the bundled `LivingCity` binary crashed on networks larger than a few-K nodes, and an in-container source rebuild SIGSEGV'd at first kernel launch. Full retrospective: [`doc/engines/LPSIM_EVALUATION.md`](engines/LPSIM_EVALUATION.md). Selection rationale for DTALite over the alternative third engines (CityFlow, POLARIS): [`doc/engines/THIRD_ENGINE_OPTIONS.md`](engines/THIRD_ENGINE_OPTIONS.md).

### Generation changes (affect bundle hashes)

The framework ships a sequence of demand- and
network-generation changes. Each modifies the *generated*
bundle and is reflected in `manifest.xml`'s SHA-256:

| Upgrade | What changed | File(s) |
|---|---|---|
| JWTRNS code mapping | Aligned with the cityscape Schedule-generator branch (6 of 12 codes were corrected: e.g., bus → transit, walk → walk, WFH → excluded). Corrects ~30-40 % drift in eligible commuter pool size on Chicago. | `pipeline/demand/parse_model_file.py` |
| OSM-grounded signal placement | `network.xml` `<node has_signal="true">` set populated from real `highway=traffic_signals` OSM tags. signals.xml signalizes only those (was: every `degree ≥ 4` node, ~85 %). On the v1 networks the share of signalized nodes fell from about 85 % to 2.8 % (Chicago) and 1.4 % (LA); the current car-only networks have far fewer non-road nodes, so the shares are higher (see `doc/SCENARIO_GENERATION.md` Step 2). | `pipeline/network/load_network_from_pbf.py`, `pipeline/signals/build_signals_default.py` |
| OSM turn restrictions | New `<turn_restrictions>` block in `network.xml`. SUMO + MATSim drive the shared turn-restriction-aware routes (fastest at free flow since v1.2.0); DTALite emits sibling `movement.csv` (path4gmns 0.10.0 doesn't ingest, documented asymmetry). | `pipeline/network/turn_restrictions.py`, all three adapters |
| PUMS-grounded departure times | Per-person departures: `departure = arrival_s − commute_min × 60`. Replaces the earlier Gaussian peak. | `pipeline/demand/generate_census_demand.py` |
| PM HBW return trips | Read cityscape `schedule[1]` (work → home @ 17:00). | same |
| HBSchool_AM chains | Parents with AGEP<18 dependents emit 2-row `home → school + school → work`. | same |
| HBSchool_PM chains | Symmetric `work → school + school → home`. | same |
| Audit-tooling wiring | `evaluation/demand_composition.py` (new), demand-fairness section in `audit_fairness`, demand-composition table in `analyze_benchmark`. | `evaluation/` |

The committed `chicago_1k_car/`, `nyc_10k_car/`, and `la_50k_car/`
bundles carry the changes above, and from v1.2.0 car-only networks (regenerated 2026-10-20); their hashes will
not match a bundle produced before those changes. The two largest tiers
(`chicago_200k_car/`, `nyc_500k_car/`) are gitignored and must be
taken from the archive in `study_results/bundles/` or regenerated locally or on Pitzer/Cardinal
with the current code path before benchmarking; see `scripts/04_chicago_200k_car.py` and
`scripts/05_nyc_500k_car.py` for the canonical generation commands
(or `cluster/jobs/04_chicago_200k_car.sbatch` /
`cluster/jobs/05_nyc_500k_car.sbatch` for HPC).

---

## Running the Canonical Benchmark

`runspecs/benchmark_small.yaml` is the canonical small-tier benchmark (the thesis study's figures came from it), an
11-cell matrix across the three reference scenarios:

- `chicago_1k_car × {SUMO meso, SUMO micro, MATSim meso, DTALite meso}` (4 cells)
- `nyc_10k_car   × {SUMO meso, SUMO micro, MATSim meso, DTALite meso}` (4 cells)
- `la_50k_car    × {SUMO meso,             MATSim meso, DTALite meso}` (3 cells; SUMO micro skipped at 50K, wall-times past 4 h on arm64)

with **N=5 repeats per cell** = 55 runs total.

```bash
# 1. Sanity check (one run, ~30 s)
python run.py --scenario chicago_1k_car --engine sumo --mode meso --repeats 1

# 2. Full benchmark (~1 minute on a laptop, ~2 minutes on cluster CPU)
python -m execution.run_benchmark runspecs/benchmark_small.yaml

# 3. Generate analysis tables
python -m evaluation.analyze_benchmark runs/benchmark_small/benchmark_results_benchmark_small.json

# 4. Audit cross-engine fairness (Q1: same trip set, Q2: same network,
#    Q3: same trip count, Q4: cross-engine travel-time ratios,
#    Q5: demand composition / trip-purpose breakdown)
python -m evaluation.audit_fairness runs/benchmark_small

# 5. Render the 10 small-tier figures
python -m evaluation.generate_plots runs/benchmark_small/benchmark_results_benchmark_small.json

# 6. (Optional) The reproducibility scorecard is auto-emitted by
#    run_benchmark next to benchmark_results_*.json. Regenerate manually if
#    needed (e.g., from a run dir copied across hosts):
python -m tools.generate_scorecard runs/benchmark_small
# Produces runs/benchmark_small/reproducibility_scorecard.md with provenance
# hashes + environment + Q1 byte-identity verdict + seed stability R = 1 − CV per cell
# + pass/warn/fail rollup.
```

---

## Generating the Larger Tiers (Optional)

The repo commits the `chicago_1k_car`, `nyc_10k_car`, and `la_50k_car`
bundles; the 200K/500K tiers are not tracked (their network/signals files
exceed GitHub's 100 MB limit). To recreate the untracked tiers, or to
regenerate any tier from scratch:

```bash
python scripts/02_nyc_10k_car.py     # 10K NYC car, 7–9 AM
python scripts/03_la_50k_car.py      # 50K LA car, 6–10 AM
python scripts/04_chicago_200k_car.py    # 200K Chicago car, 24 h
python scripts/05_nyc_500k_car.py       # 500K NYC car, 6–10 AM
```

Each writes a fresh bundle into `scenarios/<id>/` and is then runnable through `run.py` or by adding it to a runspec.

> **Apple Silicon caveat:** with the locked SUMO 1.26.0 wheel, `netconvert` on macOS arm64 can crash or exit with an "Ambiguity" error on the bundled networks (13 SUMO tests skip there for this reason). MATSim and DTALite run on Apple Silicon; for SUMO, run on Linux/HPC (Pitzer or Cardinal), where the same `eclipse-sumo` wheel works.

### Regenerating on a Supercomputer (OSC Pitzer)

The thesis study's 200K and 500K tiers were produced on the Ohio Supercomputer Center's Pitzer cluster; the 2026 paper's runs used its Cardinal cluster. The full workflow, module setup, PBF / ModelGen rsync, per-tier SLURM templates, monitoring, and troubleshooting, is documented in [doc/PITZER.md](PITZER.md). Short version:

```bash
# From your laptop
rsync -avh osm_data/   pitzer:SimForge/osm_data/
rsync -avh modelgen/   pitzer:SimForge/modelgen/

# On Pitzer (login node)
module load python/3.12 openjdk/21.0.3_9
cd ~/SimForge && source .venv/bin/activate
sbatch jobs/gen_nyc_500k.sbatch        # template in doc/PITZER.md §7
```

> **When to use Pitzer for generation.** With the schedule-first hybrid in place, the per-trip cost of demand generation is O(1) instead of O(network nodes), and the dominant cost shifts back to network extraction (PBF slice + osmnx parse). On a Pitzer `cpu` node those two steps are ~3× slower than an M4 Pro Mac due to per-core clock and shared-filesystem latency, so **generate locally on a modern laptop and reserve Pitzer for the parallel benchmark matrix at scale**, see [doc/PITZER.md §1](PITZER.md). The full benchmark matrix is CPU-only; no GPU partition is required. The `rsync` recipe above remains the right way to seed Pitzer with the OSM PBFs and ModelGen files when you do regenerate there.

### Cross-Platform Reproducibility (Verified)

Each bundle's `manifest.xml` records the SHA-256 of its other four files, and `python -m pipeline.validation.validate_bundle <bundle>` checks them. Regenerating a committed bundle with the same toolchain, PBF snapshot and ModelGen file should leave `git status` clean; each bundle's `generation_metadata.json::toolchain` block records the Python and dependency versions that produced it.

For simulation outputs, the checks behind the 2026 paper are in [`study_results/platform_check/`](../study_results/platform_check/): at a fixed code version, per-trip outputs were byte-identical between two Intel CPU generations and between a RHEL host and a Debian container, and MATSim's and DTALite's were byte-identical between x86_64 and arm64 (SUMO's network compiler does not run on the bundles on Apple Silicon). These results cover the platforms tested, not every platform.

### Reference toolchain, `env_report.py` baseline

Before running the simulation pipeline, verify your install matches the reference environment:

```bash
python tools/env_report.py
```

The full reference output is committed at [`cluster/example_runs/env_report_canonical.txt`](../cluster/example_runs/env_report_canonical.txt), diff your local output against it. Inline reference (Mac side, captured 2026-04-26 after the `uv` migration):

```text
============================================================
Python:     3.13.13                              # MUST match
Platform:   Darwin arm64                         # differs by host (Linux x86_64 on Pitzer)
Executable: <repo>/.venv/bin/python              # differs by host (full path is local)

--- Python deps (importable from current venv) ---
  osmnx        2.0.7                             # MUST match
  numpy        2.3.5                             # MUST match
  networkx     3.6.1                             # MUST match
  lxml         6.0.2                             # MUST match
  shapely      2.1.2                             # MUST match
  geopandas    1.1.2                             # MUST match
  pandas       2.3.3                             # MUST match
  osmium       4.3.1                             # MUST match
  matplotlib   3.10.8                            # MUST match
  seaborn      0.13.2                            # MUST match
  yaml         6.0.3                             # MUST match (PyYAML imports as `yaml`)
  pytest       9.0.2                             # MUST match

--- External tools (PATH-resolved) ---
  sumo         Eclipse SUMO sumo 1.26.0          # MUST match (eclipse-sumo wheel via lockfile)
  netconvert   Eclipse SUMO netconvert 1.26.0    # MUST match
  java         openjdk 17.0.13 2024-10-15        # patch may differ; major (17) MUST match

--- Project files ---
  matsim jar:    lib/matsim-15.0/matsim-15.0.jar # MUST match (after MATSim JAR install)
  osm pbfs:      3                               # MUST match (after `python tools/download_osm.py`)
  modelgen txts: 3                               # MUST match (after rsync from dev machine)
  scenarios:     5                               # depends on what's locally generated/synced
============================================================
```

Any line marked **MUST match** that differs in your output is a real toolchain drift, your install is on a different version than the canonical environment. Re-run `uv pip install -r requirements.lock` to reconcile, or check `cluster/example_runs/env_report_canonical.txt` for the Pitzer comparison block (Linux x86_64 reference).

The Mac↔Pitzer empirical verification we ran on 2026-04-26: every dep version matched exactly across both machines; the only differences were `Platform`, `Executable`, and a Java patch (17.0.13 vs 17.0.17, both LTS).

---

## Collecting Results

### Output Layout

Current layout (mode-segmented per-cell paths, scenario-scoped
benchmark-results JSON, prep cache):

```
runs/benchmark_small/
└── chicago_1k_car/
    ├── benchmark_results_benchmark_small.json   # per-scenario JSON
    ├── .cache/                                   # prep cache
    │   ├── sumo/    .prepared (SHA-256 of bundle manifest) + prepared inputs
    │   ├── matsim/  .prepared + ...
    │   └── dtalite/ .prepared + ...
    ├── sumo/
    │   ├── meso/
    │   │   ├── seed_42/
    │   │   │   ├── feasibility_report.json
    │   │   │   ├── tripinfo.xml
    │   │   │   └── (SUMO native files, hardlinked from .cache)
    │   │   ├── seed_43/  ...
    │   └── micro/
    │       └── seed_42/  ...
    ├── matsim/meso/seed_<N>/
    └── dtalite/meso/seed_<N>/
```

(The legacy doubly-nested layout `<scenario>/<scenario>/<engine>/<mode>/seed_<N>/`
is also still detected by `audit_fairness`, Layout C back-compat.)

`feasibility_report.json` is the audit trail showing that every engine was fed the same trip set (see [CHANGELOG.md](../CHANGELOG.md), Addenda 1–2).

### Extracting Metrics

```bash
python -m evaluation.analyze_benchmark runs/benchmark_small/benchmark_results_benchmark_small.json --markdown --latex
python -m evaluation.audit_fairness    runs/benchmark_small
```

Produces:

- Summary table (one row per `(scenario, engine, mode)` cell)
- Runtime performance table
- Seed-stability table (R = 1 − σ/μ over engine seeds)
- **Coverage diagnostic**, flags low-sample (`n < 3`) cells, asymmetric coverage, and silently-failed cells

### Generating Plots

```bash
python -m evaluation.generate_plots runs/benchmark_small/benchmark_results_benchmark_small.json
```

Renders Fig 5.1 – Fig 5.10 (PNG, 300 dpi) into `runs/benchmark_small/plots/`. See [doc/RESULTS_GUIDE.md](RESULTS_GUIDE.md) for what each figure shows.

---

## Thesis-study results (v1.0 code)

The thesis study's Table 5.1 came from this 11-cell matrix run on Pitzer with the code of the v1.0 releases, whose networks also kept ways not open to cars, whose shared routes had the fewest links (breadth-first search) rather than the shortest free-flow time, and whose SUMO and MATSim runs ended at different times. The current release changes all three (car-only networks, fastest-at-free-flow routes, one end time), so running `benchmark_small.yaml` today gives different numbers, and the thesis study's cross-engine conclusions are superseded by the 2026 paper. To reproduce the thesis numbers, check out `v1.0.2` and use its version of this guide. The paper's numbers, and the scripts that rebuild every one of them from the archived results, are in [`study_results/README.md`](../study_results/README.md).

---

## Troubleshooting

| Problem                          | Solution                                                                                                |
| -------------------------------- | ------------------------------------------------------------------------------------------------------- |
| `MATSim ClassNotFoundException`  | The classpath includes everything in `libs/` automatically. Re-run `setup_simforge.py` to repair the JAR. |
| `SUMO command not found`         | SUMO ships in `requirements.lock` (the `eclipse-sumo` wheel): `uv pip install -r requirements.lock`, then `source .venv/bin/activate`. No brew/apt package needed.   |
| `Java version too old`           | `brew install openjdk@17` (macOS) or `apt-get install openjdk-17-jdk` (Linux).                            |
| Slow MATSim runs                 | MATSim has ~5 – 7 s JVM startup overhead per run; this dominates wall-clock for the 1K tier.              |
| `FileNotFoundError: osm_data/illinois-*.osm.pbf` during generation | Run `python tools/download_osm.py` to fetch the hash-pinned PBFs.                      |
| `SHA-256 mismatch` on a PBF      | A partial download, delete the offending file in `osm_data/` and re-run `tools/download_osm.py`.       |
| `osmnx.truncate` TypeError on `bbox` kwargs | osmnx 1.x is installed. `requirements.txt` now requires `osmnx>=2.0,<3` (positional `bbox=(W,S,E,N)`). Run `pip install -U "osmnx>=2.0,<3"`. |
| Overpass fallback hangs          | Only reachable for cities without a committed PBF. Pre-fetch with `pipeline.network.warmup`, or add the PBF to `osm_data/manifest.json`. |
| `cache/` grows large             | `tools/clean.sh --all` to wipe both Python bytecode and the OSM HTTP cache. (PBFs in `osm_data/` are kept.) |

---

## Reproducing Specific Figures

All ten small-tier figures are emitted by a single command:

```bash
python -m evaluation.generate_plots runs/benchmark_small/benchmark_results_benchmark_small.json
```

| Figure   | What it shows                                              |
| -------- | ---------------------------------------------------------- |
| Fig 5.1  | Cross-engine **engine** runtime bar chart (mean + error bars; engine subprocess only) |
| Fig 5.2  | Reproducibility heatmap (R-Score per cell)                 |
| Fig 5.3  | Travel-time comparison (mean + error bars)                 |
| Fig 5.4  | Speedup analysis (relative to MATSim baseline, within-mode) |
| Fig 5.5  | Micro vs meso engine runtime comparison                    |
| Fig 5.6  | Engine runtime variability (boxplot per cell)              |
| Fig 5.7  | P95 tail-latency analysis                                  |
| Fig 5.8  | Trip-count parity (validates SCC/feasibility filter)       |
| Fig 5.9  | Demand composition, trip-purpose stacked bar               |
| Fig 5.10 | Wall vs engine breakdown (requires wall/engine split in result files) |

See [doc/RESULTS_GUIDE.md](RESULTS_GUIDE.md) for each figure's full interpretation.

---

## Version Information

The pinned toolchain:

| Component | Version |
| --------- | ------- |
| Python    | 3.13.13 (`uv`) |
| SUMO      | 1.26.0 (`eclipse-sumo` wheel via `requirements.lock`) |
| MATSim    | 15.0    |
| Java      | 17 (OpenJDK 17 in the container) |
| osmnx     | 2.x (`requirements.txt` pins `>=2.0,<3`) |
| osmium (pyosmium) | 4.x |
| path4gmns | 0.10.0 (DTALite bundled binary) |
| OSM PBF snapshots | Geofabrik extracts, exact SHA-256 hashes in `osm_data/manifest.json` |

For the exact engines and toolchain of the published runs, use the pinned container image named in [`study_results/README.md`](../study_results/README.md).

---

## Citation

Cite the software through [`CITATION.cff`](../CITATION.cff) (GitHub's "Cite this repository" button) or its Zenodo DOI, [10.5281/zenodo.21385983](https://doi.org/10.5281/zenodo.21385983). The thesis it grew out of:

```bibtex
@mastersthesis{simforge2026,
  author = {Akula, Phanidhar},
  title  = {SimForge: A Reproducible Cross-Simulator Benchmarking Framework
            for Urban Traffic Simulation},
  school = {Miami University},
  year   = {2026}
}
```
