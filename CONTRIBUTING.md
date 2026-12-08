# Contributing to SimForge

SimForge began as a master's thesis at Miami University and is maintained as a reusable cross-simulator benchmarking harness. Contributions that improve reproducibility, broaden simulator coverage, or sharpen the evaluation tooling are welcome.

This document describes the development workflow, the conventions enforced by the test suite, and the bar for changes that touch the _canonical schema_, the adapters, or the evaluation tooling.

---

## Quick start

```bash
git clone https://github.com/PhanidharAkula/SimForge.git
cd SimForge
python setup_simforge.py        # creates .venv, installs deps, downloads MATSim JAR
source .venv/bin/activate
python -m pytest tests/ -q      # fast suite (~30 s): default run skips the slow tests
python -m pytest tests/ --runslow -q   # full suite (~20-30 min): the pre-ship gate
```

The fast `pytest` run is the everyday command (this run: 607 passed, 148 skipped). It covers the unit tests and the small-bundle integration, and skips the slow engine / routing / huge-bundle (200k/500k) tests. The full `pytest --runslow` run is 755 tests across 37 test files with all 5 standard bundles in `scenarios/` (~680 with just the 3 git-tracked bundles). On Apple Silicon (arm64) 13 SUMO netconvert tests skip (netconvert crashes or exits with an error on the bundled networks); they run on Linux.

If `setup_simforge.py` fails, see [SETUP.md](SETUP.md) for the manual install path.

---

## Development workflow

### 1. Branch from `release`

`release` is the default branch; tagged releases are cut from it and archived on Zenodo (concept DOI 10.5281/zenodo.21385983). Base your work on it:

```bash
git checkout release
git pull origin release
git checkout -b your-feature-branch
```

### 2. Write the test first

The 755-test suite (with all 5 bundles, ~680 with just the 3 tracked) is the only thing standing between a "small fix" and a silently broken adapter. A `slow` pytest marker gates the heavy tests: default `pytest` runs the fast suite (~30 s), and `pytest --runslow` runs the full suite (~20-30 min) before a PR. The test layout (per `TESTING.md`):

| Test file                         | Tests  | Covers                                                                                                                            |
| --------------------------------- | ------ | --------------------------------------------------------------------------------------------------------------------------------- |
| `test_adapter_determinism.py`     | 8      | Byte-identical re-runs across all adapters                                                                                        |
| `test_sumo_adapter.py`            | 4      | SUMO adapter input/output shape                                                                                                   |
| `test_matsim_adapter.py`          | 26     | MATSim adapter (incl. Phase 12.1 route-text format pin)                                                                           |
| `test_dtalite_adapter.py`         | 46     | DTALite adapter, writers, settings, demand-driven zoning, determinism, output parsing                                             |
| `test_fidelity_metrics.py`        | 21     | RMSE, GEH, KS                                                                                                                     |
| `test_metrics_travel_time.py`     | 2      | tripinfo.xml parser                                                                                                               |
| `test_reproducibility_metrics.py` | 15     | R-score, edge cases (μ → 0)                                                                                                       |
| `test_scalability_metrics.py`     | 8      | SimulationTimer, throughput, hardware info                                                                                        |
| `test_validator.py`               | 2      | Bundle validator (manifest + referential integrity)                                                                               |
| `test_scenario_data_integrity.py` | 36 × N | Per-bundle hash, manifest, SCC, demand integrity (N = bundles in `scenarios/`)                                                    |
| `test_pipeline_e2e.py`            | 20     | OSM fetch → bundle → adapter → metrics                                                                                            |
| `test_scc.py`                     | 14     | Iterative Kosaraju + bundled-network coverage                                                                                     |
| `test_feasibility.py`             | 19     | Shared SCC-based cross-engine trip filter (mode-aware, V5+)                                                                       |
| `test_analyze_benchmark.py`       | 24     | Mode-aware grouping, identity fallback, all table renderers                                                                       |
| `test_osm_fetch.py`               | 20     | OSM/Overpass fetch (mocked), bbox validation, cache pinning                                                                       |
| `test_demand_generators.py`       | 21     | Uniform / gravity / peak-hour generators, SCC-restricted OD                                                                       |
| `test_engine_smoke.py`            | 4      | Real-binary SUMO/MATSim/DTALite smoke (skip if missing)                                                                           |
| `test_audit_fairness.py`          | 40     | Q1–Q5 audit + 5-layout detector (Phase 12+ mode-segmented + back-compat)                                                          |
| `test_run_benchmark.py`           | 28     | BenchmarkHarness explicit-output, prep-cache hot/cold, bundle-hash invalidation, scoped_base collapse, per-cell failure isolation, engine_options checks |
| `test_runspec.py`                 | 23     | RunSpec/RunConfig schema: mode aliases, repeats/timeout/seed_increment guards, YAML loading                                       |
| `test_run_cli.py`                 | 3      | run.py parity with the harness (failure isolation, monotonic timing)                                                              |
| `test_demand_composition.py`      | 7      | V5+ Phase 10, `purpose` column tally, AM/PM split, chain legs                                                                     |
| `test_parse_model_file.py`        | 27     | ModelGen parser + V5 Phase 5 JWTRNS + Phase 9 HBSchool helpers                                                                    |
| `test_turn_restrictions.py`       | 17     | V5+ Phase 7, OSM restriction parser, BFS, DTALite movement.csv                                                                    |
| `test_vehicle_types.py`           | 19     | V5+ Phase 11, canonical car constants, cross-engine equivalence                                                                   |
| `test_confidence.py`              | 18     | Student's-t 95% CI core + edge cases                                                                                              |
| `test_adapter_contract.py`        | 6      | Three-function adapter contract regression                                                                                        |
| `test_canonical_routes.py`        | 12     | Phase 14 shared parallel route cache (fastest + BFS)                                                                                          |
| `test_generate_scorecard.py`      | 22     | Scorecard renderer (`tools/generate_scorecard`)                                                                                   |
| `test_recover_partial_summary.py` | 6      | Partial-summary recovery from interrupted runs                                                                                    |
| `test_visualization.py`           | 13     | Visualization component (loaders, coverage, CLI)                                                                                  |
| `test_matsim_run_options.py`      | 10     | MATSim end-link modes, SUMO-meso link capacity, qsim params, replanning options (toy network, fast) |
| `test_sumo_statistics.py`         | 5      | SUMO stats.xml counts and per-vehicle teleports from the error log |
| `test_sumo_connections.py`        | 5      | Every route move present in SUMO's compiled network (connection file, prep check) |
| `test_engine_process.py`          | 6      | A time limit or Ctrl-C stops the real engine process behind a wrapper; every SUMO launch uses it |
| `test_network_filter.py`          | 44     | PBF car-road filter (OSMnx drive / drive_service rules, end-to-end slice) |
| `test_fastest_routing.py`         | 10     | Fastest free-flow routing, turn restrictions, tie-break, algorithm switch, cache keys |

If you change adapter behaviour, run the determinism tests _and_ the relevant adapter tests, the determinism tests catch silent file-format regressions that the adapter unit tests miss.

### 3. Run the canonical stress test

If your change could affect benchmark numbers, regenerate the headline matrix and confirm it still produces the values published in `CHANGELOG.md` (most recent addendum):

```bash
python -m execution.run_benchmark runspecs/benchmark_small.yaml
python -m evaluation.analyze_benchmark runs/benchmark_small/benchmark_results_benchmark_small.json
```

If the numbers move, file the new numbers as a new `CHANGELOG.md` entry, do not silently shift the published table.

### 4. Open a pull request

PR description should include:

- One-sentence summary of the user-visible change.
- Test counts before/after if you added/modified tests.
- A `runs/benchmark_small/benchmark_results_benchmark_small.json` diff (or "no benchmark impact") if you touched the adapter, scenario pipeline, or evaluation code.

---

## Code conventions

### Python

- **Python 3.10+** (the test bench uses 3.13.2). Type hints are encouraged but not enforced.
- **Black-compatible formatting**: 88-column lines, double-quoted strings.
- **Imports**: stdlib → third-party → first-party, grouped with blank lines.
- **No comments without a "why"**: avoid restating what the code does. Comments earn their place when they document a non-obvious constraint, a workaround, or a hidden invariant.

### File-based execution only

SimForge adapters are intentionally file-based: input XMLs in, output XMLs/JSONs out. **Do not introduce TraCI, Py4J, or other live-protocol bindings**, they break byte-identical determinism and complicate the audit trail. If you need runtime interaction, write the events to disk and parse them post-hoc.

### Determinism is non-negotiable

Every adapter run with the same `(scenario, seed)` MUST produce byte-identical output. The `test_adapter_determinism.py` tests will catch:

- Timestamps embedded in output files (use the seed-derived deterministic time instead).
- Hash-randomised dict iteration order leaking into XML attribute order.
- Floating-point summation order (use `sorted()` before reducing).

### Errors that should crash, do crash

Don't add try/except around `pipeline/`, `adapters/`, or `evaluation/` code paths to "make it more robust". A silent failure in the adapter is the worst possible outcome, it produces a `benchmark_results_<runspec>.json` with subtly wrong numbers that look fine. Crash loudly; the harness will record the failure in the `runs[]` summary.

---

## Adding a new simulator adapter

The minimum surface area for a new adapter `adapters/<engine>/`:

1. **`<engine>_adapter.py`** with the three module-level functions that `tests/test_adapter_contract.py` checks:
   - `prepare_<engine>_inputs(scenario_path, output_dir, ...)`, write engine-native input files + `feasibility_report.json`.
   - `run_<engine>(config_path, timeout_s, ...)`, invoke the engine and write its outputs.
   - `parse_<engine>_output(output_dir)`, return the canonical metric dict.
2. **`cli.py`**, thin argparse wrapper for one-off invocation.
3. **A determinism test** added to `tests/test_adapter_determinism.py`.
4. **A unit test file** `tests/test_<engine>_adapter.py` mirroring the SUMO/MATSim style.
5. **Shared feasibility filter**, your adapter MUST take its trip set from the shared SCC and feasibility filter in `adapters/common/feasibility.py` (and, if the engine accepts routes, the shared routes in `adapters/common/canonical_routes.py`) and write the report with `write_feasibility_report`. This is what lets the audit verify that every engine receives the same admissible trips.

Update `runspecs/benchmark_small.yaml` and `evaluation/analyze_benchmark.py`'s engine list once the adapter is green.

---

## Adding a new scenario tier

Place a generation script in `scripts/` named `NN_<short_name>.py` where `NN` continues the existing 01 – 05 sequence. The script should:

1. Call `generate.py` with the appropriate `--city`, `--trips`, `--modes`, and `--time` flags.
2. Write to `scenarios/<scenario_id>/`.
3. Run `python -m pipeline.validation.validate_bundle scenarios/<scenario_id>` at the end and exit non-zero on failure.

Bundles whose files exceed GitHub's 100 MB limit (the 200K and 500K tiers) should **not** be committed to the repo. Add the scenario id to `SCENARIO_GENERATION.md` and `SETUP.md` so future contributors know to regenerate it locally.

---

## Documentation changes

The doc set is intentionally consolidated, please don't introduce new top-level `.md` files without a discussion. The current layout:

| Audience    | File                         | Scope                                                 |
| ----------- | ---------------------------- | ----------------------------------------------------- |
| Newcomer    | `README.md`                  | Hook + 60-second orientation                          |
| Newcomer    | `SETUP.md`                   | Install + first run                                   |
| Newcomer    | `CONTRIBUTING.md`            | This file                                             |
| Reproducer  | `study_results/README.md`    | Result files and scripts behind the 2026 paper        |
| Reproducer  | `doc/REPRODUCING.md`         | End-to-end reproduction of the thesis study           |
| Reproducer  | `doc/RESULTS_GUIDE.md`       | Per-figure / per-table interpretation                 |
| Implementer | `doc/ARCHITECTURE.md`        | Subsystem boundaries, data flow                       |
| Implementer | `doc/SCENARIO_GENERATION.md` | Canonical bundle anatomy, generator pipeline          |
| Maintainer  | `CHANGELOG.md`               | Per-commit user-visible change log                    |
| Maintainer  | `TESTING.md`                 | Test layout + per-file counts                         |
| Reader      | `doc/GLOSSARY.md`            | Acronyms and domain terms                             |
| Visualizer  | `visualization/README.md`    | Opt-in geographic-map renderer                        |

Documentation that duplicates information in another file is technical debt, link, don't restate. If a number appears in two places, only one of them is right after the next change.

---

## Reporting bugs

Open a GitHub issue with:

1. The `benchmark_results_<runspec>.json` snippet (or `feasibility_report.json`) showing the unexpected value.
2. The exact command line you ran.
3. The output of `python -c "import sys, platform; print(sys.version, platform.platform())"` plus `sumo --version` and `java -version`.
4. The commit hash from `git rev-parse HEAD`.

Determinism bugs are highest priority, if `python -m pytest tests/test_adapter_determinism.py` fails on your machine but passes on another, that is a P0.

---

## Licence and citation

SimForge is licensed under Apache 2.0 (see `LICENSE`). If you use it in published work, please cite the software through `CITATION.cff` (GitHub's "Cite this repository" button) or its Zenodo DOI, 10.5281/zenodo.21385983.
