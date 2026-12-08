# 🌉 SimForge

[![DOI](https://zenodo.org/badge/1114820991.svg)](https://zenodo.org/badge/latestdoi/1114820991)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

**SimForge** is a reproducible, cross-simulator benchmarking framework for urban traffic simulation.

It provides a **canonical data schema**, **validated scenario bundles**, **deterministic adapters** for multiple simulators, and a **unified execution harness**, so engines can be compared on identical, verified inputs.

> **Paper results.** The result files, analysis scripts and figure scripts behind the 2026 cross-simulator paper (Akula and Rao, *Attributable Cross-Simulator Benchmarking for Urban Traffic Simulation*) are in [`study_results/`](study_results/README.md), from release v1.2.6 (Zenodo DOI [10.5281/zenodo.21385983](https://doi.org/10.5281/zenodo.21385983)). The M.S. thesis study that SimForge grew out of ran on the v1.0 code, before v1.2.0's car-only networks, fastest-path routing and common end time; see [doc/REPRODUCING.md](doc/REPRODUCING.md).

---

## ⚡ Highlights

- **3 heterogeneous engines** driven from one canonical schema, SUMO (micro + meso), MATSim (QSim queue simulation), DTALite (static path-based user-equilibrium assignment via Path4GMNS), with a **machine-checked input audit** (Q1-Q3) that the engines receive the same admissible trips on the same network; identical inputs do not make the engines equivalent, so differing settings are listed and aligned in runspecs
- **One shared pre-routing pass** (fastest free-flow paths with turn restrictions) reused by SUMO and MATSim, with parallel workers and a content-addressed cache: 21 min at the 200K tier and 96 min at the 500K tier on 23 workers
- **Byte-level reproducibility checks**: rerunning a cell with the same seed reproduces its per-trip output byte for byte, and per-trip outputs were byte-identical across the operating systems and CPU generations tested (see [`study_results/platform_check/`](study_results/platform_check/)); no live-protocol bindings (no TraCI/Py4J), strictly file-in/file-out
- **HPC-ready**: SLURM job templates and a pinned container for OSC's Pitzer and Cardinal clusters
- **Scales to ~52K SCC nodes / ~130K directed links** on car-only networks (NYC 500K tier) across Chicago, NYC, and LA at five demand tiers (1K → 500K trips)
- **Structured synthetic demand from open data** (OSM buildings, LandScan, ACS PUMS, IPUMS PUMA boundaries): person schedules drive home-to-work commutes, some split at a school stop, with no paid survey data; the demand is synthetic and not calibrated to observed travel
- **755 tests across 37 files**, including byte-identity determinism guards (see [Testing](#-testing))

> Developed as a master's thesis at Miami University (2024-2026)

---

## 🛠️ Quick Start

### Prerequisites

- **uv** (manages Python + the venv), `curl -LsSf https://astral.sh/uv/install.sh | sh`
- **Java 17+** (only for MATSim runs), `brew install openjdk@17` on macOS

Everything else (Python 3.13, all Python packages, **SUMO including the binary**) is locked in [`requirements.lock`](requirements.lock) and installed in one step below.

### Installation

```bash
git clone https://github.com/PhanidharAkula/SimForge.git
cd SimForge

# uv installs Python 3.13.13 and creates the venv
uv python install 3.13
uv venv --python 3.13 .venv
source .venv/bin/activate

# One command pulls every Python dep + SUMO at the locked versions
uv pip install -r requirements.lock

# Download the hash-pinned OSM PBFs (~2.1 GB across IL/NY/CA, the state-level
# extracts used for chicago, nyc, and la scenarios). Skipped if already present.
python tools/download_osm.py

# Verify the toolchain (cross-machine parity reference)
python tools/env_report.py
```

For the MATSim JAR install, supercomputer workflow, and full reproducibility recipe see [SETUP.md](SETUP.md), [doc/PITZER.md](doc/PITZER.md), and [doc/REPRODUCING.md](doc/REPRODUCING.md).

### Validate a Bundled Scenario

```bash
python -m pipeline.validation.validate_bundle scenarios/chicago_1k_car
```

### Run a Single Simulation

```bash
# All installed engines × all modes × all scenarios (default 10 repeats)
python run.py

# One scenario, one engine
python run.py --scenario chicago_1k_car --engine sumo --mode meso

# List what's available
python run.py --list
```

### Run the Full Benchmark

```bash
python -m execution.run_benchmark runspecs/benchmark_small.yaml
```

`benchmark_small.yaml` declares the canonical 11-cell matrix
(`chicago_1k_car` × {SUMO meso/micro, MATSim meso, DTALite meso} +
`nyc_10k_car` × {SUMO meso/micro, MATSim meso, DTALite meso} +
`la_50k_car` × {SUMO meso, MATSim meso, DTALite meso}) at N=5 repeats per
cell. All three engines are CPU-only; MATSim and DTALite run on Mac and
Linux, and SUMO on Linux (its netconvert fails on the bundled networks on
Apple Silicon). After it finishes:

```bash
python -m evaluation.analyze_benchmark runs/benchmark_small/benchmark_results_benchmark_small.json
python -m evaluation.audit_fairness    runs/benchmark_small
python -m evaluation.generate_plots    runs/benchmark_small/benchmark_results_benchmark_small.json
```

The middle step (`audit_fairness`) is the cross-engine input check: it
verifies that all engines saw the same trip set, the same SCC-filtered
network, and the same trip count, and reports per-engine travel-time
ratios. Identical inputs do not make the engines equivalent; their
settings still differ. See [doc/RESULTS_GUIDE.md](doc/RESULTS_GUIDE.md) for
how to read the audit output.

`run_benchmark.py` also auto-emits a one-shot `reproducibility_scorecard.md`
next to `benchmark_results_*.json`: provenance hashes + environment +
Q1 byte-identity verdict + seed stability R = 1 − CV per cell + pass/warn/fail rollup.
Regenerate manually with `python -m tools.generate_scorecard <run-dir>`.

### Generate New Scenarios

```bash
python generate.py --preset chicago_1k_car      # 1K car, Chicago, 7–8 AM
python generate.py --preset nyc_10k_car         # 10K car, NYC, 7–9 AM
python generate.py --preset la_50k_car          # 50K car, LA, 6–10 AM
python generate.py --preset chicago_200k_car    # 200K car, Chicago, 24h
python generate.py --preset nyc_500k_car        # 500K car, NYC, 6–10 AM
```

All five presets generate **car-only** demand because SimForge's three engine adapters (SUMO, MATSim, DTALite) currently only simulate car traffic, see [doc/MODELGEN_AND_MODES.md](doc/MODELGEN_AND_MODES.md) §5 for adapter mode handling and §8 for the future-work pathway to multi-modal simulation.

The numbered files in `scripts/` (`01_chicago_1k_car.py` … `05_nyc_500k_car.py`) are thin wrappers that call the **same** `generate_scenario()` with the same hardcoded kwargs as the preset above. They accept `--verbose` / `-v` only; the `--preset` form remains preferred when you need other overrides (`--output`, `--seed`, `--city`, `--modes`, `--synthetic`, OSM source mode).

See [doc/SCENARIO_GENERATION.md](doc/SCENARIO_GENERATION.md) for what each tier generates and how it is built.

---

## 📂 Repository Structure

```
SimForge/
├── adapters/               # Simulator-specific converters
│   ├── sumo/               # SUMO adapter (micro + meso)
│   ├── matsim/             # Activity-based simulator
│   └── dtalite/            # CPU mesoscopic Dynamic Traffic Assignment (path4gmns)
├── canonical/schema/       # Schema documentation (v0)
├── doc/                    # Engineering docs (architecture, reproduction, Pitzer, engine evaluations)
├── evaluation/             # Metrics, analysis, plot generation
│   └── metrics/            # Inter-engine consistency (fidelity.py), scalability, seed stability (reproducibility.py)
├── execution/              # Benchmark harness & runners
├── osm_data/               # Hash-pinned OSM PBF snapshots + manifest.json
│                           # (PBF binaries gitignored; download via tools/download_osm.py)
├── pipeline/               # Data generation pipeline
│   ├── network/            # OSM (PBF or Overpass) → canonical network
│   ├── demand/             # Synthetic + census-based trip generation
│   ├── signals/            # Traffic signal inference
│   └── validation/         # Bundle validator
├── scripts/                # Per-tier scenario generation (01_chicago_1k_car.py … 05_nyc_500k_car.py)
├── tools/                  # Operator utilities (clean.sh, download_osm.py,
│                           # env_report.py, inspect_network.py,
│                           # analyze_scenarios.py, generate_scorecard.py,
│                           # recover_partial_summary.py, plus
│                           # download_census_tracts.py + download_tiger_roads.py
│                           # for the visualization shapefile cache)
├── runspecs/               # Benchmark configurations (YAML)
├── scenarios/              # Bundled canonical scenarios (chicago_1k_car,
│                           # nyc_10k_car, la_50k_car; the 200K/500K tiers
│                           # are archived in study_results/bundles/ or
│                           # generated via scripts/)
├── lib/matsim-15.0/        # MATSim JAR + libs (see SETUP.md)
├── runs/                   # Simulation output (gitignored)
├── cache/                  # Overpass HTTP cache + US Census shapefiles (gitignored)
├── tests/                  # pytest test suite (755 tests across 37 files; slow tests gated behind --runslow)
├── visualization/          # Opt-in geographic-map renderer
├── cluster/                # SLURM sbatch templates + example runs (OSC)
├── run.py                  # Main CLI entry point
├── generate.py             # Scenario generator entry point
├── help.py                 # In-CLI help system (curses TUI + topics)
├── setup_simforge.py       # One-command bootstrap installer
├── requirements.lock       # Exact pinned deps (canonical install)
├── requirements.txt        # Loose ranges (development)
└── SETUP.md                # Detailed setup guide
```

---

## 📊 Canonical Schema

| File         | Format | Description                     |
| ------------ | ------ | ------------------------------- |
| network.xml  | XML    | Road network (nodes + links)    |
| demand.csv   | CSV    | Travel demand (OD trips)        |
| signals.xml  | XML    | Traffic signal timing (validated, not simulated) |
| config.xml   | XML    | Scenario metadata               |
| manifest.xml | XML    | File inventory + SHA-256 hashes |

---

## 🔧 Simulators

| Adapter | Engine                           | Traffic Model                                  | Native inputs written                                 |
| ------- | -------------------------------- | ---------------------------------------------- | ----------------------------------------------------- |
| SUMO    | eclipse-sumo 1.26+               | Microscopic / Mesoscopic                       | net.net.xml, routes.rou.xml, toy.sumocfg              |
| MATSim  | MATSim 15                        | Activity-based QSim; one pass by default       | network.xml, plans.xml, config.xml                    |
| DTALite | path4gmns 0.10+ (DTALiteClassic) | Static path-based user-equilibrium assignment  | node.csv + link.csv + demand.csv + settings.{csv,yml} |

LPSim, POLARIS, and QarSUMO were evaluated and rejected, see the engine evaluations in [`doc/engines/`](doc/engines/).

> **DTALite ships inside `path4gmns`.** Pip-installable, CPU-only, runs on Mac (arm64/x86_64), Linux x86_64, and Windows. The pinned version is in [`lib/dtalite/manifest.json`](lib/dtalite/manifest.json). On macOS the bundled binary needs OpenMP: `brew install libomp`.

---

## 📈 Metrics

- **Consistency between engines**: per-trip RMSE, GEH, KS statistic (engines are compared with each other, not with observed traffic)
- **Scalability**: Wall-clock runtime (engine-only and end-to-end), throughput (completed trips per second)
- **Seed stability**: R = 1 − σ/μ of the mean travel time over engine seeds on the same demand (R = 1 means the same mean, not identical trips); reproducibility itself is checked byte for byte
- **Confidence intervals**: Student's-t 95 % CIs on every per-cell KPI (`evaluation/metrics/confidence.py`)

---

## 🧪 Testing

```bash
pytest tests/ -v             # Fast suite (default, ~30 s): unit + small-bundle integration; slow tests skipped (this run: 607 pass, 148 skip)
pytest tests/ -v --runslow   # Full suite (~20-30 min, pre-ship gate): all 755 tests; 13 SUMO netconvert tests skip on Apple Silicon (arm64), they run on Linux
pytest tests/ -v -k sumo     # SUMO-related tests only
```

See [TESTING.md](TESTING.md) for layout and coverage.

---

## 🏗️ Architecture

SimForge has five subsystems connected through the canonical schema:

```
Data Sources → Generation Pipeline → Canonical Bundle → Adapter Layer → Execution Harness → Evaluation Metrics
```

| Subsystem           | Modules                                                      | Purpose                                                                         |
| ------------------- | ------------------------------------------------------------ | ------------------------------------------------------------------------------- |
| Generation Pipeline | `pipeline/network/`, `pipeline/demand/`, `pipeline/signals/` | OSM + Census → validated canonical bundles                                      |
| Canonical Schema    | `canonical/schema/`                                          | 5-file intermediate representation (network, demand, signals, config, manifest) |
| Adapter Layer       | `adapters/sumo/`, `adapters/matsim/`, `adapters/dtalite/`    | Canonical → simulator-specific format                                           |
| Execution Harness   | `execution/`                                                 | RunSpec-driven benchmark orchestration                                          |
| Evaluation Metrics  | `evaluation/metrics/`                                        | Inter-engine consistency (RMSE, GEH, KS), scalability, seed stability           |

**Key design decisions:**

- **Shared routes**: one deterministic, turn-restriction-aware fastest-path pass at conversion time, driven by SUMO and MATSim; DTALite assigns its own paths
- **MATSim `lastIteration=0` by default**: one pass of the mobility simulation on the shared routes; replanning iterations are optional
- **SHA-256 manifest**: integrity verification before every simulation run
- **Census-based demand**: person schedules from PUMS-based ModelGen data (commutes, school stops, reported commute durations); synthetic, not calibrated to observed travel
- **Signals**: placed at OSM `highway=traffic_signals` nodes and validated, but not simulated by the current adapters
- **One canonical car**: `adapters/common/vehicle_types.py` gives every adapter the same vehicle size (SUMO `length+minGap` = MATSim effective length, DTALite PCE 1.0)

For detailed architecture documentation, see [doc/ARCHITECTURE.md](doc/ARCHITECTURE.md).

---

## 🗺️ Geographic Visualization (opt-in)

A standalone visualization component under `visualization/`
renders **7 map types** from any bundle / benchmark run, OD demand
choropleths on US Census tracts, per-engine link load + congestion +
travel time, cross-engine route diversity, and MATSim-driven flow
animations (mp4/gif/apng). The main SimForge code paths do not import
it, so the locked benchmark numbers are independent of any plot.

```bash
# One-time setup: cache US Census tracts + TIGER roads
python -m tools.download_census_tracts --all-bundled
python -m tools.download_tiger_roads --all-bundled

# Coverage report (what's renderable from what's on disk?)
python -m visualization.generate_maps --scenario chicago_1k_car --dry-run

# Render every available map type
python -m visualization.generate_maps --scenario chicago_1k_car --maps all
```

Output defaults to `visualization/output/<scenario>/`. See
[`visualization/README.md`](visualization/README.md) for the full
catalogue, CLI reference, and the cross-engine interpretation notes
(SUMO ≈ MATSim vs DTALite, PUMS departure bursts, full-day OD
symmetry).

---

## 📚 Documentation

| Document                                                   | Description                                                                                                                                                                                                                                                    |
| ---------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [SETUP.md](SETUP.md)                                       | Installation guide (local + OSM data)                                                                                                                                                                                                                          |
| [doc/PITZER.md](doc/PITZER.md)                             | Supercomputer (OSC Pitzer and Cardinal) setup and SLURM                                                                                                                                                                                                                     |
| [TESTING.md](TESTING.md)                                   | Test suite layout and how to run subsets                                                                                                                                                                                                                       |
| [CHANGELOG.md](CHANGELOG.md)                               | Notable changes per release                                                                                                                                                                                                                                    |
| [doc/ARCHITECTURE.md](doc/ARCHITECTURE.md)                 | End-to-end system architecture                                                                                                                                                                                                                                 |
| [doc/SCENARIO_GENERATION.md](doc/SCENARIO_GENERATION.md)   | Data sources, generation pipeline, demand composition                                                                                                                                                                                                                     |
| [doc/REPRODUCING.md](doc/REPRODUCING.md)                   | Install, run the small-tier benchmark, regenerate scenarios                                                                                                                                                                                                                     |
| [study_results/README.md](study_results/README.md)         | Result files, analysis scripts and figure scripts behind the 2026 paper                     |
| [doc/RESULTS_GUIDE.md](doc/RESULTS_GUIDE.md)               | What each generated figure/table means                                                                                                                                                                                                                         |
| [doc/GLOSSARY.md](doc/GLOSSARY.md)                         | Acronyms and term definitions                                                                                                                                                                                                                                  |
| [doc/SIMULATION_PARADIGMS.md](doc/SIMULATION_PARADIGMS.md) | Macro / meso / micro reference + per-engine support                                                                                                                                                                                                            |
| [doc/LICENSING.md](doc/LICENSING.md)                       | Per-component license declarations                                                                                                                                                                                                                             |
| [doc/DATA_MANAGEMENT.md](doc/DATA_MANAGEMENT.md)           | Data sources, PII policy, retention, ethics                                                                                                                                                                                                                    |
| [doc/EXPERIMENT_LOG.md](doc/EXPERIMENT_LOG.md)             | Build-out and thesis-study journal (historical)                                                                                                                                                                                                                              |
| [doc/CONTAINER_USAGE.md](doc/CONTAINER_USAGE.md)           | Docker / Singularity (GHCR) container workflow                                                                                                                                                                                                                 |
| [doc/MODELGEN_AND_MODES.md](doc/MODELGEN_AND_MODES.md)     | Census ModelGen provenance + travel-mode handling                                                                                                                                                                                                              |
| [doc/engines/](doc/engines/)                               | Engine comparison + LPSim/QarSUMO evaluations                                                                                                                                                                                                                  |
| [canonical/schema/](canonical/schema/)                     | Schema specifications (v0)                                                                                                                                                                                                                                     |
| `adapters/*/MAPPING.md`                                    | Per-adapter field mapping rules                                                                                                                                                                                                                                |
| [visualization/README.md](visualization/README.md)         | Geographic visualization (opt-in, 7 map types)                                                                                                                                                                                                                 |
| [CONTRIBUTING.md](CONTRIBUTING.md)                         | Contribution workflow and code style                                                                                                                                                                                                                           |
| `python help.py`                                           | In-CLI help: curses TUI in a terminal, `python help.py <topic>` (overview / setup / generate / run / scripts / cities / modes / adapters / metrics / evaluation / schema / benchmark / tests / analyzer / visualization / troubleshooting) for paste-safe text |

---

## 📖 Citation

If you use SimForge in your research, please cite it. Citation metadata ships in [CITATION.cff](CITATION.cff), so you can use GitHub's **"Cite this repository"** button (right sidebar) for BibTeX/APA. Tagged releases are archived on Zenodo (DOI badge above) and the full repository history is preserved in the [Software Heritage archive](https://archive.softwareheritage.org/browse/origin/?origin_url=https://github.com/PhanidharAkula/SimForge).

---
