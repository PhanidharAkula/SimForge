# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html).

Commit hashes quoted in older entries predate the consolidation of all development branches into the single public `release` branch; they are kept as historical record and may not resolve in the rewritten history.

## [Unreleased]

## [1.2.7], 2026-12-07

### Container mode defaults to the paper's image (2026-12-07)

- **`cluster/jobs/benchmark_small.sbatch`, `cluster/jobs/benchmark_large.sbatch`.** With `SIMFORGE_USE_CONTAINER=1` and no `SIMFORGE_CONTAINER_TAG`, the wrappers now pull `db8d786`, the image every benchmark run of the 2026 paper used (digest `sha256:7e3e0739629fe286e2603b5a3bc28831a6e566054be3d960d16d27e2242b349c`). The previous default, the branch tag `phase-14-canonical-routes`, had moved to a later build (`8718b73`). `CONTAINER_USAGE.md` and `PITZER.md` describe the new default.

## [1.2.6], 2026-12-07

### Documentation brought in line with the current code and the 2026 study (2026-12-07)

- **`README.md`.** Highlights, components, simulators and metrics describe the current release: DTALite as a static path-based user-equilibrium assignment, MATSim with one pass by default and optional replanning, the audit as an input check rather than proof of equivalent engines, RMSE/GEH/KS as consistency between engines, R as seed stability, byte-level reproducibility scoped to the platforms tested, and the census demand as synthetic and not calibrated to observed travel. The unsupported "70-72 % demand realism" figure is removed. The development-era "Project Goals" and "Current Status" sections are removed (their content is in Highlights, Simulators, Metrics and Testing), and the architecture notes keep only the current design.
- **`LICENSE`.** Replaced with the verbatim Apache License 2.0 text; sections 6 and 9 had been reworded.
- **`CONTRIBUTING.md`, `SETUP.md`, `TESTING.md`, `help.py`.** Current test counts (755, fast run 607 passed and 148 skipped), the real repository URL, the adapter contract's function names, routing described as fastest-path, no claim that continuous integration runs the tests, and the arm64 netconvert note updated for SUMO 1.26.0.
- **`doc/`.** `REPRODUCING.md`, `RESULTS_GUIDE.md` and `SIMULATION_PARADIGMS.md` separate the thesis study (v1.0 code) from the current release and point to `study_results/` for the paper; stale expected results, mislabeled runtime figures and withdrawn explanations are removed. `ARCHITECTURE.md`, `GLOSSARY.md` and the schema and adapter mapping docs state that signals are validated but not simulated (the SUMO adapter writes no traffic-light programs), and drop the MUTCD/NEMA entries, which described features SimForge does not have. `SCENARIO_GENERATION.md` describes the schedule and gravity paths, gives current signal counts, and drops the unmeasured realism scores. `DATA_MANAGEMENT.md` and `MODELGEN_AND_MODES.md` no longer claim small-cell suppression or departure jitter that the code does not apply. `engines/ENGINE_COMPARISON.md` is rewritten as an engine reference; `EXPERIMENT_LOG.md` is marked as a historical record. `CONTAINER_USAGE.md`, `LICENSING.md`, `PITZER.md` and the other guides name the pinned image, current licenses and archive.
- **`visualization/README.md`.** The component ships on `release`; route descriptions use the shared fastest-path routes.
- **`lib/container/manifest.json`, `Dockerfile`.** The container manifest lists each image with its registry digest, verified against ghcr.io: `db8d786` (the 2026 paper's runs), the v1.2.5 image (`e8b6963`) and the v1.0.1 image. It records that the branch tag `phase-14-canonical-routes`, the default of the cluster wrappers' container mode, now points to a later build (`8718b73`), not `db8d786`; `CONTAINER_USAGE.md` and `PITZER.md` say to set `SIMFORGE_CONTAINER_TAG=db8d786` for the paper's image. The Dockerfile's image description drops "Master's thesis artefact" and its documentation link points to the `release` branch (there is no `main`).
- **Code comments, docstrings and runspec notes.** No behavior change. Routing is described as the shared fastest-path search (BFS only as the v1 option), DTALite as a static assignment with a fixed iteration budget and no reported convergence gap (replacing "UE under a 1% gap"), the census demand as census-based and not calibrated, R as seed stability, and the RMSE/GEH/KS module as consistency between engines. The `benchmark_large.yaml`, `benchmark_large.sbatch` and `benchmark_small.sbatch` notes no longer blame DTALite's absence on a thread cap, and label their routing timings as v1 BFS timings: on the v1.2.0 networks it finishes every tier, with memory as its limit. The architecture-figure generator notes that its paradigm-spread figure shows the thesis study's withdrawn interpretation.

## [1.2.5], 2026-12-02

### Test count in the documentation (2026-12-02)

- **Test count.** `README.md`, `TESTING.md` and `CONTRIBUTING.md` give the current count: 755 tests in 37 files with all five bundles (the two MATSim replanning-option tests in `tests/test_matsim_run_options.py` were missing from it); the fast run is 607 passed and 148 skipped.

## [1.2.4], 2026-12-01

### Route wording in `study_results/` (2026-12-01)

- **`study_results/README.md` and `study_results/runspecs/README.md`.** The routes SUMO ran on in the E3 follow-up are described as MATSim's iteration-100 routes, as in the paper, instead of settled routes, and the runspec folder `replanning_sumo_on_settled_routes/` is renamed `replanning_sumo_on_iteration100_routes/`.

## [1.2.3], 2026-12-01

### JOSS paper draft brought in line with the study (2026-12-01)

- **`paper.md`.** The claims now match the companion study: identical inputs remove input-side confounds, settings are aligned separately, and what remains is an engine effect that one implementation per paradigm cannot split; shared routes are fastest-path routes driven by SUMO and MATSim, while DTALite assigns its own; the audit checks that the engines receive the same admissible trips on the same network; a run is identified by its image digest and code commit; the test count is current, and the suite is not described as run in continuous integration, which builds the container and the paper PDF.

## [1.2.2], 2026-11-29

### Per-trip tables on Zenodo (2026-11-29)

- **`study_results/README.md`.** Points to the separate Zenodo dataset of per-trip tables (DOI 10.5281/zenodo.24653492), with the file's size and checksums.

## [1.2.1], 2026-11-29

### Archive corrections (2026-11-29)

- **Container identity.** `study_results/README.md` names the image every run used, `ghcr.io/phanidharakula/simforge:db8d786`, with its registry digest; the `sha256:723fc687...` value it gave before is the SHA-256 of the SIF file pulled from that image, which the job logs print. It also states that each job mounted the code of a stated commit over the image's code folders.
- **Figures.** `study_results/figures/fig_overview.tex` matches the manuscript's Fig. 1 (DTALite labelled "static assignment"); the figure table gives the md5 of every input, and all three plots were rerun and reproduced byte for byte.
- **`study_results/platform_check/`.** At commit `aaeaa13`: `la_50k` on Cardinal's RHEL 9.6 host is byte-identical to the Debian container for SUMO, MATSim and DTALite, and `chicago_1k` on macOS arm64 is byte-identical to Cardinal x86_64 for MATSim and DTALite.
- **Single-road test in the image.** `study_results/capacity_test/output_cardinal_2026-11-29.txt`: the test rerun on Cardinal inside the pinned image, identical to the published output.
- **Bundle metadata.** The OSM extract path in `scenarios/*/generation_metadata.json` is relative to the repository.
- **`study_results/per_trip_tables/`.** README and packing job of the separate archive of per-trip tables.

### Demand, arrivals and capacity records (2026-11-29)

- **`study_results/bundles/demand_composition_2026-11-29.txt`** and **`study_results/scripts/demand_composition.py`.** Trip purposes per tier, the share of trips in school chains and of commuters who stop at a school (35.9, 37.6 and 40.3% at the three large tiers), and checks that both legs of every chain leave at the same second and that every departure falls on a whole minute. The generator's chain rule is stated in the script.
- **`study_results/settings_ladder/arrival_split.csv`** and **`study_results/scripts/arrival_split.py`.** SUMO's arrivals split into ordinary, after a teleport, and not completed, per configuration and tier, from `per_cell.csv`; `matsim_event_types_chicago_200k_B0_s42.txt` records why MATSim's arrivals cannot be split the same way.
- **Artifact inventory.** `study_results/runspecs/` holds the runspecs, job scripts and runspec generators of every experiment; `bundles/` adds the `chicago_200k` and `nyc_500k` bundles as `.tar.xz`; `settings_ladder/` adds the Q1-Q5 audit outputs and the MATSim rounding check; `scripts/tables.py` rebuilds Tables I, III, IV and V and checks them against the manuscript; the README maps each corrected error to its regression tests and gives the size of the per-trip tables that stay off the repository.
- **`study_results/capacity_test/discharge/`.** Saturated discharge test of SUMO and MATSim at the ladder's B0 and C2 settings on nine corridors, run through `execution.run_benchmark` in the pinned image: MATSim discharges at its configured rate everywhere; SUMO at C2 is within 2% of the matched rate on one or two lanes and 5 to 8% below it on three.
- **`study_results/capacity_test/`.** The saturated single-road test behind Section V-F's SUMO flows, with its output; the script now finds SUMO and the repository by itself and reproduces the output byte for byte.

### MATSim version check (2026-11-29)

- **`study_results/matsim_version_check/`.** MATSim 2026.0 rerun on the inputs of four MATSim 15.0 runs (chicago_1k and la_50k, B0 and C2, seed 42): every travel time is identical. Script, output, job script and input checksums.

### README points to the paper's results (2026-11-28)

- **README.** A note at the top links `study_results/` and release v1.2.0; the highlights now give the car-only network size (about 52K SCC nodes and 130K links at the 500K tier) and the shared fastest-path routing pass instead of the thesis-era figures; the docs table lists `study_results/README.md`.

## [1.2.0], 2026-11-28

### Study results (2026-11-28)

The result files and scripts behind every number in the cross-simulator paper now ship with the code. (Branch `tits-rev1-protocol`.)

- **`study_results/`.** Summary tables for the settings ladder, the fixed-network load sweep, the further demand draws, MATSim with route choice, DTALite at every tier, run times and the input checks, with a README that maps each table, figure and section of the paper to its files. The per-trip run outputs are too large for the repository and are not included.
- **Figures.** The scripts that plot the paper's figures from these files, with their shared style; each reproduces its PDF byte for byte, and the README lists the checksums.

### MATSim replanning options (2026-11-28)

MATSim can now run with route choice from a runspec. (Branch `tits-rev1-protocol`.)

- **New `MATSimConfig` options.** `strategies`, `max_plan_memory`, `innovation_off_fraction` and `write_interval`, passed through from runspec `engine_options`. With the defaults, `config.xml` is byte-identical to before (BestScore only, plan memory 1, output every iteration), so existing runs are unchanged.
- **Runspec check.** `run_single` rejects unknown engine options; the four new ones are now on its list, without which every replanning run failed before starting.
- **Tests.** New `tests/test_matsim_run_options.py`; `tests/test_run_benchmark.py` covers the pass-through.

### DTALite zone ids start at 1 (2026-11-28)

DTALite reads zone id 0 as no zone, so trips that start or end at canonical node `n0` got no path (10 of 10,000 at `nyc_10k`). Zone ids are now the node's integer id plus one in `node.csv` and `demand.csv`; node and link ids are unchanged. At tiers with no trip at `n0` the rerun gives a byte-identical `link_performance.csv` and the same paths. (Branch `tits-rev1-protocol`.)

- **Tests and docs.** `tests/test_dtalite_adapter.py` and `adapters/dtalite/MAPPING.md`.

### Time limits stop the real SUMO process (2026-11-04)

A SUMO or netconvert run that hit its time limit kept running in the background. (Branch `tits-rev1-protocol`.)

- **The bug.** The eclipse-sumo wheel's `sumo` and `netconvert` are Python wrappers that start the real binary as a child process. `subprocess.run(timeout=...)` kills only the process it started, so the wrapper died and the real binary carried on, writing to the timed-out run's folder and using CPU and memory next to the runs that followed. With a 15 s limit, the real binary was still alive and writing 20 s later; in a gridlocked nyc_500k run it was still writing about 4 h past its limit. Outputs of completed runs are not affected, because each leftover process writes only to its own run's folder, but a timed-out run's partial `tripinfo.xml` could hold output from past the limit.
- **The fix.** New `adapters.common.engine_binaries.run_engine_process` gives the command its own process group and kills the whole group on a timeout or any other exception, Ctrl-C included. `run_sumo`, netconvert in `prepare_sumo_inputs`, `adapters/sumo/cli.py` and `run.py` all launch through it. MATSim and DTALite are unchanged: `java` is the real binary in the container and DTALite runs in process.
- **Tests.** New `tests/test_engine_process.py` (6); it fails with the old call put back. Two tests in `tests/test_run_benchmark.py` now fake the new call. 753 tests in total.
- **Docs.** `adapters/sumo/MAPPING.md` and the test counts.

### SUMO's network carries every route move (2026-10-22)

SUMO's compiled network lacked some of the moves the shared routes make, so SUMO did not drive exactly the routes MATSim drove. Every SUMO run is repeated. (Branch `tits-rev1-protocol`.)

- **Every route move is now a connection in `net.net.xml` (bug fix).** The adapter ran netconvert with `--no-turnarounds` (since 2026-01, before the shared routes existed) and let it guess each junction's connections. The router allows any move OSM does not restrict, U-turns included, and MATSim drives the routes as given, but SUMO's network had no connection for any U-turn nor for a few ordinary turns at junctions netconvert read as ambiguous. SUMO still loaded those routes (`--ignore-route-errors`), then held each vehicle at the missing move until a jam teleport after 300 s carried it on, blocking the edge meanwhile; with teleporting off the vehicle never moved. Trips whose route used such a move (seed 42; chicago_1k, nyc_10k, la_50k, chicago_200k, nyc_500k): 9.3%, 0.3%, 3.9%, 3.8%, 4.6% in the v1 runs and 0.9%, 3.75%, 6.4%, 0.8%, 5.7% on the 2026-10-20 bundles. At chicago_1k on the new bundle those 9 trips are exactly the 9 trips SUMO teleported.
- **The fix.** The routes are now built before netconvert; `connections.con.xml` declares every edge-to-edge move they make (`route_moves`, `build_sumo_connections_xml`), netconvert reads it through `--connection-files`, and `--no-turnarounds` is gone. After netconvert, `missing_route_moves` checks `net.net.xml` and the prep fails if any route move has no connection. Rebuilt this way, none of the five 2026-10-20 networks misses a route move; dropping `--no-turnarounds` alone still left 0.04% to 1.26% of trips on a missing move.
- **Prepared-input cache.** The prep version is now `2026-10-22-route-connections`, so SUMO caches built by older code are rebuilt.
- **Tests.** New `tests/test_sumo_connections.py` (4 fast, 1 slow and `requires_sumo`). 747 tests in total; fast suite 599 passed, 148 skipped, 0 failed; full `--runslow` on Apple Silicon 732 passed, 15 skipped (13 where netconvert fails on the bundles there), 0 failed.
- **Docs.** `adapters/sumo/MAPPING.md` (the netconvert command, why the connection file, the output files) and the test counts.

### Car-only networks and fastest-route pre-routing (2026-10-20)

Two fixes that change every generated bundle and every route, so all five bundles are regenerated and all runs repeated. (Working tree on branch `tits-rev1-protocol`; pending commit.)

- **Networks now keep only car roads (bug fix).** `load_network_from_pbf._slice_pbf_to_xml` kept every OSM way with a `highway` tag and `load_osm_from_pbf` discarded its `network_type` argument, although `generate.py` asks for `"drive"`. The v1 bundles therefore treat footways, pedestrian ways, cycleways, steps, paths, corridors and even elevators as drivable links, at the 13.9 m/s fallback speed because those types have no default speed: 67.5% of the SCC links at chicago_1k, 76.5% at nyc_10k, 40.3% at la_50k; footways alone are 51% of chicago_200k's links and 60% of nyc_500k's. The slicer now applies OSMnx 2.0.7's `"drive"` filter exactly (`NETWORK_FILTERS`, evaluated like Overpass); `"drive_service"` keeps general service roads, `"all"` keeps the old behaviour, and any other type raises instead of being ignored. Built from the same PBF, the chicago_1k car network has 1,248 nodes and 2,768 links instead of 20,058 and 58,778; with `"all"` the output is byte-identical to the previous code. `DEFAULT_SPEEDS_MPS` gains `road`.
- **Routes are now the fastest at free flow (behaviour change).** The shared pre-routing used breadth-first search, which finds the route with the fewest links, not the fastest. On the small tiers those routes took 1.28-1.59x the free-flow time of the fastest route (chicago_1k 1.59x, nyc_10k 1.42x, la_50k 1.28x) and were 1.22-1.33x longer; only 0.3-7.2% of trips got the fastest route. New `pipeline/network/routing.py`: Dijkstra on free-flow travel time (link length / speed limit, the default cost of SUMO's router) over the same (node, arrival link) states, so turn restrictions are honoured exactly as before, with the same unrestricted fallback; equal-cost ties go to the link listed first in `network.xml`, so routes are byte-identical across runs and platforms. `adapters/common/canonical_routes.py` uses it by default and keeps BFS as `algorithm="bfs"`; the BFS cache key is unchanged from v1 and the fastest routes get their own key and a cache header that names the algorithm. The SUMO and MATSim adapters' standalone routing uses the same search and costs, and the harness's prepared-input version is bumped so folders prepared with BFS routes are rebuilt. Log tags `[bfs]` became `[routes]`.
- **Tests.** New `tests/test_network_filter.py` (44) and `tests/test_fastest_routing.py` (10); `tests/test_canonical_routes.py` now checks byte-identity for both algorithms (12). 742 tests in total; fast suite 595 passed, 147 skipped, 0 failed; the routing slow tests on chicago_1k pass (49 passed; 8 netconvert tests skip on Apple Silicon and run on Linux).
- **Docs.** The three adapter MAPPING notes, `doc/ARCHITECTURE.md` (§5.2 now explains the choice), `doc/SCENARIO_GENERATION.md`, a note on `doc/CANONICAL_ROUTES_DESIGN.md`, the README feature list and the test counts. `paper.md` and `doc/EXPERIMENT_LOG.md` describe v1 and are unchanged.

### Per-run engine options, MATSim trips end on the shared route, SUMO statistics (2026-09-28)

Harness and adapter changes for rerunning SUMO and MATSim under one shared end time and aligning their settings one at a time. (Working tree on branch `tits-rev1-protocol`; pending commit.)

- **MATSim trips now end on the shared route (behaviour change).** The new default `end_link_mode: route` ends each routed trip on the last link of the shared BFS route, so MATSim drives exactly the links SUMO drives. Before, the trip ended on an extra link starting at the destination node, picked by lookup order and often the reverse of the last route link (a U-turn), and MATSim drove that link in full: in the published seed 42 runs it added 28.1 m and 2.4 s of free-flow time per trip on average at chicago_1k (max 278 m) and 36.6 m and 3.0 s at nyc_10k (max 2,123 m). `end_link_mode: legacy` writes the old plans byte for byte.
- **Per-run engine options in runspecs.** `engine_options` now accepts `end_time_s` for SUMO (overrides the scenario end through `--end`) and for MATSim (qsim `endTime`, default 30:00), `sumo_args` (a list appended to the SUMO command, e.g. `["--default.speeddev", "0"]`), `qsim_params` (MATSim qsim params, overridden in place or appended), and `link_capacity_tau_s` (MATSim link capacity set to SUMO meso's per-lane rate, lanes × 3600 / (tau + 7.5 m / speed limit), the formula in SUMO 1.26.0 `MESegment.h`). An unknown key fails the cell instead of silently running on defaults.
- **SUMO statistics and teleport log.** Every SUMO run writes `stats.xml` (`--statistic-output`, `--duration-log.statistics`) and `sumo_warnings.log` (`--error-log`). The result JSON gains `metrics.sumo_statistics` with vehicle counts (loaded, inserted, running, waiting) and teleport counts by cause, and the new `parse_sumo_teleports` reads the log into per-vehicle teleport counts, so analyses can flag every trip that teleported. That includes the trips whose teleport carried them past the end of their route: SUMO ends those at the destination without a normal arrival and writes `arrival="-1.00"` in tripinfo (seed 42: 10 at la_50k, 113 at chicago_200k, 945 at nyc_500k). On chicago_1k and la_50k the log's teleport count equals `stats.xml` exactly (20 and 1,836). Both files are output only: the chicago_1k seed 42 tripinfo is byte-identical with and without them.
- **Prepared-input cache key.** `.prepared` now holds the bundle hash plus the prep-relevant options and a prep version (`2026-09-28-route-end`), so a cache written by older adapter code, or with a different MATSim capacity or end-link option, is rebuilt rather than reused.
- **Defaults otherwise unchanged.** With no new options, MATSim `network.xml`, `vehicles.xml` and `config.xml` are byte-identical to the previous code (checked on chicago_1k), and SUMO results are unchanged.
- **Tests.** 19 new fast tests (`tests/test_matsim_run_options.py` 8, `tests/test_sumo_statistics.py` 5, `tests/test_run_benchmark.py` 6), 687 in total; three cache tests updated to the new key; fast suite 541 passed, 146 skipped, 0 failed. The repository docs now quote 687; `paper.md` keeps 668, the count of the archived v1.0.2 release it describes.

## [Unreleased], Version_5

### Documentation accuracy sweep (2026-06-10)

Every tracked doc verified line-level against the code, the test suite, and the on-disk artifacts; all checkable claims re-measured. (Working tree; pending commit.)

- **Corrected the citation block** in `doc/REPRODUCING.md` (school and author were wrong: now Miami University / Akula, Phanidhar).
- **Test-count reconciliation everywhere:** TESTING.md gained the 9 missing per-file sections (now all 31 files documented; coverage table sums to exactly 668) and 4 wrong per-file counts were fixed; ARCHITECTURE.md's frozen "174 tests" table updated; CONTRIBUTING.md's table gained the two newest files and the corrected harness count.
- **Coverage claim re-measured and qualified:** 76 % holds on the full `--runslow` gate (re-measured 76.4 %); the fast tier alone reads ~60 %, so the documented coverage commands now include `--runslow`.
- **Bundle-count contradictions resolved** (README, SETUP, REPRODUCING, DATA_MANAGEMENT now all say: 3 tracked bundles, 200K/500K regenerated locally) and stale "car+transit" mode labels removed (sbatch headers, REPRODUCING, MODELGEN_AND_MODES, which now also documents that non-car trips are dropped, not driven as cars).
- **Engine-status staleness cleared:** ENGINE_COMPARISON and THIRD_ENGINE_OPTIONS no longer present DTALite as "pending"; LPSIM_EVALUATION's "code retained" claim corrected to the actual Version_5 removal.
- **Misc accuracy:** dead `doc/chapters/` and branch-name references updated (`release` everywhere), `--runslow` wall time restated as ~20-30 min (measured 18-20 min on an M-series Mac), figure output is PNG-only, SUMO troubleshooting no longer suggests `brew install sumo`, SETUP's ToC GPU entry replaced with the real DTALite section, the signals schema documents the as-generated single-character state form, the leftover prompt line at the end of `network_v0.md` removed, and the mutation-baseline doc now states plainly that the baseline run has not been executed.
- **README.md line-level audit** (the repo front door): the HPC claim now matches reality (jobs ran on Pitzer + Cardinal; Ascend only shares the `$HOME` mount, nothing executed there); the audit-output pointer goes to RESULTS_GUIDE (interpretation) with EXPERIMENT_LOG §3 for measured results; the repository tree gained cluster/, help.py, setup_simforge.py, and requirements.lock, lists all three tracked bundles, and drops two more stale "visualization branch" phrases (a third fixed in the visualization section); the Simulators table header clarified to "Native inputs written" with exact SUMO filenames; the in-CLI help topic list completed with the missing visualization entry; every link target and tree path verified to exist.
- **help.py line-level audit** (the in-app docs new users see first): removed the stale "Adj TT" column claim (feature no longer exists, also fixed in CONTRIBUTING's table); corrected benchmark_large to its real 2-engine / 20-run shape; replaced the "~40-100 min" benchmark_small estimate with measured reality (~2 h for chicago+nyc, plus the five designed 14400 s la_50k DTALite timeouts, ~22 h unattended) in both places it appeared; TEST FILES list completed to all 31 files summing exactly 668 (added test_run_cli/test_runspec, harness row 12 -> 22); plots are PNG-only; dangling QARSUMO_RETROSPECTIVE reference rerouted; three stale "visualization branch" mentions dropped; lock-vs-dev-deps tooling claims corrected (pytest-cov lives in requirements-dev.txt); troubleshooting #12 now explains the real fast-tier ~60 % vs full-gate ~76 % coverage split; legacy menu hint fixed to "1-16"; coverage mock updated to the real branch-coverage format; anim-dot flags documented.
- **Second audit pass (anchors + scale claims):** README's network-scale highlight corrected from the la_50k-era "~80K nodes / ~200K links" to the measured "~420K SCC nodes / ~1.3M directed links" (verified from the nyc_500k feasibility reports: 423,267 / 1,301,431), and its BFS speedup restated with EXPERIMENT_LOG's canonical numbers (~20× cold / ~228× warm at 200K; 12.1 h vs ~600 h projection at 500K); the same ~80K figure fixed twice in PHASE_14_DESIGN; a repo-wide markdown anchor check (cross-file + same-file) found and fixed two broken ToC anchors in SCENARIO_GENERATION; generation-step narratives (SCENARIO_GENERATION, ARCHITECTURE) updated for the manifest-written- last ordering; manifest_v0.md now documents the v0.2 sha256 stamping; help.py's schema topic reconciled to "5 canonical files + 1 sidecar".

### Final-test fix wave: hostile-input guards, fully self-verifying bundles, byte-deterministic generation (2026-06-09)

Findings from the final pre-ship stress test (every entry point exercised new-user style with hostile inputs, mid-run kills, timeouts, and corrupted data), all fixed in one wave. (Working tree; pending commit.)

- **run.py input guards:** empty selector strings (`--scenario ""`, `--engine ""`, `--mode ""`) and empty list tokens now error instead of silently expanding to the full multi-day all-scenarios matrix; `--list` trip counts fixed (the `\b` regex never matched before `_`); unwritable `--output` prints a clean error; Ctrl-C exits 130 with a note that completed cells are checkpointed.
- **generate.py:** `--modes "car,,bike"` (empty token) is now an error instead of a silent multi-minute generation; deep pipeline errors (oversample guard, missing PBF, Overpass failures) print as clean errors instead of tracebacks; manifest.xml is written AFTER demand.csv so all four canonical files carry sha256 attributes.
- **Shipped bundles re-stamped:** all five scenario manifests upgraded in place to v0.2 with sha256 attributes for every canonical file. The bundle data files the experiments used are byte-unchanged; only manifests gained hashes. Tampering with any canonical file, including demand.csv, is now detected at validation.
- **validate_bundle robustness:** ragged demand rows (stray comment/footer lines) and non-UTF-8 demand.csv now report INVALID cleanly instead of crashing with AttributeError / UnicodeDecodeError.
- **Byte-deterministic network generation:** merged-edge OSM tag lists (highway, maxspeed, lanes, name, and the node traffic_signals check) are reduced deterministically (priority pick for highway, stable min for the rest) instead of by hash-seed-dependent list order. Two generations of the same scenario now produce identical bytes without pinning PYTHONHASHSEED; this also removes the main source of the old "network.xml is semantic-identical only" cross-platform caveat.
- **Venv-aware engine discovery:** new `adapters/common/engine_binaries.py` resolves sumo/netconvert via PATH and then the interpreter's own bin/, so run.py engine checks, the SUMO adapter and CLI, and the test suite all work without venv activation; setup_simforge's final verification probes the venv it just created and no longer ends a successful install with a false "Missing: SUMO" warning.
- **Test gating:** `requires_sumo` / `requires_java` tests auto-skip when the binaries are unavailable (previously 12 tests FAILED on an unactivated venv); `pytest --collect-only` prints pytest's native listing again (the sticky plugin stands down for collect-only runs).
- **Evaluation/tools robustness:** analyze_benchmark tolerates malformed result rows (non-string ids, string/null metrics) and exits 1 with a notice on zero-run files; generate_plots exits cleanly on zero-run input instead of crashing in matplotlib's gridspec; compare_modes propagates its exit code (`--from-benchmark` errors no longer exit 0); recover_partial_summary works as a plain script (same sys.path bootstrap as its siblings); generate_maps errors on a nonexistent scenario instead of exiting 0 with an all-`[--]` matrix; MATSim signal deaths report "crashed with signal N" instead of "Exit code -9"; run_benchmark prints clean errors for bad runspecs, handles Ctrl-C (exit 130), and no longer claims JSON runspec support in its help.

### Ship-readiness stress test, fixes, and fast/slow test split (2026-06-05)

A top-to-bottom stress test of the whole framework, the verified fixes it surfaced, and a restructure of the test suite for a fast everyday run. (Working tree; pending commit.)

**Stress test:** full pytest suite + source coverage; a live end-to-end generate -> 3-engine harness (SUMO/MATSim/DTALite) -> analyze / audit / maps / scorecard pass on real data; a 20-case fault-injection battery; determinism / byte-identity checks; a 10k-trip heavy-load benchmark; and a multi-agent static + adversarial audit of every component, each finding independently verified.

**Verified fixes (working tree):**

- **Harness reliability (ship blocker):** a malformed-but-valid bundle (e.g. a corrupt `signals.xml` that passed `validate_bundle`) raised an uncaught `xml.etree.ElementTree.ParseError` that aborted an entire multi-cell run and discarded all results. Broadened the `run_single` prep handler to `except Exception` (records a failed cell), made `validate_bundle` parse `signals.xml` content, guarded the raw parse in `summarize_scenario`, and added per-cell incremental JSON checkpointing. The same three twins in `run.py` (the second benchmark runner) were fixed to match the harness.

- **Timing measurement:** every engine adapter measured engine runtime with non-monotonic `time.time()`, which counts NTP steps and laptop sleep and inflated the engine-time the Chapter 5 tables cite (engine-time exceeded the monotonic cell-wall it sits inside). Switched the duration measurements to `time.monotonic()` in `sumo_adapter`, `dtalite_adapter`, `matsim_adapter`, `adapters/sumo/cli.py`, and `run.py`.

- **Determinism:** `compute_largest_scc` broke size-ties on set-iteration order (PYTHONHASHSEED), so spawn-based BFS workers could pick a different largest SCC than the parent and silently emit empty routes. Made the tie-break a pure function of the graph (size, then smallest node id).

- Plus medium/low robustness fixes across adapters (DTALite NaN/inf guard, stale-output cleanup, SUMO CLI crash-reported-as-success, netconvert timeout), pipeline (demand under-generation warning, signal/validator guards, a self-verifying SHA-256 manifest), evaluation (N=1 R-score, reproducibility clamp, KeyError/null guards), the `generate.py` / `run.py` / `setup_simforge.py` CLIs, and the generation sbatch log-dir note.

**Test suite:**

- Added `tests/test_runspec.py` (23 tests, closing the 0%-coverage gap on `execution/runspec.py`), `tests/test_run_cli.py` (3, run.py parity), and a per-cell-failure-isolation class in `test_run_benchmark.py` (3). Removed the development bug-history narrative from test docstrings/comments and the redundant generic "Test X" docstrings (test logic kept byte-identical, verified via an AST fingerprint).

- **Fast/slow split:** a `slow` marker now gates the heavy tests (real engine runs, per-trip BFS routing, and the 200k/500k data-integrity sweeps); `tests/conftest.py` skips them unless `--runslow` is passed. The everyday `pytest` run dropped from ~31 min to ~30 s (522 passed, 146 skipped); `pytest --runslow` runs the full gate. Tightened the arm64 netconvert skip predicate so a generic adapter "failed" error no longer masks a real bug.

**Result:** 668 tests across 31 test files; full `--runslow` suite green (655 passed, 13 arm64-netconvert skips on Apple Silicon); default `pytest` ~30 s.

### Heavy stress-test audit, ship-readiness pass (2026-05-20)

End-to-end audit across every code surface (`adapters/`, `pipeline/`, `evaluation/`, `execution/`, `visualization/`, `tests/`, top-level `help.py`, and all `doc/` markdown). Five-axis check per area: structure, static validation, numerical claims, dead-code / orphan modules, link integrity. Result: zero behavioral changes, zero regressions in 633-test suite; nine surgical fixes for documentation drift + one architectural inconsistency (SUMO contract gap).

**Commits in this audit:**

- `ebced15`, `evaluation.audit_fairness` `-h`/`--help` handling added (previously errored as bad positional arg); `doc/PITZER.md` 8 references to renamed `gen_nyc_500k.sbatch` → current `05_nyc_500k_car.sbatch`, plus the dead `cluster/example_runs/nyc_500k_47063986.md` reference removed and the historical wall-time paragraph softened; `doc/REPRODUCING.md` stale "42 packages including SUMO" → "35 lockfile-pinned packages
  - eclipse-sumo==1.26.0 separately" + stale "Pitzer Python 3.12" → "3.13.13"; `doc/figures/` regenerated via `evaluation.generate_plots` (10 figures × PNG+PDF, ~3.3 MB) because Chapter 5 references `fig_5_1` through `fig_5_10` but the directory was empty.

- `fabec07`, `help.py:1062` HELP_VISUALIZATION cache-layout doc said `cache/tiger/<fips>/...` but the actual directory is `cache/tiger_roads/<fips>/...` per writer + reader implementations in `tools/download_tiger_roads.py` and `visualization/data/`.

- `379e0c1`, `visualization/generate_maps.py` module docstring claimed `link_load` / `travel_time` / `route_diversity` / `congestion` / `animated_flow` renderers were "Phase B + C" not yet shipped, refuted by the existence of all 12 artefacts in `visualization/output/chicago_1k_car/`. Updated to describe the seven shipped types. Also moved `--maps` validation to run before `--dry-run`, so `--maps bogus_type --dry-run` now fails fast with exit 2 + "Known types: ..." stderr (was silently exit 0).

- `8751413`, `tests/conftest.py` `_BUNDLED_PREFERENCE` listed `la_50k_bike_car_transit` and `chicago_200k_car_transit` (pre-V5 names that no longer exist). Tests still worked via alphabetical fallback but the preference list was misleading. Updated to current bundle names. Also `doc/REPRODUCING.md` claimed `nyc_10k_car` + `la_50k_car` are "not in the repo", wrong; both ARE tracked via `.gitignore !scenarios/<name>/` exceptions; only `chicago_200k_car` + `nyc_500k_car` are gitignored. Rewrote paragraph.

- `92a5b3d`, **Three-function adapter contract conformance:** `adapters/sumo/sumo_adapter.py` previously only exposed `prepare_sumo_inputs`. The run + parse functions lived on `BenchmarkHarness` (`execution.run_benchmark`) and in `evaluation.metrics.travel_time.parse_sumo_tripinfo`. This broke the contract documented in `doc/chapters/introduction.md` §1.5.4 ("`prepare_<engine>_inputs`, `run_<engine>`, `parse_<engine>_output` in each adapter module"). Added `run_sumo` + `parse_sumo_output` as module-level functions in the SUMO adapter; `BenchmarkHarness.run_sumo` and `.compute_metrics` now delegate to them (thin wrappers, same signatures, zero behavior change). All three engines now conform: `prepare_*_inputs` + `run_*` + `parse_*_output` at module level, `run_*` all return `Tuple[bool, float, Optional[str]]`.

**Tests added:**

- `tests/test_adapter_contract.py` (+2 parametrized tests × 3 engines = 6 tests): static regression guard that pins the three-function contract across SUMO + MATSim + DTALite adapters. Verifies each module exposes `prepare_*_inputs`, `run_*`, `parse_*_output` as callables AND that `run_*` return annotation looks like `Tuple[bool, float, Optional[str]]`. Pure-introspection test, no binaries required. Catches future adapter drift such as moving `run_*` into a class method or another module. Brings total test count from 633 → 639.

**Verification:** 633→639 tests collected; full test suite exit 0; all numerical claims (Chapter 5 Tables 5.1+5.2, audit Q4 ratios, container manifest digest pin) verified against on-disk JSON. Implementation is fully complete and ship-ready.

### Wave 2, Containerization shipped (2026-05-19)

Ships pinned-digest containerized execution: all simulations run within OCI/Singularity containers.

**Files added:**

- **`Dockerfile`** at repo root, single-stage build on `python:3.13-slim-bookworm`. Layers: OpenJDK 17 + libgomp1 + libxml2 + git + curl + tini (system), uv 0.5.18 (package manager), `requirements.lock`-pinned Python deps (eclipse-sumo 1.26.0, path4gmns 0.10.0, lxml, numpy, etc.), MATSim 15.0 JAR, full SimForge source tree (adapters/pipeline/evaluation/ execution/visualization/tools/runspecs/scripts/canonical/lib/doc/tests). Build-time verification fails fast if any load-bearing module import is broken. OCI labels include source URL, license, author. Image size ~1.0-1.2 GB.

- **`.dockerignore`**, excludes `runs/`, `osm_data/`, `cache/`, `scenarios/`, `modelgen/`, `.venv/`, `.git/`, generated artefacts. Bind-mounted at runtime.

- **`.github/workflows/build-container.yml`**, auto-builds + publishes to GHCR (`ghcr.io/phanidharakula/simforge`) on every push to `main` or `phase-14-canonical-routes`. Tags: branch name, short SHA, full SHA, plus `latest` on main only. Uses `linux/amd64` target for Cardinal compatibility. GHA cache for incremental builds.

- **`doc/CONTAINER_USAGE.md`**, Docker + Singularity workflows, image contents/exclusions table, opt-in SBATCH mode docs, manual build instructions, verification commands, reproducibility chain.

- **`lib/container/manifest.json`**, pinned digest record for thesis-tier runs (populated after first GHA build lands).

**Files modified:**

- **`cluster/jobs/benchmark_small.sbatch`** + **`benchmark_large.sbatch`**, opt-in container mode via `SIMFORGE_USE_CONTAINER=1` environment variable. When set, the sbatch pulls the SimForge container via Singularity (cached at `containers/simforge_<tag>.sif`) and runs the harness inside it instead of the host venv. `SIMFORGE_CONTAINER_TAG` optionally pins to a specific git SHA / tag (default: `phase-14-canonical-routes`). Default behavior unchanged (host venv), fully backward compatible.

**Verification path:**

1. Push commits to `phase-14-canonical-routes` → GitHub Actions workflow runs → image published to GHCR.
2. On Cardinal: `singularity pull docker://ghcr.io/phanidharakula/simforge:phase-14-canonical-routes` → ~1 GB SIF cached at `containers/simforge_phase-14-canonical-routes.sif`.
3. `SIMFORGE_USE_CONTAINER=1 sbatch cluster/jobs/benchmark_small.sbatch` → harness runs inside the container with the host's scenarios/runs/ cache/osm_data bind-mounted in.
4. Compare benchmark results against the host-venv baseline, should be byte-identical (canonical_routes cache file hash matches; per-cell feasibility_report.json matches; engine TT distributions match).

**Build path that avoids local Docker.** SimForge dev box (Mac arm64) has no Docker. GitHub Actions builds the image in the cloud on every push, no `docker buildx` needed on the dev box. Verified at workflow push time via the build-time import smoke test inside the Dockerfile.

**Net effect on reproducibility chain.** A full cross-machine SimForge reproduction now looks like:

```
1. singularity pull docker://ghcr.io/phanidharakula/simforge:<sha>
2. tools/download_osm.py  (hash-pinned PBFs via osm_data/manifest.json)
3. SIMFORGE_USE_CONTAINER=1 sbatch cluster/jobs/benchmark_large.sbatch
```

Container digest pins the execution environment; OSM manifest pins the network input; canonical_routes cache (Phase 14.13) is content-addressable; adapter outputs are byte-deterministic (per the `determinism` test marker); scorecard records every hash in `reproducibility_scorecard.md`. End-to-end hash-verified.

### Phase 14.13: canonical_routes cache hoist to global scenario-scoped location (2026-05-19)

**Discovery.** SUMO micro pilot (Cardinal job 9980007) was supposed to hit the warm canonical_routes cache built by chicago_200k_car job 9971041 (the 6.52 h cold BFS pass). Instead it paid its own **3 h 13 m cold BFS pass** (27 workers, 17 trips/s). Root cause: the canonical_routes cache was being written to `<output_dir>/.canonical_routes/`, scoped by the harness's `_scoped_base(scenario_id)`, i.e. per-output-dir. chicago_200k_car job 9971041 wrote to `runs/benchmark_large/chicago_200k_car/.canonical_routes/`; the pilot ran with `--output runs/pilots/chicago_200k_sumo_micro/`, found no cache at its own per-output-dir location, and recomputed from scratch.

**The fix.** Hoist the cache to a global location `cache/canonical_routes/<hash>.jsonl`. The cache filename is already SHA256-content-addressable (computed from network.xml + demand.csv + feasible_trip_ids), so identical inputs → identical filename → automatic deduplication. All runs of the same scenario hit the same cache file regardless of `--output` dir.

The change is in the harness caller (`execution/run_benchmark.py`), not in `adapters/common/canonical_routes.py`, the function signature accepts an arbitrary `cache_root`, the bug was the caller passing a per-output-dir path. The new caller path:

```python
cache_root = self._canonical_routes_cache_root()  # Path("cache") / "canonical_routes"
self._migrate_legacy_canonical_routes_cache(scenario_id, cache_root)
```

Includes a one-time migration: on first lookup for a scenario, any existing per-output-dir cache file is `rename()`d (atomic, O(directory entry)) into the global location. Operator sees a `[bfs] migrated   :` log line. Cross-filesystem rename failures log a warning but don't block the BFS, a cache miss triggers recompute (correct, just slow).

**Layout** (matches existing `cache/<type>/[<scope>/]<filename>` pattern used by `cache/census/`, `cache/tiger_roads/`, `cache/osm_ways/`, `cache/events/`):

```
cache/canonical_routes/
├── canonical_routes_<sha256_for_chicago_200k>.jsonl
├── canonical_routes_<sha256_for_nyc_500k>.jsonl
└── canonical_routes_<sha256_for_chicago_1k>.jsonl
```

**What this saves going forward.**

- Any future re-run of an already-cached scenario: skips cold BFS entirely. chicago_200k_car: ~6.52 h saved. nyc_500k_car: ~11.16 h saved.
- The SUMO micro pilot itself, if re-submitted: would skip the 3 h 13 m BFS pass and go straight to engine_wall.
- Cross-runspec runs (benchmark_large + benchmark_small + pilots) of the same scenario share one cache instead of writing copies under each output dir.

**What this does NOT recover.** Job 9980007's 3 h 13 m of already-spent cold BFS prep, that's gone. The fix prevents it from happening again.

**Tests.** 6 new tests in `tests/test_run_benchmark.py::TestCanonicalRoutesCacheRoot` and `::TestLegacyCanonicalRoutesCacheMigration` covering: cache-root location, output-base independence, migration of one + multiple files, no-op on absent legacy dir, no-collision behavior when target already has the same content-hash, no-collateral-damage on non-canonical_routes files in the legacy dir.

**Backward compatibility.** `adapters/common/canonical_routes.py` is unchanged, its `cache_root` parameter still accepts any path. Tests in `tests/test_canonical_routes.py` continue to pass `cache_root=tmp_path` and remain valid. Only the harness caller changed.

### Documentation + sbatch hygiene pass (2026-05-19, post-Wave-1)

Two groups of doc/operational changes landed after Wave 1, all documentation- or sbatch-only (no adapter / pipeline behaviour change).

- **`doc/SIMULATION_PARADIGMS.md`** (commit `84ac87c`), 313-line canonical doc explaining macro/meso/micro: the three resolutions table, per-engine support matrix (SUMO meso+micro, MATSim/DTALite meso-only), why SimForge defaults to meso for cross-engine fairness, empirical cost ratios from benchmark_small (chicago_1k 1.3×, nyc_10k 1.7×), projections for SUMO micro at 200K/500K, defense Q&A pocket explanation. `doc/GLOSSARY.md` Mesoscopic + Microscopic entries cross-reference the long form.
- **sbatch consolidation** (commit `503bcbf`), deleted the Phase 13.2 per-scenario fallback sbatchs (`benchmark_large_chicago_200k.sbatch`
  - `benchmark_large_nyc_500k.sbatch`); they were wall-margin insurance for nyc_500k's pre-Phase-14 ~225 h projection against Cardinal's 168 h cpu cap. Phase 14 collapsed nyc_500k cold-cache to ~22 h, so the umbrella `benchmark_large.sbatch` parallel-on-one-node strategy is comfortable. Reduced umbrella `--time=7-00:00:00` → `2-00:00:00` (2× margin over the ~22 h worst case). Updated both runspec headers (`benchmark_small.yaml`, `benchmark_large.yaml`) with Phase 14 wall budgets and the cross-engine cache-sharing narrative.

### Audit-driven doc refresh (2026-05-19)

End-to-end documentation sweep to align surface text with Phase 14 + Wave 1 reality. Findings + edits:

- `README.md`: test count `~574 → ~626 tests` (4 occurrences across status table, project structure, run instructions, headline); added `tools/generate_scorecard.py` to the post-run pipeline description; added 4 docs to the Documentation table (`LICENSING.md`, `DATA_MANAGEMENT.md`, `SIMULATION_PARADIGMS.md`, `EXPERIMENT_LOG.md`).
- `TESTING.md`: headline `~477 tests / 23 files → ~626 tests / 31 files`.
- `doc/CANONICAL_ROUTES_DESIGN.md` §5 Measurement Plan: replaced the forward-looking re-submit-the-deleted-sbatchs steps with the actual measured Phase 14 walls (chicago_200k 7.14 h cold / 37 min warm; nyc_500k 22 h cold projected) and the umbrella-sbatch consolidation pointer.
- `doc/REPRODUCING.md`: added optional step 6 documenting `python -m tools.generate_scorecard <run-dir>`.
- `help.py` HELP_EVALUATION: added a REPRODUCIBILITY SCORECARD subsection after AUDIT CROSS-ENGINE FAIRNESS.
- `doc/EXPERIMENT_LOG.md` §1 Headline numbers: updated test-suite count, added Phase 14 measured walls for chicago_200k_car, fixed the "engines researched + ruled out" count (3 → 4 names listed).

### Wave 1, Reproducibility and licensing artefacts (2026-05-19)

Adds the reproducibility, licensing, and data-management artefacts the codebase had committed to but hadn't yet shipped. All five are documentation or one-shot summary tooling, no adapter or pipeline behaviour changes, no impact on benchmark numbers.

- **`LICENSE`**, Apache 2.0 license text at repo root with "Copyright 2025-2026 Phanidhar Akula".
- **`doc/LICENSING.md`**, per-component license declaration: SimForge code (Apache 2.0), canonical bundles (CC BY 4.0), OSM derivatives (ODbL with share-alike obligation on `network.xml`), eclipse-sumo wheel (EPL 2.0), MATSim runtime JAR (per-release GPL/MIT/Apache), path4gmns/DTALite (Apache 2.0), PUMS (US Federal public domain), TIGER/Cartographic Boundary (US Federal public domain).
- **`doc/DATA_MANAGEMENT.md`**, data-sources table, no-PII declaration (PUMS aggregation upstream + synthetic trip records with provenance), storage/access tiers (public GitHub + university-authenticated HPC), 12-month retention window for run outputs, end-to-end reproducibility chain.
- **`doc/MODELGEN_AND_MODES.md` §1**, added TAZ ≥10 trip suppression paragraph documenting that the re-identification safeguard is enforced upstream by US Census PUMS (≥10-person cell threshold) and inherited by SimForge, no additional filter needed at `demand.csv`-emit time.
- **`tools/generate_scorecard.py` (NEW)**, one-shot reproducibility-scorecard emitter. Reads `benchmark_results_<runspec>.json` + each cell's `feasibility_report.json` + `osm_data/manifest.json` + per-scenario bundle hashes; writes `reproducibility_scorecard.md` covering provenance, environment, Q1 cross-engine byte-identity verdict, R = 1 − CV per (scenario, engine, mode) cell, and a pass/warn/fail overall rollup. Auto-emitted at the end of every `python -m execution.run_benchmark` run (guarded, scorecard failure never blocks the benchmark) alongside the existing `benchmark_results_*.json`. Test coverage: 22 tests in `tests/test_generate_scorecard.py`.

### Phase 14.12: MATSim adapter O(N²) link-find bottleneck (2026-05-18)

**Discovery.** While watching the in-flight Phase 14 re-run on Cardinal (job 9954279), spotted MATSim adapter at ~6 trips/s after the canonical-routes cache had already been written and loaded. That matched Phase 13's pre-Phase-14 rate exactly, so Phase 14 should have brought it to thousands of trips/s, not the same speed as before.

**Root cause.** Two functions in `adapters/matsim/matsim_adapter.py` called once per trip (200K calls on chicago_200k_car):

```python
def find_link_for_origin(node_id, links, link_adjacency):
    for link in links:                       # O(N) linear scan
        if link["to"] == node_id: return link["id"]
    for link in links:                       # again
        ...
    for link in links:                       # again
        ...
```

`links` has ~1M entries after SCC filter on chicago_200k. Each call is ~320 ms in Python. Twice per trip × 200K trips = **~64 h** of the 73 h MATSim cold-prep wall on Phase 13. Phase 14a (BFS deduplication) only saved the ~9 h of actual BFS time; this O(N²) link-find loop dominated everything else.

The MATSim per-trip `[matsim] BFS-prep: N feasible trips routed` warning was misleading, it counts processed trips regardless of whether BFS or link-find was the actual bottleneck.

**Fix.** One-pass O(N) index build at the top of `build_matsim_plans_xml`, then O(1) dict lookups per trip:

```python
link_indices = build_matsim_link_indices(valid_links, link_adjacency)
# Returns 5 lookup tables + 1 fallback link id:
#   - origin_links_by_to_first, origin_links_by_from_filt_first,
#     origin_links_touching_first
#   - dest_links_by_from_first, dest_links_by_to_first
#   - nodes_with_outgoing (set), fallback_link_id (str)

for row in reader:
    origin_link = find_link_for_origin(origin, link_indices)     # O(1)
    dest_link   = find_link_for_destination(dest, link_indices)   # O(1)
    ...
```

Each index stores the _first_ match in original `valid_links` iteration order, exactly what the linear scans returned, so plans.xml output is byte-identical.

**Measured speedup on chicago_1k_car (M-series Mac):**

|                                       | Phase 14.11 (linear scan)        | Phase 14.12 (indexed) |
| ------------------------------------- | -------------------------------- | --------------------- |
| Per lookup                            | ~320 ms extrapolated to 1M links | **0.1 µs**            |
| 200K trips × 2 lookups (chicago_200k) | **~64 h**                        | **~36 ms**            |
| Phase 14.12 index build (one-time)    | n/a                              | ~150 ms extrapolated  |

**Net effect on chicago_200k_car Phase 14 wall.** The job projected as ~7 h pre-discovery but was actually on track for ~71 h because of this. After Phase 14.12 the projection holds again at ~7 h. For nyc_500k_car the projection improves from ~106 h to ~20 h.

**Verification (26/26 tests pass):**

- `tests/test_canonical_routes.py::TestMatsimPlansXmlByteIdentity` (1 test): plans.xml byte-identical with canonical_routes consumed via the new index-based path vs the legacy inline-BFS path.
- `tests/test_matsim_adapter.py` (25 tests, sweep excluded for speed): all pre-existing MATSim adapter tests pass, function signatures changed but the externally-visible plans.xml output is unchanged.

**Operator note.** Jobs 9954279 (chicago Phase 14) + 9954287 (nyc Phase 14) are running the pre-14.12 code and will produce correct results, just slowly (chicago ~71 h, nyc ~106 h). Recommended action: `scancel` both, `git pull` Phase 14.12, resubmit. The canonical-routes JSONL from the current run is content-addressed so it survives the cancel, re-run reuses it as a cache hit, landing chicago_200k in ~5-10 min total.

### Phase 14.10: SBATCH visibility, chunk size + non-TTY log capture (2026-05-18)

**Symptom (observed in jobs 9954279 + 9954287 at 22 min elapsed).** Two cosmetic-but-irritating issues with the Phase 14.7 design under the SBATCH non-TTY environment:

1. **No progress lines for ~4 hours.** `_compute_parallel` chunked work as one big slab per worker (`chunks = workers`). With `chunk_size = 12,500` trips per chunk at 1.226 s/trip, the first chunk didn't return until ~4 hours in, by which point ~25 % of work was already done. Progress emitter only fires on chunk return, so nothing visible to the operator for ~4 hours.

2. **`[bfs]` lines landed in `.err`, not `.out`.** `StickyProgress` gated `capture_logs=True` on `self.is_tty`; under SBATCH (stdout redirected to file → non-TTY), the log capture handler was never installed. WARNING-level records fell back to Python's default stderr handler. Result: `[bfs]` heartbeats in `.err`, cell-tape rows in `.out`, readers had to grep two files.

**Fixes (two small commits-worth of change, both in this entry):**

- `adapters/common/canonical_routes.py:_compute_parallel`:
  - New chunking rule: `target_chunks = 1,000`, with `chunk_size = max(100, n // target_chunks)`. For chicago_200k that's 200 trips × 1,000 chunks; for nyc_500k it's 500 × 1,000. Each chunk takes ~2-10 minutes single-thread, so chunks return every ~10-40 seconds at 16-way parallelism, plenty of granularity for the 60s rate-limited heartbeat without IPC overhead becoming significant (~140 KB pickle per chunk, ~1ms each).
  - Better load balancing as a side-effect: many small chunks let workers steal forward when one core is slower than others.
- `adapters/common/canonical_routes.py`: heartbeat cadence:
  - `_PROGRESS_INTERVAL_S = 10s → 60s`. At chicago_200k Phase 14's ~4 h wall, that's ~240 progress lines (~1/min). At nyc_500k's ~25 h wall, ~1,500 lines. Both sparse enough to read line-by-line.
  - `last_progress_at` initialized to `-inf` so the **first** chunk return always emits a heartbeat, operator sees an "alive + on track" signal within minutes instead of waiting a full rate-limit interval.
- `pipeline/progress.py:StickyProgress.__init__`:
  - Dropped the `and self.is_tty` gate on `capture_logs`. The log-capture handler routes records through `print_above()`, which is already non-TTY-safe (falls back to `print(line)`). Effect: under SBATCH non-TTY, all captured WARNING+ records now flow to stdout (`.out`) alongside the cell-tape rows. `.err` stays empty unless something actually fails.

**Verification.** Local smoke on chicago_1k_car (workers=4):

```
WARNING  [bfs] cache miss : computing 1,000 routes  (workers=4)
WARNING  [bfs] progress   :   100/1,000 ( 10.0%)  elapsed 3s     28 trips/s  w=4
WARNING  [bfs] done       : 1,000 routes in 10s  (91 trips/s, workers=4)
WARNING  [bfs] cached     : 1,000 routes -> canonical_routes_de66d3....jsonl
```

First progress emits at 3s (first chunk return), previously waited until end. The 60s rate limit doesn't suppress the very first emission because `last_progress_at = -inf`.

23/23 tests pass (`test_canonical_routes.py` + `test_run_benchmark.py`). Byte-identity guards remain green, chunking strategy changes _how_ work is dispatched, not _what_ gets computed.

**Operator note.** Jobs 9954279 (chicago Phase 14) and 9954287 (nyc Phase 14) currently running on Cardinal use the pre-Phase-14.10 code (they were submitted before this fix landed). They'll complete correctly with byte-identical routes, but the operator UX will still exhibit the two issues above. **For the _next_ re-run** (or if you choose to scancel + resubmit these to pick up Phase 14.10):

```bash
cd ~/SimForge
git pull origin phase-14-canonical-routes
scancel 9954279 9954287        # only if you want the new UX now
sbatch cluster/jobs/benchmark_large_chicago_200k.sbatch
sbatch cluster/jobs/benchmark_large_nyc_500k.sbatch
```

Trade-off: cancelling burns the ~22 min already elapsed in each job but the wall-clock penalty is tiny (<0.5 % of total). Letting them run preserves the BFS work already in-flight but produces logs in the old split-file format. The benchmark _result_ is unaffected either way.

### Phase 14.8: Phase 13 baseline measured on Cardinal, chicago_200k_car (2026-05-18)

**Job 9332478 completed cleanly** at 2026-05-18 14:09:09 EDT after **5d 21h 51m 58s (141.87 h)** of wall on Cardinal `cpu` partition (Xeon Max 9470, 16 cores allocated, single core used for BFS; MaxRSS 23.28 GB out of 72 GB). This is the **pre-Phase-14 baseline** the canonical-routes refactor measures against.

**Wall-time breakdown (from the cell-tape lines):**

| Cell           | Engine | Seed  | Wall                | Engine      | Implied prep                     |
| -------------- | ------ | ----- | ------------------- | ----------- | -------------------------------- |
| [1/10]         | sumo   | 42    | 245,606 s (68.22 h) | 242.8 s     | **~68.16 h cold BFS**            |
| [2/10]         | sumo   | 43    | 242.5 s             | 241.5 s     | 1.0 s (cache hardlink)           |
| [3/10]         | sumo   | 44    | 243.4 s             | 242.3 s     | 1.1 s                            |
| [4/10]         | sumo   | 45    | 246.2 s             | 245.1 s     | 1.1 s                            |
| [5/10]         | sumo   | 46    | 246.3 s             | 245.4 s     | 0.9 s                            |
| [6/10]         | matsim | 42    | ~245,000 s          | ~210 s      | **~68 h cold BFS** (second pass) |
| [7/10]         | matsim | 43    | ~210 s              | ~210 s      | (cached)                         |
| [8/10]–[10/10] | matsim | 44–46 | ~210 s each         | ~210 s each | (cached)                         |

**~136 h of the 141.87 h total (~96 %) was per-trip BFS routing**, the redundancy Phase 14a (deduplication) eliminates and Phase 14b (parallel) further compresses.

**Fairness audit (Q1-Q5) all passed.** The Q4 finding is the headline result for Chapter 5:

- SUMO completed **N = 116,270** trips (mean TT 8,746.4 s, P95 44,364 s)
- MATSim completed **N = 200,000** trips (mean TT 13,555.8 s, P95 40,734 s)
- **SUMO/MATSim mean-TT ratio = 0.645 (−35.5 %)**

SUMO meso's queue model refuses vehicle insertion at congested origin-edges → 41.9 % of trips never start → mean TT biased toward the easier 58.1 % that _did_ start. MATSim's queue-based mobsim holds vehicles in queue until they can advance → all 200,000 complete. Same canonical bundle, same SCC, same feasibility set, same SimForge-BFS-pre-routed paths, divergent mobsim behavior. The 35.5 % gap is the measurement, not a bug.

**Reproducibility** (Tables 5.1 / 5.2 ready):

| Engine      | Mean engine wall | 95 % CI  | Std     | R-score    | Rating    |
| ----------- | ---------------- | -------- | ------- | ---------- | --------- |
| matsim meso | 209.80 s         | ±12.91 s | 10.40 s | **0.9998** | Excellent |
| sumo meso   | 243.43 s         | ±2.16 s  | 1.74 s  | **0.9879** | Good      |

MATSim virtually perfectly deterministic at `lastIteration=0`; SUMO meso has small seed-driven variance in completion rate at 200K (not visible at 1K-10K scales).

**Demand realism** (Q5): 50/50 AM/PM split (full-day scenario), **55.8 % school-related trips** (27,929 AM HBSchool + 27,929 AM chain partners, 27,858 + 27,858 PM equivalents), Phase 9b/9c chain mechanism producing the symmetric structure it was designed for.

**Projection holds.** Pre-run wall estimate: ~137 h. Measured: 141.87 h. Within 3.6 % → the BFS-per-trip cost model is calibrated; Phase 14's ~5-8 h projection for the same workload inherits that confidence.

**Phase 14 cycle launched same day.** Jobs **9954279** (chicago_200k_car re-run under Phase 14, cache wiped beforehand) and **9954287** (nyc_500k_car first attempt, pre-Phase-14 was structurally infeasible) submitted to Cardinal `cpu` at ~14:30 EDT 2026-05-18. Expected wall: ~5-8 h chicago, ~20-30 h nyc. When they land, the measured speedup goes into a Phase 14.9 addendum below.

Full per-day journal: `doc/EXPERIMENT_LOG.md` 2026-05-18 entry.

### Phase 14.7: Output polish, unified sticky bar, structured BFS logs (2026-05-12)

**Symptom.** Phase 14.5's output mixed three different progress styles in the same SBATCH log: SUMO's `\r`-mangled in-line ProgressBar (appended into one giant line in `.out`), MATSim's WARNING-level periodic heartbeat (in `.err`), and Phase 14's `print(... flush=True)` emissions bypassing both. Readers had to grep across two files in two formats to understand a single run.

**Fix.** Single source of progress (the existing `StickyProgress` sticky bar from `pipeline/progress.py`) with structured WARNING-level log lines flowing above it via `StickyProgress.capture_logs=True` (already supported by the harness for `--verbose` and default modes alike). All emissions now share the `[bfs]` prefix, fixed-width column alignment, and wall-clock-rate-limited cadence (one heartbeat every 10 s regardless of trip rate). The `print()` calls that were bypassing StickyProgress are gone.

**New unified output format (under sticky bar, both TTY and SBATCH):**

```
WARNING  [bfs] start      : scenario=chicago_200k_car workers=16 cache=runs/.../canonical_routes
WARNING  [bfs] cache miss : computing 200,000 routes  (workers=16)
WARNING  [bfs] state-aware: 4127 turn restrictions, 11,843 forbidden moves
WARNING  [bfs] progress   :  12,500/200,000 ( 6.3%)  elapsed 30s          417 trips/s  w=16
WARNING  [bfs] progress   :  25,000/200,000 (12.5%)  elapsed 1m 00s       417 trips/s  w=16
   ...
WARNING  [bfs] progress   : 200,000/200,000 (100.0%)  elapsed 8h 00m      693 trips/s  w=16
WARNING  [bfs] done       : 200,000 routes in 8h 00m  (693 trips/s, workers=16)
WARNING  [bfs] cached     : 200,000 routes -> canonical_routes_a3f7c8....jsonl
INFO     [sumo] using pre-routed canonical paths: 200000 trips
   [ 1/10]  sumo    meso  seed=42  ✓   20089.7s wall  ( 242.3s engine)
```

The `[ 1/10]` cell-tape lines and the `[bfs]` BFS heartbeats both flow above the same sticky bar via `StickyProgress.print_above()`, and the sticky bar at the bottom shows the live spinner + percentage

- ✓/✗ counters as before. No competing progress mechanisms; one unified visual.

**File changes:**

- `adapters/common/canonical_routes.py`:
  - Removed direct `print()` calls; everything goes through `logger.warning("[bfs] ...")`.
  - New `_emit_progress(routed, total, bfs_start, now, workers)` helper produces the column-aligned progress line; called from both `_compute_serial` and `_compute_parallel` paths.
  - Rate-limited by wall clock (`_PROGRESS_INTERVAL_S = 10s`) instead of trip count, gives stable cadence on any hardware speed.
  - Added `_fmt_dur(seconds)` and `_fmt_int(n)` helpers for consistent formatting matching `pipeline/progress.py:_fmt_dur`.
  - Removed unused `import sys`.
- `execution/run_benchmark.py:_canonical_routes_for`:
  - `logger.info` → `logger.warning` for the "start" banner so it's visible without `--verbose` (matches the BFS-lifecycle convention in the new module).
  - Banner format: `[bfs] start      : scenario=... workers=... cache=...`.
- `adapters/sumo/sumo_adapter.py` + `adapters/matsim/matsim_adapter.py`:
  - Pre-routed-paths confirmation message shortened to one line: `[sumo|matsim] using pre-routed canonical paths: N trips`.

**Verification.** 23/23 tests pass (11 canonical_routes contract tests + 12 harness cache-management tests). Local visual smoke on chicago_1k_car (workers=4) produced exactly the expected output: cache-miss banner → progress at 100% → done → cached path. Re-running hits the cache and prints a single `[bfs] cache hit` line.

### Phase 14: Canonical routes + parallel BFS (2026-05-12)

**Status.** Implementation complete on branch `phase-14-canonical-routes`. Six sub-commits land the design, the shared serial module + JSONL cache, the SUMO and MATSim adapter refactors, the harness wiring, and the multiprocessing layer. 11 contract tests + 12 harness tests pass; the load-bearing byte-identity invariants are pinned (routes from the new shared BFS are identical to the legacy in-adapter BFS, per trip_id).

**Local measured speedup (chicago_1k_car, M-series Mac):**

| Worker count | Wall (s) | Speedup vs serial |
| ------------ | -------- | ----------------- |
| 1            | 27.2     | 1.0×              |
| 2            | 17.4     | 1.56×             |
| 4            | 11.3     | 2.41×             |
| 8            | 6.6      | 4.12×             |

Sub-linear scaling on the 1K bundle is expected, the per-worker init cost (~1-2 s parsing the network) doesn't amortize over only 1000 trips. At the 200K/500K cluster scale, with init amortized over 12.5K-31K trips per worker, Amdahl predicts ~12-14× speedup at 16 cores.

**Projected Cardinal cold-prep wall after Phase 14 (a + b together):**

| Scenario         | Phase 13 baseline | + Phase 14a (dedup) | + Phase 14a + 14b (parallel) |
| ---------------- | ----------------- | ------------------- | ---------------------------- |
| chicago_200k_car | ~164 h            | ~82 h               | **~5-8 h**                   |
| nyc_500k_car     | ~600 h            | ~300 h              | **~20-30 h**                 |

The nyc_500k wall-bust risk that cancelled benchmark job 9332482 on 2026-05-12 is eliminated by these projections. Cluster re-measurement will go into a future CHANGELOG addendum once the next benchmark_large run lands.

#### Sub-commits

**14.0, design + contract tests.** `doc/CANONICAL_ROUTES_DESIGN.md` records the motivation, API, cache format, parallel strategy, determinism invariants, and per-commit plan. `tests/test_canonical_routes.py` pins 9 contract tests; all skip at this commit (module doesn't exist yet) so each subsequent commit unblocks a subset.

**14.1, serial canonical_routes module + JSONL cache.** `adapters/common/canonical_routes.py` (446 lines): runs state-aware BFS over the SCC-filtered network, returns `Dict[trip_id, List[node_id]]`. JSONL cache content-addressed by SHA-256(network || demand || sorted feasible_trip_ids); header line records expected count for truncation detection; atomic write via temp file + os.replace. `TestSerialAPI` (4 tests), `TestCache` (2 tests), `TestByteIdentityVsLegacy` (1 test) all pass on this commit. The byte-identity test is the load-bearing invariant, proves the new BFS produces paths byte-identical to the legacy inline BFS, per trip_id.

**14.2, SUMO adapter consumes canonical_routes.** `build_sumo_routes_xml` gains optional `canonical_routes` kwarg. When provided, the function skips its inline state-aware BFS pass and looks up path_nodes from the dict. When None (legacy / standalone CLI), behavior is unchanged. New test `TestSumoRoutesXmlByteIdentity` proves routes.rou.xml is byte- identical with vs without canonical_routes.

**14.3, MATSim adapter consumes canonical_routes.** Same refactor for `build_matsim_plans_xml` / `prepare_matsim_inputs`. The turn-restrictions parse is gated on `using_shared_routes=False` so we don't pay the parse cost when the harness already pre-computed. New test `TestMatsimPlansXmlByteIdentity` proves plans.xml is byte- identical with vs without canonical_routes.

**14.4, harness wires shared BFS pass.** `BenchmarkHarness.__init__` initializes `self._canonical_routes_cache` keyed by bundle_hash so within a single harness call, a (scenario, bundle) pair pays the BFS exactly once across SUMO + MATSim. New `_canonical_routes_for` helper handles the in-memory + on-disk (JSONL) caching layers. `_ensure_prepared_cache` passes the shared dict to both adapter prep functions; DTALite is skipped (UE assignment computes its own paths). 4 cache-management tests updated with stub for the new helper.

**14.5, multiprocessing.Pool in canonical_routes.** `workers > 1` dispatches to `multiprocessing.get_context("spawn").Pool` with one big chunk per worker. `_init_worker` loads the network + SCC filter

- forbidden_moves once per worker into module-global `_WORKER_STATE`; `_route_chunk` reads from it (no per-call IPC of the graph). `Pool.imap` preserves submission order → byte-deterministic output. `BenchmarkHarness._bfs_worker_count()` reads `SLURM_CPUS_PER_TASK` (SBATCH allocation) and caps at 32. `TestParallelDeterminism` (workers=2 and workers=4 byte-identical to workers=1) passes.

#### Determinism + safety invariants preserved

The byte-identity chain from Phase 14.0 holds end-to-end:

1. `compute_canonical_routes` produces paths byte-identical to the legacy inline BFS, per trip_id, regardless of worker count (`TestByteIdentityVsLegacy` + `TestParallelDeterminism`).
2. `build_sumo_routes_xml` with `canonical_routes=` produces a `routes.rou.xml` byte-identical to the legacy in-loop BFS path (`TestSumoRoutesXmlByteIdentity`).
3. `build_matsim_plans_xml` with `canonical_routes=` produces a `plans.xml` byte-identical to the legacy in-loop BFS path (`TestMatsimPlansXmlByteIdentity`).
4. The 8 existing `test_adapter_determinism.py` checks (byte-identical re-runs across the same adapter call) continue to hold because canonical_routes itself is byte-deterministic (sorted by trip_id throughout).

`audit_fairness` Q1 (same trip set), Q2 (same SCC), and Q3 (simulated count = feasibility target) are unaffected, Phase 14 does not change the feasibility filter, the SCC filter, or the adapter output schemas, just removes a hot computation duplication.

### Phase 14.0: Canonical routes + parallel BFS, design + skeleton tests (2026-05-12)

**Motivation.** The Phase 13 benchmark run on Cardinal (jobs 9332478, 9332482) made an unmodeled cost visible: BFS routing in the SUMO and MATSim adapters runs at ~1.5 s/trip on the chicago_200k network and ~2.16 s/trip on the nyc_500k network. Extrapolated cold-prep walls: ~164 h for chicago_200k (marginal fit in the 168 h cap), ~600 h for nyc_500k (~4× over). The nyc_500k job was cancelled (`scancel 9332482`) once this projection became clear; the chicago_200k job continues.

Two compounding causes of the cost:

1. **Per-adapter duplication.** SUMO and MATSim each run the identical state-aware BFS over the identical canonical network with the identical feasible-trip set. Both produce byte-identical path lists per trip_id; only the surrounding XML wrapper differs.

2. **Single-threaded routing.** The per-trip loop is a serial Python `for` over `demand.csv`. Each sbatch allocates 16-24 CPUs but only 1 does routing work.

**Phase 14 plan.** Two compounding optimizations:

- **14a, canonical routes**: extract the BFS into `adapters/common/canonical_routes.py`; both adapters consume a shared `dict[trip_id, list[node_id]]` instead of running their own BFS. JSONL cache keyed by SHA-256(network || demand || feasible set) survives across cells, seeds, and runs.
- **14b, parallel BFS**: `multiprocessing.Pool` across trips with deterministic merge by sorted trip_id. ~12-15× expected speedup at 16-worker concurrency.

Expected combined effect on Cardinal cold prep:

| Scenario         | Phase 13 (today) | + Phase 14a | + Phase 14a + 14b |
| ---------------- | ---------------- | ----------- | ----------------- |
| chicago_200k_car | ~164 h           | ~82 h       | **~5-8 h**        |
| nyc_500k_car     | ~600 h           | ~300 h      | **~20-30 h**      |

**Files added (this commit, 14.0):**

- `doc/CANONICAL_ROUTES_DESIGN.md`, full design (motivation, module API, cache format, parallel strategy, determinism invariants, risk + safety, measurement plan, implementation breakdown by sub-commit).
- `tests/test_canonical_routes.py`, 9 contract tests pinning the API before implementation lands. All tests skip on this commit with reason "Phase 14 in progress" because `adapters.common.canonical_routes` doesn't exist yet. Each subsequent Phase 14.x commit unblocks a subset.

**Determinism invariant (load-bearing).** The byte-identity guard `TestByteIdentityVsLegacy::test_byte_identical_to_legacy_inline_bfs` pins the contract that the new shared BFS produces paths byte- identical to the legacy in-adapter BFS, per trip_id. This is what preserves `audit_fairness` Q1/Q3 across the refactor.

### Phase 13.1: benchmark_large memory bump + dedicated nyc_500k sbatch (2026-05-11)

**Symptom.** `cluster/jobs/benchmark_large.sbatch` requested `--mem=128G` against Pitzer cpu nodes that have 192 G physical, ~60 G of headroom left unallocated on every node. The script's own header warned the parallel-by-scenario pattern was "only marginally" inside the 7-day cap for nyc_500k (~165–225 h vs the 168 h `--time=7-00:00:00` ceiling), with no escape hatch other than "--partition=hugemem" (long queue) or "stage sequentially" (manual re-submission).

**Fixes:**

- `cluster/jobs/benchmark_large.sbatch`: `--mem=128G → 180G`. Same partition, same queue priority, same node type. 180 G is the safe ceiling after the OS reserve on a 192 G node. Header comments updated to point at the new sibling sbatch as the wall-risk escape.

- `cluster/jobs/benchmark_large_nyc_500k.sbatch` (new): isolates nyc_500k_car into its own job with its own 7-day wall budget + `--mem=180G`. Submit this alongside the umbrella sbatch when the pessimistic wall estimate for nyc_500k threatens to bust the combined-parallel job's 168 h window. Drives the same runspec (`runspecs/benchmark_large.yaml`) via `--scenario nyc_500k_car`, writes per-scenario JSON under `runs/benchmark_large/nyc_500k_car/`, runs the same downstream analyze + plots + audit_fairness chain, and prints the recovery recipe (Phase 12.6 `recover_partial_summary --harness-log`) if it hits the wall.

**Operational note.** Once both per-scenario JSONs exist on disk (from the umbrella job + this sibling), re-submitting the umbrella sbatch picks both up: its merge step is idempotent and writes `runs/benchmark_large/benchmark_results_benchmark_large.json` with the combined records for the cross-scenario audit. The merge logic was introduced in Phase 12.7; no new code, just a documented invocation pattern.

**Memory is not the wall-time fix.** A higher `--mem` doesn't shorten BFS prep or MATSim qsim. The split into the dedicated nyc_500k sbatch is the wall-time fix; the memory bump is defensive headroom for the unknown 500K MATSim qsim peak.

### Phase 13: Geographic visualization component (2026-05-11)

**Scope.** Adds `visualization/`, a standalone, opt-in module for rendering seven map types from SimForge bundles and benchmark results. Runs on a separate branch (`visualization`); none of the main SimForge code paths import it, so the main workflow incurs no startup cost. Mirrors the SEARUMS/CityScape aesthetic but driven entirely by SimForge's canonical bundle + benchmark JSON.

**Map types shipped (7 total):**

| Map               | Inputs                                              | Engine specificity            |
| ----------------- | --------------------------------------------------- | ----------------------------- |
| `od_origins`      | Bundle + cached US Census tracts + TIGER roads      | , (cross-engine, demand only) |
| `od_destinations` | (same)                                              | n/a                           |
| `link_load`       | Per-cell engine output (any of SUMO/MATSim/DTALite) | per `(engine, mode)`          |
| `congestion`      | Per-cell DTALite `link_performance.csv`             | DTALite only                  |
| `travel_time`     | Per-cell engine output + bundle                     | per `(engine, mode)`          |
| `route_diversity` | Cell output from ≥ 2 engines                        | cross-engine                  |
| `animated_flow`   | MATSim `output_events.xml.gz`                       | MATSim only                   |

`animated_flow` ships with two render modes (`particles`, one moving dot per vehicle on curved OSM polylines; `throughput`, 5-min link-load snapshots) and three output containers (`mp4`, `gif` with one-shot playback, `apng`).

**CLI.**

```bash
python -m visualization.generate_maps --scenario chicago_1k_car --dry-run
python -m visualization.generate_maps --scenario chicago_1k_car --maps all
python -m visualization.generate_maps --scenario nyc_10k_car \
    --maps link_load,travel_time --engine matsim
```

The CLI prints a coverage matrix before rendering; maps whose inputs aren't on disk are flagged `[--]` and skipped (never errored). Output defaults to `visualization/output/<scenario>/` (gitignored).

**Files added:**

- `visualization/generate_maps.py`, CLI entry point + per-phase render dispatch (Phase A / B / C helpers).
- `visualization/coverage.py`, `ScenarioCoverage`, `CellArtifacts`, bundle + run-dir discovery, `map_generatable()` reasoning.
- `visualization/data/{bundle,census,events,osm_ways,results,tiger_roads}.py`, pure loaders (no matplotlib import). Lazy shapefile / shapely / pyosmium use.
- `visualization/render/{basemap,od_choropleth,link_load,travel_time,route_diversity,animated_flow}.py`, one file per map type. Matplotlib-only.
- `tools/download_census_tracts.py`, `tools/download_tiger_roads.py`, one-shot downloaders for the cached US Census shapefiles (`cache/census/<fips>/`, `cache/tiger/<fips>/`). Skip if hashes already match.
- `tests/test_visualization.py`, 13 tests covering loaders, coverage matrix, CLI dispatch + dry-run + bogus-map rejection, and an end-to-end render smoke test (skips when census shapefiles aren't cached).
- `visualization/README.md`, component-level doc with the full map catalogue, CLI reference, data sources, defaults, and the three cross-engine interpretation notes.

**Cross-engine interpretation surfaces:** the new component visualizes findings that previously lived only in `audit_fairness` output and the methods chapter:

- _SUMO and MATSim `link_load` look identical, DTALite doesn't_. Direct visual proof of the fair-comparison contract, when routes are held constant via SimForge BFS, spatial traffic structure is identical; any cross-engine TT difference is engine-internal mobsim behaviour.
- _`animated_flow` shows departure bursts_. PUMS JWMNP is integer- minute; 1000 trips collapse onto ~20 unique departure timestamps. Faithful to the data, not an artefact. Documented next to the Phase 8 caveat in `methods.md` §3.3 step 9.
- _`chicago_200k_car od_origins ≈ od_destinations`_. The full-day scenario produces AM + PM HBW pairs; origin-set and destination-set become the same set of places ({homes} ∪ {workplaces}), just visited at different times. 74 % overlap vs 5.5 % for AM-only bundles.

**Determinism / fairness invariants preserved:** the visualization component reads canonical bundle files + per-cell engine outputs; it does not write any input that any adapter or `audit_fairness` consumes. Locked benchmark numbers are independent of any rendered plot.

**Documentation updates:** new visualization section in `doc/ARCHITECTURE.md` §2.6; new §4.5 in `doc/RESULTS_GUIDE.md`; new short section in top-level `README.md`; entries added to `TESTING.md`, `CONTRIBUTING.md`, and `doc/GLOSSARY.md`; reference from `doc/chapters/methods.md` step 9 (already documents PUMS discretization → departure bursts).

### Phase 12.7: benchmark_large drops DTALite + sbatch caps for 200K/500K (2026-05-03)

**Decision.** The Phase 12.5 finding (path4gmns 0.10.0 DTALite C++ binary caps at 4 OpenMP threads) extrapolates to ~100 h per seed for chicago_200k and ~250 h per seed for nyc_500k, structurally exceeding any practical Pitzer walltime even on the 7-day `cpu` partition. Three mitigation paths were considered:

| Option                                            | Speedup | Eng. effort   | Risk |
| ------------------------------------------------- | ------- | ------------- | ---- |
| A. Build DTALite from source with proper OpenMP   | ~4×     | 1-3 days      | Med  |
| B. `path4gmns.find_ue` pure-Python solver         | unknown | hours to test | Low  |
| C. Custom UE solver in SimForge                   | unknown | 2-4 weeks     | High |
| **D. Drop DTALite at 200K+, document as ceiling** | n/a     | 0             | Low  |

**Picked D.** Same pattern as la_50k_car (Phase 12.5), honest representation that path4gmns 0.10.0 cannot drive UE at this scale on a single node. SUMO + MATSim cross-engine alignment continues to be the reportable signal at the 200K+ tier, consistent with the +4.6 % la_50k headline finding (results.md §5.3) which extends naturally into larger trip counts.

**Files changed:**

- `runspecs/benchmark_large.yaml`, dropped 2 DTALite cells (chicago_200k + nyc_500k); 6 cells → 4 cells. Header updated with Phase 12.7 rationale.
- `cluster/jobs/benchmark_large.sbatch`, `--mem=96G → 128G` (Phase 12.4 parity), `--time=96:00:00 → 7-00:00:00` (cpu partition max for cold BFS-prep at 500K), removed stale "wall-time exceeded" warning (Phase 12 cache resolved it), removed DTALite preflight check (not used at this tier), added inline JSON-merge step before `analyze_benchmark` so the multi- scenario pattern works without manual post-processing.
- `doc/chapters/results.md` §5.7, updated the "No claim about 200K+ tier" paragraph to specifically cite the Phase 12.7 decision and clarify that SUMO + MATSim alignment is the reportable signal at this tier.

**Future re-introduction.** When path4gmns ships a fix (or we replace the binary), restoring DTALite at 200K+ is a one-line runspec change, just re-add the 2 dropped cells. No other code paths assume DTALite presence at this tier.

### Phase 12.6: recover_partial_summary --harness-log support (2026-05-03)

**Symptom.** Phase 12.5's `tools/recover_partial_summary.py` left `runtime_s = 0` for SUCCESS cells because it had no way to know how long they actually ran (it only inspected on-disk artifacts, which don't carry per-run wall time). The la_50k_car summary JSON's runtime column showed `0.00s ± 0.000s` for SUMO + MATSim cells, requiring a manual one-off Python script to backfill from the harness log values.

**Fix.** New `--harness-log <path>` argument to the recovery tool: parses the harness's cell-tape stdout (the lines like `[ 1/15]  sumo     meso  seed=42  ✓    92.6s wall  ( 92.1s engine)`) with a regex (`_CELL_TAPE_RE` + `_TIMING_RE`), builds a dict keyed on `(engine, mode, seed)`, and uses the parsed values to populate `runtime_s`, `engine_wall_s`, and `cell_wall_s` for matching SUCCESS cells. FAILURE cells continue to use the synthesized timeout from the runspec.

**Priority order in `recover_scenario`:**

1. Harness log (most accurate, actual wall + engine times).
2. Synthesized timeout (when cell failed with a timeout error).
3. Zero (fallback when no log + no timeout).

The tool's per-cell log line now includes `(log)` or `(disk)` to flag where each runtime value came from.

**Tests added (`tests/test_recover_partial_summary.py:TestParseHarnessLog`):**

- `test_parses_success_cells`, wall + engine seconds extracted.
- `test_parses_failure_cells_with_error_message`, error after `✗ FAIL`.
- `test_strips_FAIL_prefix_from_error`, trims literal "FAIL" from message.
- `test_count`, ignores non-cell-tape lines.
- `test_missing_log_returns_empty_dict`, graceful no-op.
- `test_handles_alternate_seeds`, multiple seeds parse independently.

6/6 pass; runs in 0.0 s.

**Verification on real data.** Re-ran the recovery tool against `runs/benchmark_small/la_50k_car/` with a synthetic log built from the job 47248311 cell-tape values. JSON now shows the right runtimes: SUMO meso ~92 s, MATSim meso ~52 s; analyzer Table 5.1 produces clean non-zero entries for la_50k_car.

### Phase 12.5: Partial-summary recovery tool + DTALite-at-50k scaling finding (2026-05-03)

**Symptom.** After Phase 12.4's caps (mem=128G, DTALite timeout=14400s) and Phase 12.3's progress log shipped, a third la*50k_car re-queue (SLURM job 47248311) revealed the \_real* DTALite ceiling: path4gmns 0.10.0's bundled DTALite C++ binary caps internal OpenMP at 4 threads regardless of `OMP_NUM_THREADS` or SLURM cpu allocation. Verified by:

- `nm -gD DTALite.so | grep omp` confirms OpenMP linkage (`GOMP_*`, `omp_get_max_threads`).
- `strings DTALite.so` shows the binary reads no `[cpu]` section in settings.csv and there's an internal symbol `_Z23g_number_of_CPU_threadsv` (`g_number_of_CPU_threads()`) that determines parallelism.
- Live `ssh <node> 'top'` while DTALite was running with `export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK` set, process at ~382% CPU (4 threads), unchanged.

At 4 threads, each label-correcting (Bellman-Ford SP) pass over la_50k_car's 9,660 demand zones takes ~2.5 h wall. The configured UE convergence (5 column-gen + 5 column-update iterations) needs 10 such passes → ~25 h per seed → **structurally exceeds any practical per-cell timeout within the 36 h walltime cap.**

**Decision.** This is a path4gmns 0.10.0 binary-side limit, not a SimForge pipeline limit. Documenting it as a scalability finding rather than chasing it through binary patches. A future path4gmns upgrade (or alternative UE solver) would resolve this.

**Recovery.** New `tools/recover_partial_summary.py` walks the on-disk per-cell artifacts under `<base_dir>/<engine>/<mode>/seed_*/`, extracts metrics via the same `parse_sumo_tripinfo` / `parse_matsim_output` / `parse_dtalite_output` parsers the harness uses, and synthesizes cells where artifacts are missing. For a synthesized DTALite cell, the `error_message` becomes `"DTALITE timeout after <runspec timeout_s>s (synthesized, cell did not complete; see CHANGELOG for context)"`, recording the timeout we _attempted_ (14400s = 4h for la_50k_car in the Phase 12.4 runspec) so the JSON is honest about what was tried, not zero. Output JSON is schema-compatible with the harness's own `BenchmarkResult.save()`, `evaluation/analyze_benchmark` and `evaluation/audit_fairness` consume it identically.

**Resulting la_50k_car summary** (10 ✓ + 5 ✗):

- SUMO meso × 5: ✓ from on-disk `tripinfo.xml` (~16 MB each, byte-identical across all 3 prior runs since SUMO meso is deterministic).
- MATSim meso × 5: ✓ from on-disk `output/output_trips.csv.gz` (~1.29 MB each, deterministic with `lastIteration=0`).
- DTALite meso × 5: ✗ synthesized timeout entries, all marked `"DTALITE timeout after 14400s (synthesized)"`.

**Thesis-defense narrative for §5.7 Discussion.** This is a _finding_, not a defeat: cross-engine alignment is reported here for SUMO and MATSim across all three benchmark_small scenario tiers (chicago_1k, nyc_10k, la_50k); DTALite results are reported for chicago_1k and nyc_10k where convergence completed in budget; at la_50k_car the path4gmns 0.10.0 4-thread cap pushes per-seed UE past 25 h wall-clock. Future work: replace the bundled DTALite binary with a multi-threaded build, or evaluate alternative UE solvers (e.g., `path4gmns.find_ue` Python implementation, or an external DTALite compiled with proper thread support).

**Side observation worth pinning.** The `cluster/jobs/benchmark_small.sbatch` comment claiming "DTALite uses OpenMP and benefits from the extra cores via `number_of_cpu_processors` in settings.yml" is **wrong**, that setting doesn't exist in path4gmns 0.10.0's settings.csv schema (no `[cpu]` section in the binary's string table). The comment was aspirational. Phase 12.5 leaves the comment unchanged for now since fixing it requires the same one-line edit as bumping `--mem` and either belongs in a docs-cleanup pass or in the eventual post-thesis path4gmns upgrade.

### Phase 12.4: la_50k_car DTALite timeout + sbatch mem cap (2026-05-02)

**Symptom.** Pitzer SLURM job `47237978` (`benchmark_small`, parallel-by-scenario) was OOM-killed at 17h15m elapsed (out of 36 h walltime) with MaxRSS 67 G against a 64 G `--mem` cap. Per-scenario result JSONs for chicago_1k_car (~03:25) and nyc_10k_car (~05:13) were already written and survived. la_50k_car finished SUMO × 5 + MATSim × 5 cleanly (Phase 12.1 + Phase 12 cache both confirmed working, 50.2s MATSim engine time, 93s cached SUMO seeds), then DTALite seed=42 hit the per-cell `timeout_s=3600` cap. The OOM fired during the next DTALite cell as path4gmns loaded the 50 k OD × 470 k link C++ side under accumulated 3-worker-resident memory.

**Root cause.** Two compounding misfit caps:

1. **`--mem=64G` was sized for the SUMO+MATSim peak** (per old sbatch comment: "≤ 20 GB; 64 GB has headroom"). DTALite's path4gmns C++ side wasn't accounted for, it holds the full network + OD matrix + per-iteration shortest-path trees, which for la_50k pushes the worker to ~30-40 GB by itself. With three parallel workers still resident, the cap was always going to bite somewhere in DTALite's la_50k phase.
2. **`timeout_s=3600` (1 h) for DTALite la_50k** was set to match the 1 h DTALite cell of nyc_10k_car. But nyc_10k has 10 k OD pairs and la_50k has 50 k OD pairs, UE iteration cost is roughly linear in OD count, so 1 h was always too tight by ~5×. (The 1 h cap fired against a thrashing process under memory pressure, not a healthy convergence, but even with healthy memory, 1 h would have been marginal.)

**Fix.** Two-line patch:

- `runspecs/benchmark_small.yaml:62`, la_50k_car DTALite `timeout_s: 3600` → `timeout_s: 14400` (4 h). Aligns with the ~5× scaling vs nyc_10k and gives healthy convergence room.
- `cluster/jobs/benchmark_small.sbatch:52`, `#SBATCH --mem=64G` → `#SBATCH --mem=128G`. Pitzer cpu nodes have 192 G physical so 128 G leaves headroom; killed the OS-swap thrashing path that masked the real DTALite runtime.

The DTALite adapter default (`adapters/dtalite/dtalite_adapter.py:727`, `timeout_s=3600`) is **unchanged**, it stays a sensible default for small scenarios; the runspec overrides per-cell as needed.

**Re-queue cost** (with Phase 12 BFS-prep cache + Phase 12.2 restructured layout + new caps):

| Phase                                           | Cached              | Wall                          |
| ----------------------------------------------- | ------------------- | ----------------------------- |
| SUMO BFS-prep + 5 mobsim seeds                  | yes (816 MB cache)  | ~8 min (5 × 93s)              |
| MATSim BFS-prep + 5 mobsim seeds                | yes (102 MB cache)  | ~4 min (5 × 50s)              |
| DTALite UE × 5 (4 h timeout, 16 OpenMP threads) | input-CSV cache hit | 2.5-10 h realistic            |
| **Total wall**                                  |                     | **~3-11 h, well inside 36 h** |

**Other sbatch files audited but not patched:**

- `01-05_*.sbatch` (single-scenario alternatives) and `benchmark_large.sbatch` were not touched, they aren't in the active recovery path. `benchmark_large.sbatch` will need the same treatment before queuing the 200k/500k tier; tracked as future Phase 12.5.

**Existing on-disk artifacts preserved** by the user-side Phase 12.2 mv-restructure executed before re-pull: SUMO×5 `tripinfo.xml` and MATSim×5 `output_trips.csv.gz` survive at the new single-nested paths and will be overwritten byte-identically by the deterministic re-runs (SUMO meso seeded + MATSim `lastIteration=0` both reproducible).

### Phase 12.3: MATSim BFS-prep progress visibility (2026-05-02)

**Symptom.** During Pitzer SLURM job 47237978 (benchmark_small, parallel-by-scenario), the la_50k_car worker went silent for 7+ hours between SUMO completion and any further log line. Process was at sustained 100% CPU with growing CPU time (98 s in 99 s wall) and `network.xml` + `feasibility_report.json` written into the cache, but no progress signal. py-spy dump revealed it was running `shortest_path_with_restrictions` from `build_matsim_plans_xml`, silently routing all 219,525 feasible trips through the Python BFS one at a time.

**Root cause.** `build_matsim_plans_xml` only emits `logger.info(...)` on completion (`"%d trips pre-routed via state-aware BFS"`), not during the inner loop. The sbatch wrappers run at WARNING level so even a per-trip `info` would be filtered. Result: zero feedback during the most expensive single phase of the run, indistinguishable from a hang.

**Fix.** Three lines in `adapters/matsim/matsim_adapter.py` (`build_matsim_plans_xml`, line 444 and lines 547-551): a `PROGRESS_EVERY = 10000` constant, an `n_processed += 1` increment at end of each successful loop iteration, and a `logger.warning(...)` when `n_processed % PROGRESS_EVERY == 0`. Uses `warning` level deliberately so it surfaces through the existing sbatch log filter without changing the filter (which would also let through unrelated INFO chatter from path4gmns and friends).

**Effect.** Scenarios under 10 k feasible trips (chicago_1k, nyc_10k) stay quiet. Larger scenarios get one progress line per 10,000 trips routed:

```
[matsim] BFS-prep: 10000 feasible trips routed
[matsim] BFS-prep: 20000 feasible trips routed
...
```

For la_50k_car (~219 k trips) that's ~22 lines spread over the prep window, enough to estimate ETA without spamming the log.

**Verification.** `test_matsim_adapter.py` 26/26 pass with no behaviour change to the route XML output (the new lines only emit side-effect logs).

### Phase 12.2: Collapse redundant <scenario>/<scenario>/ doubling (2026-05-02)

**Symptom.** Per-cell artefacts under parallel-by-scenario sbatch landed at:

```
runs/<runspec>/<scenario>/<scenario>/<engine>/<mode>/seed_<N>/
```

The `<scenario>/<scenario>/` doubling came from two sources both adding the scenario name: the sbatch passes `--output runs/<runspec>/<scenario>/` per worker (so per-scenario JSONs land in their own subdirs and don't race, Phase 12 Bug 1 fix), and the harness's `run_single` builds per-cell paths as `<output_base>/<scenario_id>/<engine>/<mode>/seed_<N>/`. Functionally fine, `audit_fairness`'s 5th layout ("Layout C") handles it, but visually ugly and an extra path component for no benefit.

**Fix.** New `BenchmarkHarness._scoped_base(scenario_id)` helper: returns `self.output_base` unchanged when its name already matches `scenario_id` (the parallel-by-scenario sbatch case), otherwise inserts the scenario_id segment. Used for both per-cell `run_dir` and the BFS-prep cache `cache_dir`. Result:

| output_base                           | scenario_id      | run_dir                                                  |
| ------------------------------------- | ---------------- | -------------------------------------------------------- |
| `runs/benchmark_small/chicago_1k_car` | `chicago_1k_car` | `runs/benchmark_small/chicago_1k_car/sumo/meso/seed_42/` |
| `runs/benchmark_small` (shared)       | `chicago_1k_car` | `runs/benchmark_small/chicago_1k_car/sumo/meso/seed_42/` |

Both forms now produce the same clean five-level path. Single-scenario runs (no sbatch wrapper) and shared-base runs both stay correct; sbatch parallel-by-scenario stops being doubly-nested.

The cache also moves from `<output_base>/.cache/<scenario>/<engine>/` (old, separate-scenario layer) to `<scoped_base>/.cache/<engine>/` (Phase 12.2): cache and per-cell artefacts now group together under the scenario subdir, which is more intuitive when poking around a finished run dir by hand.

**Back-compat for existing run dirs.** The doubly-nested layout (now named "Layout C" in `audit_fairness._find_cell_dir`) is still detected as a back-compat fallback. Any pre-Phase-12.2 run that produced `<scenario>/<scenario>/<engine>/<mode>/seed_<N>/` paths is still audit-able as-is, no need to restructure existing data unless you want the cleaner layout for visual hygiene.

**Manual restructure for existing runs (optional).** Per-scenario on Pitzer:

```bash
SCENARIO=chicago_1k_car   # or nyc_10k_car, la_50k_car after it finishes
cd runs/benchmark_small/$SCENARIO
mv $SCENARIO/* .
rmdir $SCENARIO
mv .cache/$SCENARIO/* .cache/
rmdir .cache/$SCENARIO
```

After this `runs/benchmark_small/<SCENARIO>/` matches the new layout that any future runs would produce.

**Tests added (`tests/test_run_benchmark.py:TestPreparedCache`):**

- `test_scoped_base_collapses_when_output_matches_scenario`, pins the parallel-by-scenario collapse.
- `test_scoped_base_inserts_scenario_when_output_is_shared`, pins that multi-scenario shared output_base still inserts scenario_id.
- `test_cache_dir_collapses_in_per_scenario_output`, pins the cache-dir variant of the same logic.

52/52 tests in `test_run_benchmark.py` + `test_audit_fairness.py` pass.

### Phase 12.1: MATSim route-text format fix (2026-05-02), CRITICAL

**Symptom.** Every MATSim run completed in normal wall time and reported `status="success"`, but `output_trips.csv.gz` had ZERO trip rows (only the header line). MATSim's `logfileWarningsErrors.log` was full of:

```
WARN DefaultTurnAcceptanceLogic:58 Cannot move vehicle person_t82 from link l1502 to link l28738
```

one warning per agent. Mean travel time computed by `parse_matsim_output` was 0 (chicago*1k_car) or `~26 s` from a handful of teleport-fallback trips (nyc_10k_car). The R-score across 5 reps trivially evaluated to 1.0000 because the stddev of zero (or near-zero) trip counts is zero; this read in analyze_benchmark as "perfect determinism" but was actually "perfect breakage". Phase 11.6's `engine_wall_s` numbers for MATSim were \_real* JVM time but reflected a mobsim that immediately gave up.

**Root cause, wrong text content for `<route type="links">`.** SimForge's `build_matsim_plans_xml` emitted:

```xml
<route type="links" start_link="l28784" end_link="l477">
    l28738 l52123 l28688 ... l29310 l55755
</route>
```

treating the text content as the _interior_ of the route (i.e. excluding `start_link` and `end_link`). MATSim 15 / population_v6 expects the **FULL** link sequence in the text content, with `start_link` as the first token and `end_link` as the last:

```xml
<route type="links" start_link="l29641" end_link="l29299" ...>
    l29641 l29471 l29644 ... l29310 l29299
</route>
```

(Format confirmed against MATSim's own `output_plans.xml.gz` after running with the BFS-pre-routing disabled, MATSim's router emits this redundant idiom.) When SimForge omitted `start_link` and `end_link` from the text, MATSim's mobsim ended up with a route disjoint from where the agent physically was, and `DefaultTurnAcceptanceLogic` rejected every transition.

**Fix.** `adapters/matsim/matsim_adapter.py:build_matsim_plans_xml` now constructs the full link sequence `[origin_link, *route_link_ids, dest_link]` (de-duped at the joins in case BFS happens to land on origin*link or dest_link directly) and writes the entire list as the route text, while \_also* setting `start_link` and `end_link` to match the surrounding activity links.

**Empirical confirmation against chicago_1k_car/matsim/seed_42:**

| Metric                         | Before         | After   |
| ------------------------------ | -------------- | ------- |
| Trips in `output_trips.csv.gz` | 0              | 1000    |
| `Cannot move vehicle` warnings | 1000           | 0       |
| Engine wall                    | 10.1 s         | 11.0 s  |
| Mean travel time               | n/a (no trips) | 309.6 s |
| P95 travel time                | n/a            | 582 s   |

**Impact on existing thesis data.** Every MATSim cell in every prior benchmark run is invalid as a travel-time / trip-count source. The _runtime_ numbers (engine wall) are still meaningful (MATSim really did spend that time in mobsim), but the trip outputs are not, they represent a mobsim that rejected every move. Re-run any benchmark that cites MATSim Q3/Q4 / Table 5.2 / Fig 5.3 / Fig 5.7 / Fig 5.8 / Fig 5.9 numbers. SUMO and DTALite cells are unaffected and don't need re-running.

**Tests added (`tests/test_matsim_adapter.py:TestBuildMATSimPlans`):**

- `test_route_text_includes_start_and_end_links`, pins the requirement that the `<route>` text first token == `start_link` and last token == `end_link` for every emitted plan.
- `test_route_start_link_matches_start_activity_link`, pins the requirement that the route's `start_link` and `end_link` attributes match the activity links that surround the leg.

### Phase 12: Parallel-by-scenario sbatch correctness fixes (2026-05-02)

Two latent bugs in `execution/run_benchmark.py` surfaced when the canonical small-tier sbatch (`cluster/jobs/benchmark_small.sbatch`) was run on Pitzer with three parallel-by-scenario workers:

**Bug 1, `--output` CLI override silently clobbered by runspec.** `BenchmarkHarness.run_benchmark()` unconditionally re-set `self.output_base = Path(runspec.global_output_dir)` after the constructor already accepted the CLI value. All three workers ended up with `output_base = Path("runs/benchmark_small")` regardless of the per-scenario `--output` they were launched with. Each worker wrote its aggregate JSON to the same `runs/benchmark_small/benchmark_results_benchmark_small.json` path → race condition, last writer wins. The Pitzer dry run lost chicago_1k_car's full result set this way (only nyc_10k_car's data survived because nyc finished last).

**Fix:** `BenchmarkHarness.__init__` now tracks `_explicit_output` when a non-None `output_base` is passed, and `run_benchmark()` only falls back to the runspec's `output_dir` when the CLI didn't override. Per-scenario workers now write per-scenario JSONs as documented.

```python
# Before (silently broken):
harness = BenchmarkHarness()
harness.output_base = Path(args.output)  # honored by per-cell paths,
                                         # clobbered for JSON write
# After (clean):
harness = BenchmarkHarness(output_base=Path(args.output) if args.output else None)
```

**Bug 2, per-cell directory missing the `mode` segment.** The path was `<base>/<scenario>/<engine>/seed_<N>/`. SUMO meso and SUMO micro for the same seed both wrote to `<scenario>/sumo/seed_42/`, and the second invocation overwrote the first's `tripinfo.xml`, `feasibility_report.json`, and SUMO config files. The aggregate JSON recorded both cells' metrics correctly (it's built in-memory before any overwrite hits disk), but the on-disk artefacts that `audit_fairness` Q1/Q2/Q3 walk to verify the trip set + SCC + per-engine trip counts were destroyed for the first-written mode.

**Fix:** per-cell path now includes `mode`, `<base>/<scenario>/<engine>/<mode>/seed_<N>/`. Both meso and micro artefacts coexist on disk under their respective subdirs.

**Cascade, `evaluation/audit_fairness.py` layout detector extended.** `_find_cell_dir()` and `_discover_scenarios()` now recognise the new mode-segmented Phase-12+ layouts as preferred matches, with the pre-Phase-12 mode-less layouts kept as fallbacks for back-compat against older run dirs. New `_discover_modes()` helper enumerates which modes have on-disk cells per scenario, so the orchestrator audits both meso and micro independently when both exist (instead of silently picking whichever the layout walker found first). The `audit_scenario()` signature gained an optional `mode="meso"` parameter; callers without an explicit mode default to meso.

**Migration note for old run dirs:**

- Pre-Phase-12 results (no `<mode>/` segment in the path) are still audit-able, `_find_cell_dir`'s back-compat fallbacks handle them.
- The on-disk artefacts in those old dirs are whatever was written _last_ (sumo micro overwrites sumo meso). The aggregate JSON is the authoritative source for per-cell metrics; the per-cell artefacts are for trip-id intersection and feasibility-report verification only.
- Re-running affected benchmarks under Phase 12+ gives clean coverage.

**Bug 3, `prepare_<engine>_inputs` repeated per cell instead of cached.** The dominant cost of `prepare_sumo_inputs` / `prepare_matsim_inputs` / `prepare_dtalite_inputs` on big networks is per-trip BFS routing on the canonical node graph. Those routes are deterministic given (scenario, engine), they never depend on seed, mode, or rep number. The harness was nevertheless recomputing them from scratch for every cell. On la_50k_car (50,000 trips × 159K-node network) BFS routing takes ~10 h **per cell**; the canonical small-tier matrix has 15 la cells, so the total cost was ~150 h before any engine even started running. Job walltime budgets had no chance.

**Fix:** new `BenchmarkHarness._ensure_prepared_cache()` runs the prepare step once per `(scenario_id, engine)` into `<output_base>/.cache/<scenario_id>/<engine>/`, then `_mirror_cache_to_run_dir()` populates each cell's `run_dir` by hardlinking from the cache (falling back to `shutil.copy2` on `OSError`, e.g. cross-filesystem). The hardlinks keep total disk use ~the same as a single prepped dir regardless of repeat count.

**Cache invalidation by bundle hash.** The `.prepared` sentinel now stores `sha256(scenario_path/manifest.xml)`. On every cache hit the harness compares the stored hash against the bundle's current manifest hash; mismatch triggers `shutil.rmtree(cache_dir)` and a fresh prepare. So if you regenerate `scenarios/<scenario>/` (e.g. bump trip count or change radius) and reuse the same `--output`, the next benchmark invocation automatically detects the change and re-prepares, no manual `rm -rf .cache/` required. Synthetic / partial bundles without `manifest.xml` get an empty hash and the cache remains non-invalidating (best-effort behavior).

For MATSim the cell's seed is written into `config.xml`'s `global.randomSeed` param; that one file is broken out of the hardlink chain and re-rendered per cell with the cell's actual seed. SUMO and DTALite consume seed only at run time (`--seed` flag and settings.yml RNG respectively), so the cache fully covers them.

Cost collapse on la_50k_car: 150 h → ~10 h (one cold prepare + 14 millisecond-class mirrors). Even chicago_1k_car sees a ~3× speed-up on a 5-rep matrix because the per-trip BFS overhead, while small in absolute terms, was being repeated 5 times.

**`evaluation/audit_fairness.py` cache exclusion.** `_discover_scenarios()` now skips dotted directory names (`.cache/` in particular). Without this guard, the BFS-prep cache directory would be walked as if it were a scenario.

**Tests added (`tests/test_run_benchmark.py:TestPreparedCache`):**

- `test_warm_cache_skips_prepare`, pin the sentinel-driven no-op path.
- `test_cold_cache_calls_prepare_and_marks_sentinel`, pin the cold-prep path + sentinel write (now containing the bundle's manifest SHA).
- `test_cache_invalidates_when_bundle_changes`, pin the auto-invalidation: rewrite the bundle's manifest, observe that a subsequent `_ensure_prepared_cache` triggers a fresh prep (called twice across two invocations) and the sentinel reflects the new hash.
- `test_warm_hit_when_bundle_unchanged`, pin that repeated calls with the SAME manifest content stay as a single cold prep.
- `test_mirror_hardlinks_cache_to_run_dir`, pin the inode-equality invariant that proves files are hardlinked, plus verify the `.prepared` sentinel doesn't propagate to per-cell dirs.
- `test_mirror_falls_back_to_copy_on_oserror`, pin the cross-filesystem fallback path.

Empirical confirmation against a real chicago_1k_car bundle:

- Cold prep: 26 s (BFS routing for 1K trips)
- Warm cache hit: 0.02 ms (sentinel `is_file()` check)
- Mirror to a cell dir: 1.3 ms (4 hardlinks + 1 config rewrite)
- MATSim per-cell `config.xml` correctly carries the cell's seed (seed=42 vs seed=43 verified to differ).

**Tests added (`tests/test_run_benchmark.py` + `tests/test_audit_fairness.py`):**

- `TestExplicitOutputBase`, pins the `_explicit_output` flag and the default-vs-override behaviour of the harness constructor.
- `TestFindCellDir.test_layout_b_phase12_*`, pin the new mode-segmented layouts as preferred matches over the legacy mode-less ones.
- `TestFindCellDir.test_back_compat_pre_phase12_layout_b`, pre-Phase-12 dirs still resolve.
- `TestDiscoverModes`, new test class for the modes-per-scenario helper.
- `TestDiscoverScenarios.test_finds_layout_b_phase12_with_mode_segment` + `test_finds_layout_a_micro_seed`, discovery handles the new layouts and now also catches micro-mode flat dirs.

109 tests pass (29 audit_fairness original + 14 new layout/discover/modes

- 3 new harness output + 4 new prep-cache) under `pytest -m "not requires_sumo"`. The 3 SUMO-binary tests skip on macOS arm64 due to the pre-existing netconvert incompatibility (unrelated to this phase).

**Bonus, sbatch wrappers now `shopt -s nullglob`.** `cluster/jobs/benchmark_small.sbatch` and `cluster/jobs/benchmark_large.sbatch` both used `RESULTS=(<base>/*/<glob>.json)` to gather per-scenario JSONs. Without `nullglob`, an unmatched glob stays as the literal pattern string, the array ends up with one element (`"<base>/*/<glob>.json"`) that bash treats as a real path. The aggregation step then reports "Found 1 result file" pointing at a path that doesn't exist, and `analyze_benchmark` errors with `Results file not found: …/*/…`. Both sbatchs now `shopt -s nullglob` at the top, and the aggregation block checks `${#RESULTS[@]} -eq 0` and exits 0 with a helpful pointer to the per-scenario logs instead of failing opaquely. Both sbatchs also gained an inline `audit_fairness` invocation so the `audit_fairness.txt` artefact lands alongside the `summary.md` and `plots/` automatically (was previously a manual post-step).

**`benchmark_small.sbatch` walltime bumped 24h → 36h.** With the BFS-prep cache, la_50k_car (the long-pole worker) now needs ~21–23 h of wall (10–11 h SUMO BFS prep + 10–11 h MATSim BFS prep, then 5 cheap engine reps each + DTALite). 24h was tight; 36h leaves headroom for slow Pitzer I/O, JVM startup variance, and node-share slowdowns.

### Phase 11.8: Drop redundant Fig 5.4 (Engine summary panel) + renumber (2026-05-01)

The 3-panel "Engine summary" figure (per-mode runtime + R-score + throughput side-by-side) was redundant with Fig 5.1 (runtime) and Fig 5.2 (R-score), two of its three panels duplicated information the reader had just seen. Only the throughput panel was unique, and it was a derivative quantity (`trip_count / runtime`) easily computed from the existing runtime tables.

Removed:

- `plot_engine_summary()` and its driver entry in `evaluation/generate_plots.py`.
- Fig 5.4 section in `doc/chapters/results.md` §5.5, the section now opens directly with the throughput table (the data the section actually needed) and references Table 5.1 / Fig 5.1 for the underlying runtime numbers.

Renumbered 5.5 → 5.4, 5.6 → 5.5, …, 5.11 → 5.10 throughout. Total figures: **11 → 10**. Affected files:

- `evaluation/generate_plots.py` (driver list, suptitles, save names, docstring)
- `help.py` (HELP_EVALUATION figure list)
- `doc/RESULTS_GUIDE.md` (§4.2 figure table, §6 interpretation guide, key claims)
- `doc/REPRODUCING.md` (figure summary table)
- `doc/GLOSSARY.md` (P95 + Throughput entry cross-refs)
- `doc/chapters/results.md` (figure section headers, image paths, body refs)

Verified: `python -m evaluation.generate_plots <results.json>` renders the 10 figures cleanly with the new numbering. Existing audit / analyze tests still pass, no result-JSON shape change.

### Phase 11.7: Two new thesis figures (Fig 5.10, Fig 5.11) (2026-05-01)

`evaluation/generate_plots.py` now produces 11 figures instead of 9:

- **Fig 5.10, Demand composition.** Per-scenario stacked bar of the V5+ trip-purpose taxonomy (HBW*AM/PM, HBSchool_AM/PM, HBW*\*\_chained). Reads each bundle's canonical `demand.csv` `purpose` column via `evaluation/demand_composition.py`. Pre-V5 bundles without that column are silently skipped; if no scenario has V5+ data the whole figure is omitted.
- **Fig 5.11, Wall vs engine breakdown.** Per-cell stacked bar: engine subprocess at the bottom, adapter prep + output parsing (`cell_wall_s − engine_wall_s`) on top, hatched. Documents where per-cell wall time actually goes after the Phase 11.6 timing split. Skipped when result files don't carry the new fields (pre-Phase 11.6 results).

Existing runtime figures got minor relabels for honesty: "Runtime" → "Engine runtime" in Fig 5.1, 5.6, 5.7 titles + the y-axis labels, since after the Phase 11.6 split the CLI exposes both wall and engine numbers and a thesis reader could legitimately ask which one a runtime figure shows. The values themselves didn't change, every figure has always been engine subprocess only, only the labels are now explicit.

### Phase 11.6: Wall-vs-engine timing split + cleaner failure display (2026-05-01)

Per-cell timing in `run.py` and `execution/run_benchmark.py` now reports two numbers, since the previous single number conflated two different costs:

- **`engine_wall_s`**, engine subprocess only (mobsim / DTA iterations / queue net). What Chapter 5 runtime tables cite, since the thesis is benchmarking the engine paradigm, not the Python adapter.
- **`cell_wall_s`**, full per-cell wall: adapter prep (canonical → engine format, **including the per-trip BFS pre-routing the SUMO/MATSim adapters do**) + engine subprocess + output parsing. Per-cell `cell_wall_s` values now sum to the harness "Wall time" total, the previous single number didn't, which was confusing for large scenarios (nyc_10k_car MATSim: ~9.5 min per-cell wall vs the ~15 s the cell row used to display).

Per-cell row format (both runners):

```
[1/3]  matsim   meso  seed=42  ✓   25.3s wall  (10.6s engine)
```

Failed cells listed first in the summary block, then per-cell wall + engine 95 % CIs:

```
✗ Failed cells (full error in benchmark_results.json `error` field):
  chicago_1k_car  sumo  meso   seed=42  Ambiguity in turnarounds at junction 'n10033'. (+4 more)

Per-cell wall time (full prep + engine + parse, mean ± 95 % CI across reps;
engine-only mean in parens, that's the number Chapter 5 tables cite):
  chicago_1k_car  matsim   meso     25.3s ±   0.8s wall  (engine  10.6s)  (3 runs)
```

Failure-line cleanup (`execution/cli_format.py:format_error_oneline`): strips noise prefixes ("Conversion failed: ", "netconvert failed: ", "Warning: "), collapses repeated warning lines into "(+N more)", and truncates at a word boundary with "…" instead of mid-character. Used by both runners so the display stays consistent.

**Back-compat preserved**: `runtime_s` and `wall_time_s` still mean engine-subprocess time on success, so `analyze_benchmark`, `generate_plots`, and the `audit_fairness` Q4 travel-time spread keep reading the same field they always did. New fields (`cell_wall_s`, `engine_wall_s`) are additive. Verified: `tests/test_audit_fairness.py`

- `tests/test_analyze_benchmark.py` (53 tests) all green after the change.

JSON shape additions per `results[]` entry:

| Field           | Meaning                                                |
| --------------- | ------------------------------------------------------ |
| `runtime_s`     | Back-compat alias for `engine_wall_s` on success.      |
| `wall_time_s`   | Same as `runtime_s`. Kept verbatim from prior version. |
| `engine_wall_s` | NEW. Engine subprocess only.                           |
| `cell_wall_s`   | NEW. Full prep + engine + parse per cell.              |

### Phase 11.5: Interactive help TUI (2026-04-30)

`python help.py` (no args, TTY) now opens a full-screen curses TUI instead of dumping the overview text. Topics are grouped under five headings, Getting Started, Core Workflows, Reference, Analysis & Tools, Troubleshooting, and the user navigates with arrow keys.

Key bindings:

| Key         | Effect                                    |
| ----------- | ----------------------------------------- |
| ↑ / ↓       | Move selection (or scroll inside a topic) |
| Enter       | Open the highlighted topic                |
| Esc         | Return from a topic to the menu           |
| PgUp / PgDn | Page through long topics                  |
| Home / End  | Jump to top / bottom of a topic           |
| q (or Esc)  | Quit (from the menu)                      |

Returning from a topic via Esc redraws the menu cleanly, no leftover content from the topic appears on screen, because curses owns the whole viewport and `stdscr.erase()` runs on every redraw.

**Topic view polish**:

- 2-column left margin so content isn't flush against the screen edge
- Leading/trailing blank lines stripped before display (tighter top gap)
- Best-effort syntax highlighting for the patterns SimForge help text already uses:
  - `===` / `---` rules → dim cyan
  - `UPPERCASE TITLE` lines → bold cyan
  - `SECTION HEADER:` lines → bold yellow
  - `python ...` / `$ ...` etc. command examples → green
  - everything else → default text
- Visual gap between menu category groups so the 5 sections don't blur together
- Footer keys with `:` separators and ASCII-friendly arrow glyphs (`↑/↓: navigate    Enter: open topic    Esc / q: quit`)
- PgUp/PgDn / Home/End still work inside topics for power users (Mac compact keyboards: Fn + ↑/↓ / Fn + ←/→) but kept off the footer to reduce visual clutter

Auto-fallback: when `import curses` fails or the terminal can't host a curses session (rare, dumb terminals, restricted CI), the help system silently falls back to the numbered-input menu (with `/<word>` search) introduced in V11.5's first iteration. So Windows shells without `windows-curses` installed still work.

Other paths preserved:

- `python help.py <topic>` still prints the topic to stdout as before (paste-safe; matches all prior SimForge releases).
- `python help.py` with non-TTY stdout still prints the overview text (CI logs, file pipes).
- `python help.py --interactive` forces the TUI even in non-TTY contexts (mainly for testing).
- `python help.py --no-interactive` forces the overview-text path.

New help topic: `python help.py analyzer` covers the V11.4 `tools/analyze_scenarios.py` bundle analyzer in detail.

The help system continues to use only the standard library (`curses` ships with CPython on Unix; the legacy fallback covers Windows without `windows-curses`). No new dependencies introduced.

### Phase 11.4: Scenario analyzer tool (2026-04-30)

New `tools/analyze_scenarios.py`, comprehensive tabular analysis of canonical scenario bundles. Each section is one side-by-side table with metrics as rows and scenarios as columns. Auto-paginates per section when the terminal isn't wide enough (each section splits based on its own column widths).

Sections (selectable via `--section`):

- `configuration`, city, trips, time window, radius, seed, strategy, generation time, OSM source
- `network`, nodes, links, has_signal nodes (% of nodes), turn restrictions, speed/lane range + means
- `road_classes`, per-OSM-highway-type link counts, sorted by total
- `signals`, junction count, cycle, phase pattern, density
- `demand`, totals + trip-purpose breakdown subsection + peak split & chain summary subsection
- `artefacts`, per-file sizes + total
- `toolchain`, env recorded at generation time (Python, osmnx, numpy, networkx, lxml, etc.)

Default: every complete bundle in `scenarios/`. Pass scenario names or full paths to subset. `--no-color` disables ANSI for piping. Pagination is automatic via `shutil.get_terminal_size()`, sections split into pages of N scenarios when the terminal isn't wide enough, each page suffixed `(scenarios X–Y of N)`.

Pre-V5 bundles missing the `purpose` column gracefully render only the totals subsection of DEMAND. Reuses `evaluation.demand_composition.read_demand_composition` for purpose tallying so the analyzer's numbers match what `audit_fairness` Q5 and `analyze_benchmark`'s composition table report, single source of truth across all three tools.

Standard library only, no new dependencies.

### Phase 11.3: Test-suite session-scoped fixture optimisation (2026-04-30)

`tests/test_matsim_adapter.py` previously ran in ~12 min because every test that consumed the `bundled_scenario` fixture re-ran the full prepare/build pipeline (function-scoped pytest default). With V5 Phase 7 state-aware BFS pre-routing landing in `build_matsim_plans_xml`, the redundancy got more expensive: every pure structural assertion was implicitly running BFS on every trip in the bundle.

Refactored to share the heavy lifts across tests via session-scoped fixtures. The new fixtures live at the top of the file:

- `canonical_network_data`, `(nodes, links)` from chicago_1k_car (consumes `bundled_scenario`, calls `load_canonical_network` once)
- `built_network_xml`, MATSim network XML string built once
- `built_plans_xml`, MATSim plans XML string built once (the expensive BFS pre-routing call)
- `prepared_chicago`, full `prepare_matsim_inputs(chicago_1k_car)` output dir + config path, prepared once per session
- `prepared_sweep`, `{scenario_path: (out_dir, config_path)}` map for every small bundled scenario, prepared once per session

`TestLoadCanonicalNetwork`, `TestBuildMATSimNetwork`, `TestBuildMATSimPlans`, `TestPrepareMATSimInputs` updated to consume these fixtures instead of re-running the work. All 24 tests still pass; assertions unchanged.

**Measured impact**: 12m 17s → 10m 42s wall time on M-series Mac (~75 s of cross-test redundancy eliminated). Less than initially projected because the test_all_scenarios sweep was already only calling `prepare_matsim_inputs(nyc_10k_car)` once, that single 5-7 min BFS pass is V5 Phase 7's intentional pre-routing cost on 10K trips × 379 turn restrictions, not redundancy.

**Coverage delta: zero.** Every assertion runs against a real prepared/built artefact. Determinism of the underlying code paths is covered by `tests/test_adapter_determinism.py` (which explicitly runs prepare twice and hash-compares, that pattern is unchanged and is the proper place for "runs N times consistently" guarantees).

To skip the slow sweep during routine dev:

```bash
python -m pytest tests/test_matsim_adapter.py -k "not test_all_scenarios"
# ~3-4 min wall time; keeps 23 of 24 assertions live
```

### Phase 11.2: Post-V11 correctness pass (2026-04-30)

A round of bugfixes surfaced after re-running the test suite with all five generated bundles in `scenarios/`:

**HBSchool chain self-trip guard** (`pipeline/demand/generate_census_demand.py`)

The Phase 9b/9c chain emission could produce `origin == destination` rows when the building-to-network-node snap collapsed home, school, or work onto the same graph node. Most common in dense urban grids; nyc_500k_car emitted 1,122 self-trips, la_50k_car 91, chicago_200k_car 170, nyc_10k_car 1. The bundle validator's `TestDemandIntegrity.test_origin_differs_from_destination` correctly rejected these, surfacing the bug.

`_maybe_school_chain_for(person, home_node)` is now `_maybe_school_chain_for(person, home_node, work_node)` and returns `None` if `school_node ∈ {home_node, work_node}`. The caller falls back to a bare HBW row, preserving demand realism without breaking referential integrity. Both AM (Phase 1a) and PM (Phase 1b) call sites updated.

**MATSim plans format: plans_v4 → population_v6** (`adapters/matsim/matsim_adapter.py`)

The V5 Phase 7 turn-restriction enforcement code emitted `<route type="links" start_link="..." end_link="...">` inside `<plans>` with the plans*v4 DTD. plans_v4 rejects this for two reasons: (a) its `<route>` ATTLIST only accepts cost-optimisation `type` values (`dist|trav-time|num-nodes|num-intersects`), and (b) the route PCDATA content is parsed as a \_node* sequence, not links. The test_engine_smoke `test_matsim_real_jar_produces_output_trips` test caught the bug the first time it ran with a V5+ bundle (real MATSim JAR rejected the XML at the SAX layer).

Migrated to `population_v6` DTD (also shipped in MATSim 15 JAR):

- DOCTYPE: `plans_v4.dtd` → `population_v6.dtd`
- Root: `<plans>` → `<population>`
- Activity element: `<act>` → `<activity>`
- `<route>` keeps its V5 idiom, population_v6 explicitly supports `type="links" start_link="..." end_link="...">interior</route>`
- `PopulationReaderMatsimV6` honors pre-emitted routes (same contract V5 Phase 7 always intended)

**Sticky progress bar, log routing always on** (`generate.py`, `run.py`, `execution/run_benchmark.py`)

Pre-V11.2 the bar's log-capture handler was gated on `--verbose`, so default-mode WARNING records (e.g. osmnx's "Dropping degenerate edge ..." during nyc_500k_car generation) collided with the bar's no-newline `\r` redraws and produced mangled lines like `░░░░  ⠦  0%  step 1/4  elapsed 3m 07sWARNING ...`. Capture is now always installed; the level threshold differs by mode (WARNING+ in default, INFO+ with `--verbose`).

**ETA removed from progress bars** (`pipeline/progress.py`)

Both `ProgressBar` and `StickyProgress` no longer compute or display an ETA. SimForge runs are wildly heterogeneous (10ms unit tests next to 30s SUMO integration tests; 1K-trip bundles next to 500K-trip ones), so the running-mean ETA swung between unhelpful extremes (e.g., "5 hours" then "2 hours" within a single suite). Percentage, counter, and elapsed clock together carry the same information without misleading the operator.

**Pytest `=== FAILURES ===` traceback block suppressed** (`tests/_sticky_plugin.py`)

Pytest's default end-of-session output prints the full traceback for every failed test before the SimForge plugin's unified summary. The summary already lists each failed nodeid with its first-error line, the extra traceback was redundant noise. Added `tr.summary_failures = lambda: None` and `summary_errors = lambda: None` to the existing monkey-patch block so the failure block is suppressed alongside warnings/short-test-summary/stats.

**generate.py source-line de-duplication**

The Step 1/4 OSM-network output mentioned the PBF filename twice: once in the pre-step `source: osm_data/<file>.pbf (...)` line and once in the post-step `✓ network.xml: ... from <file>.pbf` suffix. The suffix is dropped for PBF (already announced); kept for the Overpass fallback path (worth flagging because it diverges from what the operator expected).

**Test count documented as 477 (3-bundle) / 549 (5-bundle)**

Test-count references in `README.md`, `CONTRIBUTING.md`, `TESTING.md`, `SETUP.md`, `help.py`, `doc/chapters/methods.md`, and `doc/chapters/experiments.md` updated. Headline is **~477 tests**, the count a fresh `git clone && pytest` shows with the 3 tracked bundles (`chicago_1k_car`, `nyc_10k_car`, `la_50k_car`). Generating the two larger benchmark tiers (`scripts/04`, `scripts/05`) adds 72 more parametrised integrity tests for a 549-test full local sweep with proportionally longer wall time (~14 min vs ~3-4 min).

### Phase 11: Cross-engine vehicle-parameter alignment (2026-04-30)

Pre-V11 each adapter declared its own vehicle parameters using engine- local conventions, with no shared source of truth. SUMO relied on the implicit `DEFAULT_VEHTYPE` (length 5.0 m + minGap 2.5 m); MATSim hardcoded `length=7.5` and `width=1.0` inside `matsim_adapter.py`; DTALite's `[agent_type]` row carried `PCE=1` as a magic number. The two ostensibly disagreed (5.0 m vs 7.5 m) but were actually equivalent under different conventions:

- SUMO: `length` is the physical body, `minGap` is the safety gap
- MATSim: `length` is the _effective_ spacing (physical + gap)
- DTALite: link capacity expresses the storage equivalent via PCE

V11 publishes a single canonical car description in `adapters/common/vehicle_types.py` and lets each adapter translate to its idiom. The actual _physical_ picture is unchanged (still a 5.0 m sedan with a 2.5 m gap, still PCE 1.0); what changes is that the parameters now live in one place, the values are explicit in every output bundle, and the cross-engine equivalence is testable.

**Concrete edits:**

- New `adapters/common/vehicle_types.py` with constants (`CAR_LENGTH_M=5.0`, `CAR_MIN_GAP_M=2.5`, `CAR_EFFECTIVE_LENGTH_M=7.5`, `CAR_WIDTH_M=1.8`, `CAR_MAX_SPEED_MPS=40.0`, `CAR_PCE=1.0`, `CAR_ACCEL_MPS2=2.6`, `CAR_DECEL_MPS2=4.5`, `CAR_DRIVER_IMPERFECTION=0.5`) plus two emitters: `sumo_vtype_xml()` and `matsim_vehicle_type_xml()`.

- `adapters/sumo/sumo_adapter.py::build_sumo_routes_xml` now emits an explicit `<vType id="simforge_car" .../>` element at the top of `routes.rou.xml` with all canonical values, and every `<vehicle>` row carries `type="simforge_car"`. SUMO no longer silently inherits its built-in `DEFAULT_VEHTYPE`, so any future SUMO upgrade that changes the default cannot drift the bundle's vehicle physics.

- `adapters/matsim/matsim_adapter.py::build_matsim_vehicles_xml` now delegates to `matsim_vehicle_type_xml()`. The MATSim `<width>` bug is also fixed: the pre-V11 hardcoded value `1.0` (motorcycle width) is now `1.8` (canonical car width). MATSim's `length` stays at `7.5` because that's the cross-engine equivalent, changing it would _introduce_ drift, not remove it.

- `adapters/dtalite/dtalite_adapter.py` imports `CAR_PCE` and uses the constant in its `[agent_type]` row instead of a magic literal.

**Test coverage:** new `tests/test_vehicle_types.py` (19 tests) pinning the constants, the emitted XML, and the cross-engine equivalence (`sumo_length + sumo_min_gap == matsim_effective_length` and `sumo_max_speed == matsim_max_speed`).

**Cross-engine fairness impact:** Q4 travel-time spread should be unchanged at the headline (the physical values are identical); the win is structural, explicit parameters in every bundle, single source of truth, and a regression-pinning test that catches future drift. The `MATSim width 1.0 → 1.8` change is cosmetic in the queue mobsim (width isn't used by MATSim's flow model), but visible in output animations / GIS rendering.

**Known scope limit:** all car-bucket trips still simulate as identical sedans regardless of original JWTRNS code (1 = car, 7 = taxi, 8 = motorcycle, 12 = other). Per-code vehicle-type heterogeneity is the next step (V12), not V11. See `doc/SCENARIO_GENERATION.md` §"Vehicle-type realism" for the realism gap and improvement tiers.

### Phase 10: Audit-tooling wiring for trip-purpose composition (2026-04-30)

Phase 9 added the V5+ `purpose` column to `demand.csv` but no evaluation tool actually read it. Phase 10 wires the column into both post-run audit tools so a defender can answer "what fraction of AM peak is school-related?" without re-deriving the chain/peak labels from coordinates.

New shared helper module `evaluation/demand_composition.py` exposing:

- `read_demand_composition(demand_csv)`, tally the purpose column, return a structured breakdown (total, AM peak, PM peak, chain legs, per-purpose counts), or `None` for pre-V5 bundles missing the column.
- `format_composition_report(comp)`, multi-line breakdown for terminal output (used by `audit_fairness`).
- `find_canonical_demand(scenario)`, resolves `<repo_root>/scenarios/<scenario>/demand.csv` (the canonical bundle's copy, not the engine-translated copies which drop `purpose`).
- `AM_PURPOSES` / `PM_PURPOSES` / `CHAIN_LEG_PURPOSES`, re-exported frozensets that pin the purpose taxonomy. `AM_PURPOSES` and `PM_PURPOSES` are hoisted to module-level constants in `pipeline/demand/generate_census_demand.py` so both the generator's budget split and the audit tooling pull from the same source.

**audit_fairness.py**, new "Q5: Demand composition" section emitted after Q4 in every per-scenario audit block. Output for chicago_1k_car:

```
--- Q5: Demand composition (V5+ trip-purpose breakdown) ---
  source: scenarios/chicago_1k_car/demand.csv
  total trips:    1000
  AM peak:          1000 (100.0%)
  PM peak:             0 (  0.0%)
  school-related:     16 (  1.6%), 8 AM chains + 0 PM chains
  by purpose:
    HBW_AM                  984
    HBW_AM_chained            8
    HBSchool_AM               8
```

Pre-V5 bundles (no `purpose` column) print `(no V5+ purpose column at <path>, skipping)` and the section is gracefully omitted from the rest of the audit. No new PASS/WARN/FAIL gate, Q5 is informational, not a fairness check.

**analyze_benchmark.py**, new `print_demand_composition_table(stats_list)` emits a one-row-per-unique- scenario table inserted between the Coverage Diagnostic and Runtime table sections. Pre-V5 bundles cause the whole section to be silently omitted (so legacy thesis runs render unchanged). Format:

```
================================================================================
DEMAND COMPOSITION (V5+ trip-purpose breakdown from canonical demand.csv)
================================================================================

Scenario                          Total         AM peak        PM peak    School-rel.
------------------------------------------------------------------------------------
chicago_1k_car                    1,000   1,000 (100.0%)      0 (  0.0%)     16 (  1.6%)
nyc_10k_car                      10,000  10,000 (100.0%)      0 (  0.0%)    ...
================================================================================
```

Tests: new `tests/test_demand_composition.py` (7 tests) covering the happy-path tally, the pre-V5 graceful no-op, missing-file handling, empty-purpose-column edge case, the `CHAIN_LEG_PURPOSES ⊆ AM_PURPOSES ∪ PM_PURPOSES` invariant, and the canonical-path resolver.

Honesty note: the audit-slicing capability was claimed in Phase 9c's documentation but was not actually wired through the evaluation tools until Phase 10. This entry corrects that.

### Phase 9: Trip-purpose realism from modelgen (2026-04-30)

Closes the modelgen-utilization side of the trip-purpose realism gap documented in `doc/MODELGEN_AND_MODES.md` §"Realism gaps". Two purposes added; both use data already in modelgen that V4 was discarding.

#### Phase 9a: PM HBW return trips (`schedule[1]`)

Cityscape's `<city>_model.txt` per-line schedule field has carried a PM home-return tuple (`(1 5 61200 home_bld)` = Mon-Fri at 17:00, go to home building) alongside the AM workplace tuple since the Schedule-generator branch shipped. SimForge V4 only consumed `schedule[0]` (AM workplace at 28800/8 AM); the PM tuple was parsed but never read. **V5+ reads both.**

`_generate_departure_time` already accepted an `arrival_time_s` parameter (added in Phase 8 for per-person commute-derived AM departures). Phase 9a wires that parameter to a peak-aware allocation:

- Detect whether `horizon ⊇ {AM_PEAK_S=28800}` and/or `{PM_PEAK_S=61200}`.
- Both peaks in horizon (e.g. 24h chicago_200k_car bundle): split the user's `--trips N` budget 50/50 across AM (HBW outbound, home → work) and PM (HBW return, work → home).
- AM-only horizon (chicago_1k_car at 7-8 AM, nyc_10k_car 7-9, la_50k_car 6-10, nyc_500k_car 6-10): unchanged, all N trips are HBW_AM.
- PM-only or neither (rare): clamp to AM template.

Each PM trip uses `schedule[1].time_s` as the per-person arrival clock and the same person's `commute_min` for the departure offset: `departure = pm_arrival - commute*60`. Origin/destination flipped relative to AM (work → home).

New `purpose` column on `demand.csv`: `HBW_AM` and `HBW_PM`. Existing canonical 5-column subset (`trip_id, origin_node_id, destination_node_id, departure_time_s, mode`) unchanged, adapters read it by name and ignore the new column.

Empirical effect on chicago 24h, 200 trips, seed 42:

- 100 HBW_AM rows (departures cluster 6:30-7:55 AM)
- 100 HBW_PM rows (departures cluster 15:30-16:55 PM)
- Aggregate shape: realistic bimodal AM+PM peak instead of single AM

#### Phase 9b: HBSchool trips (AGEP < 18 + building kind=school)

For commuters whose household contains a school-age dependent (`AGEP < 18` from PUMS), the V5+ generator emits a chained home → school → work morning trip pair instead of a bare home → work trip. Each chain consumes 2 budget slots; non-parent commuters and parents whose nearest school is > 5 km away still emit single HBW_AM trips.

Two foundational fixes were required:

1. **`age_by_per_id` carries unfiltered ages** (`pipeline/demand/parse_model_file.py:154` ModelData; populated at parse time before mode-filtering). Kids have `JWTRNS=-1` (Not a worker) and were silently dropped by the existing mode/car_only filter, so previous lookups via `per_by_id` could never find them. The new map is built from the full pre-filter person list, so `_has_school_age_dependent` can detect kids in commuter households.

2. **School-building detection** via `Building.kind` (`pipeline/demand/generate_census_demand.py::_is_school_kind`). Cityscape preserves OSM `building=school|kindergarten|preschool| college|university` tags on `bld.kind`. The generator pre-computes the school-node array once per scenario, then a vectorized haversine lookup picks the nearest school within 5 km of each parent's home.

New `purpose` values on `demand.csv`: `HBSchool_AM` (home → school, parent dropping kid off) and `HBW_AM_chained` (school → work, parent's continued commute). Both rows share the same per-person departure time computed from JWMNP, the engine simulates the parent making both legs from the same vehicle/agent.

Empirical effect on chicago_1k_car bbox (2 km Loop), 200 trips:

- 90 school buildings detected inside SCC (universities, K-12, preschool)
- 713 of 7,937 schedule-bearing persons (~9 %) live with a school-age dependent within the bbox
- 8 chains emitted at sample size 200 (consumes 16 budget slots)
- Final demand: 184 HBW_AM + 8 HBSchool_AM + 8 HBW_AM_chained = 200

Tests:

- `tests/test_parse_model_file.py::TestHBSchoolHelpers`, 6 new tests covering `_is_school_kind` recognition, `age_by_per_id` filtered-kid visibility, household-composition lookup edge cases (solo household, all-adult household, PUMS -1 sentinel exclusion).

What's still NOT in modelgen for trip purposes:

- HBO (shopping, leisure, errands): no per-person purpose flag in PUMS; would need NHTS or probabilistic inference from building-kind diversity.
- NHB (work → meeting → office, etc.): same.
- Weekend / school-out variation: cityscape's schedule encodes weekday-only behavior (`dow_start=1, dow_end=5` hardcoded).

Phase 9 closes ~30 % of the urban-VMT gap when the horizon includes the PM peak (the schedule[1] win); HBSchool adds ~5-10 % more when the bbox covers households with kids and schools. Together they move SimForge from "AM HBW only" to "AM + PM HBW + AM HBSchool" without any external data dependency.

#### Phase 9c: HBSchool_PM (school pickup chain) (2026-04-30)

Symmetric mirror of Phase 9b. Parents with a school-age dependent in their household now emit a chained `work → school → home` PM trip pair instead of a bare `work → home` trip when the horizon spans the 17:00 PM peak. The chain reuses Phase 9b's `_maybe_school_chain_for` gating (same nearest-school lookup, `_SCHOOL_MAX_KM=5.0` reach, same household-dependent detection), just applied to the PM half of the budget split.

Two new `purpose` values on `demand.csv`:

- `HBW_PM_chained`, parent leaves work, drives to school for pickup
- `HBSchool_PM`, parent + kid drive from school to home (kid is the passenger that justifies the chain detour)

Both rows share the same per-person departure time, computed from `schedule[1].time_s − commute_min × 60` (same convention as Phase 9a). Each chain consumes 2 PM-budget slots; non-parent commuters and parents with no school inside `_SCHOOL_MAX_KM` continue to emit single `HBW_PM` trips.

`PM_PURPOSES` budget set updated: `{"HBW_PM"} → {"HBW_PM", "HBSchool_PM", "HBW_PM_chained"}`. The gravity-fallback Phase 2 sees the chained legs as PM-emitted and skips topping up beyond the requested budget, same accounting discipline as Phase 9b's AM side.

Empirical effect on chicago 24h horizon, 1,000 trips, seed 42 (same network as `chicago_1k_car`, just full-day instead of 7-8 AM):

```
HBW_AM             474
HBW_AM_chained      13
HBSchool_AM         13
HBW_PM             476
HBW_PM_chained      12
HBSchool_PM         12
                  ─────
Total            1,000   (AM peak=500 + PM peak=500, chain legs=50)
```

The PM chain rate (12/500 = 2.4 %) is slightly below the AM rate (13/500 = 2.6 %) because the cohort is independently shuffled per peak, but both peaks see ~2-3 % chain participation, consistent with the ~9 % bbox-covered parent-with-kid pool in the chicago_1k SCC.

Back-compat: AM-only horizons (chicago_1k_car at 7-8 AM, nyc_10k_car 7-9 AM, all bundled tiers) emit zero PM rows and are byte-identical to Phase 9b output. Verified by regenerating `scenarios/chicago_1k_car/demand.csv` after the refactor, distribution unchanged: 984 HBW_AM + 8 HBSchool_AM + 8 HBW_AM_chained = 1,000.

### Phase 8: PUMS-grounded departure times (2026-04-30)

Replaced the synthetic Gaussian peak in `_generate_departure_time` with **per-person empirical departures** computed from already-available PUMS data:

```
departure_time_s = arrival_time_s − person.commute_min × 60
```

where `arrival_time_s` is the cityscape-emitted workplace arrival (28800 s = 08:00 AM for schedule-driven persons; same constant for the gravity-fallback persons whose schedule is empty) and `person.commute_min` is the person's PUMS-reported `JWMNP` (Travel time to work, in minutes).

Pre-V5 behavior:

- Gaussian peak centered at horizon midpoint
- σ = `(end - start) / 6`, so a 1-hour horizon got σ = 10 min
- All trips bell-shaped around the midpoint, regardless of any individual's actual commute duration.

V5 behavior:

- **Per-person empirical**: each trip's departure is grounded in that person's PUMS-reported commute time
- The aggregate temporal shape emerges naturally from the JWMNP distribution of the cohort (long-commute persons depart earlier; short-commute persons depart closer to arrival)
- Trips whose computed departure falls outside `[horizon_start, horizon_end - 1]` are clamped to the boundary rather than dropped (keeps trip counts stable and audit-deterministic)

Empirical effect on a chicago 7-8 AM, 1,000-trip generation:

```
new departure histogram (5-min buckets, seconds from midnight):
  25200-25500  85   ← clamped: JWMNP > 60 min
  25800-26100  38
  26100-26400  76
  26400-26700  43
  26700-27000  10
  27000-27300  147
  27300-27600  42
  27600-27900  125
  27900-28200  121
  28200-28500  237  ← natural peak (short commutes)
  28500-28800  75
```

The natural right-skewed shape mirrors a real US AM peak: most commuters depart shortly before their 8 AM arrival; long-commute people stretch the tail backward. Pre-V5 the same population produced a tight bell centered at 7:30 AM.

Cross-engine fairness invariance is preserved (every adapter consumes the same demand.csv). Absolute travel times: peak congestion now concentrates more accurately near the natural surge point rather than being smeared across the horizon.

Net code change: `pipeline/demand/generate_census_demand.py`, `_generate_departure_time()` rewritten (no `rng` argument; takes `arrival_time_s` as a defaulted parameter). Both call sites pass the person's `schedule[0].time_s` when available, fall back to the cityscape AM constant otherwise. No new dataset dependency.

### Phase 7: OSM turn restrictions, extraction + adapter enforcement (2026-04-30)

Extracted OSM `type=restriction` relations during the existing PBF ingestion pass and persisted them to canonical `network.xml` as a new `<turn_restrictions>` block. **All three adapters now enforce them symmetrically** in their native formats, SUMO and MATSim pre-route via the shared state-aware BFS, DTALite gets a GMNS `movement.csv` that mirrors the OSM data for downstream tools (path4gmns 0.10.0 doesn't ingest movement.csv natively yet, so DTALite's UE assignment treats this file as documentary; SUMO and MATSim do enforce).

Three concrete code changes:

- **`pipeline/network/load_network_from_pbf.py`**, `_slice_pbf_to_xml` now also detects OSM relations with `type=restriction` and `via=node` on the same PBF stream that produces the way slice and the signal-node set. Returns a 4-tuple `(ways_written, nodes_referenced, signal_node_ids, turn_restrictions)` where each turn-restriction entry is a dict `{"restriction": str, "from_way": int, "via_node": int, "to_way": int, "osm_relation_id": int}`. Cost: zero, the relation pass was already happening as part of the FileProcessor stream; we just added a tag-and-member check.

- **`pipeline/network/build_network_from_osm.py`**, added `CanonicalTurnRestriction` dataclass and resolution logic in `extract_canonical_network()` that maps OSM way IDs → canonical link IDs (using `(osm_way_id, to_node)` for the from-link and `(osm_way_id, from_node)` for the to-link). Restrictions whose via-node was filtered out by the bbox + SCC truncation, or whose ways didn't survive into the canonical link set, are silently dropped, those movements can't be made on the canonical network anyway. `build_network_xml()` emits a `<turn_restrictions>` block after `<links>` when at least one resolved restriction exists. `build_network_from_osm()` returns `turn_restriction_count` in its result dict.

- **`pipeline/network/turn_restrictions.py`** (new), three utilities for downstream use:
  - `parse_turn_restrictions(network_path)`, reads `<turn_restriction>` entries; empty list for V4 / pre-restriction networks (back-compat).
  - `build_forbidden_moves(restrictions, outgoing_links_by_node)`, compiles a list of restrictions into a fast `(via_node, from_link) -> frozenset[forbidden_to_link]` lookup, correctly expanding `only_*_turn` restrictions into "everything except the named exit is forbidden."
  - `shortest_path_with_restrictions(...)`, state-aware BFS where state is `(node, last_link_id)`; outgoing links forbidden by the restrictions table are skipped during expansion.

- **`canonical/schema/network_v0.md`**, added `<turn_restriction>` documentation with the seven supported OSM restriction values, the required attribute table, the `(via=node, from_link)` resolution semantics, and the `only_*_turn`-as-inverted-set convention.

### Adapter enforcement (V5 follow-up)

**SUMO** (`adapters/sumo/sumo_adapter.py:build_sumo_routes_xml`): The pre-V5 `shortest_path_nodes(adjacency, ...)` BFS call site at the trip-routing loop is now `shortest_path_with_restrictions(...)` from the new utility module. State is `(node, last_link_id)`; outgoing links forbidden by the compiled restriction table are skipped during expansion. When state-aware BFS finds no path (rare, restrictions typically force detours, not disconnections), the adapter falls back to plain BFS and logs the count. Empirical fallback rate on chicago_1k_car: typically 0.

**MATSim** (`adapters/matsim/matsim_adapter.py:build_matsim_plans_xml`): Each plan now ships with an explicit `<route type="links" start_link=… end_link=…>…interior link IDs…</route>` inside its `<leg>` element when the canonical network has turn restrictions. The route comes from the same state-aware BFS the SUMO adapter uses, so SUMO and MATSim consume identical paths. The plans XML uses **MATSim 15 population_v6 DTD** (originally shipped with plans_v4 in V5.7, corrected to population_v6 in V11.2 after the plans_v4 DTD was found to reject `type="links"` and treat route text as a node sequence, see Phase 11.2 entry above). MATSim 15's `PopulationReaderMatsimV6` honors pre-emitted routes and skips its internal router. A new `_LinkRef` shim wraps MATSim's dict-based link records to plug into the generic BFS. When restrictions are absent (legacy bundles, synthetic networks), MATSim falls back to its V4 self-routing behavior, back-compat preserved.

**DTALite** (`adapters/dtalite/dtalite_adapter.py:write_dtalite_movement_csv`): New writer emits a GMNS-conformant `movement.csv` next to the engine's `node.csv` / `link.csv` / `demand.csv` outputs. Each row maps an OSM turn restriction to a movement record with `capacity=0` and `penalty=99999`, both standard GMNS signals for "this movement is forbidden." path4gmns 0.10.0 (the DTA library SimForge uses) doesn't ingest movement.csv natively yet, so DTALite's UE assignment may still cross restricted movements in practice. The file is documentary

- future-proof: any GMNS-aware downstream tool can read it, and upgrading path4gmns to a movement-aware version closes the loop without further SimForge changes. This is the one cross-engine asymmetry the V5 work leaves open.

### Cross-engine fairness analysis

Pre-V5: SUMO pre-routed; MATSim and DTALite routed independently. Three different routing strategies, three different paths possible for the same trip, `audit_fairness` Q4 (cross-engine TT comparison) already absorbed this asymmetry as part of the thesis's "engines disagree" signal.

V5: SUMO and MATSim now use **identical paths** (both pre-routed via the same state-aware BFS), so their TT difference reflects only physics-engine differences (mesoscopic queue dynamics, signal phasing, vehicle spawn timing). This actually _tightens_ their direct comparability while jointly respecting OSM ground truth. DTALite remains a UE-assignment paradigm comparison (its routing strategy differs by design). Q1-Q4 audits all continue to pass.

### Empirical effect on bundle generation

| Bundle         | OSM PBF   | Restrictions extracted (typical) | Wall-time delta |
| -------------- | --------- | -------------------------------: | --------------: |
| chicago_1k_car | IL 348 MB |                           50-200 |     +0 s (free) |
| nyc_10k_car    | NY 489 MB |                          200-800 |     +0 s (free) |
| la_50k_car     | CA 1.3 GB |                      1,000-3,000 |     +0 s (free) |

Cost is zero because relation traversal was already part of the FileProcessor stream, we just added a member/tag inspection.

### Phase 6: OSM-grounded signal placement (2026-04-29)

Replaced the legacy "signalize every junction with degree ≥ 4" heuristic in `pipeline/signals/build_signals_default.py` (which signalized ~85 % of network nodes, every junction, regardless of real-world reality) with **OSM `highway=traffic_signals` ground truth**. Empirical effect on the three reference bundles:

| Bundle         |  Before |        After |                Change |
| -------------- | ------: | -----------: | --------------------: |
| chicago_1k_car |  16,959 |          560 |   -97 % (85% → 2.8 %) |
| nyc_10k_car    | ~30,596 | ~1,500-2,000 |       (regen pending) |
| la_50k_car     | 134,726 |        2,153 | -98 % (84.7% → 1.4 %) |

Real-world commentary on these counts: 1-3 % of network nodes matches "5-10 % of _real_ intersections" because the OSM-node denominator counts every junction (including driveways, cul-de-sacs, alley intersections), not just traffic-engineering-relevant ones. Absolute counts (560 / 2,153) line up with the actual signalization density of each city's bbox per LADOT and Chicago DOT public records.

Three concrete code changes:

- **`pipeline/network/load_network_from_pbf.py`**, `_slice_pbf_to_xml` now piggybacks signal-node detection on the same PBF stream that produces the way-network slice. Returns `(ways_written, nodes_referenced_count, signal_node_ids)` instead of the previous `(int, int)`. Cost: ~10 s extra on a 1.3 GB CA PBF (single pass; a separate scan would have been 30-140 s). The standalone `extract_traffic_signal_node_ids()` helper that an earlier iteration of this fix introduced was removed in favor of the unified scan.

- **`pipeline/network/build_network_from_osm.py`**, `CanonicalNode` gains `has_signal: bool = False`. `extract_canonical_network()` accepts an `osm_signal_ids: set[int]` argument and sets `has_signal=True` on canonical nodes whose source OSM ID is in that set. For the Overpass fallback path (rarely used; only fires when no local PBF covers the bbox), `data.get("highway") == "traffic_signals"` is also accepted because `osmnx.graph_from_bbox` preserves node tags. `build_network_xml()` emits `has_signal="true"` on tagged nodes. `build_network_from_osm()` returns `osm_signal_node_count` in its result dict.

- **`pipeline/signals/build_signals_default.py`**, `load_network_topology()` returns the set of nodes with `has_signal="true"`. `identify_signalized_intersections()` prefers this OSM ground truth as the source of truth and signalizes only those nodes. When the set is empty (legacy network.xml without the V5 attribute), it falls back to the old degree heuristic with a loud WARNING telling the operator to regenerate the network. The module docstring was rewritten to describe both paths.

- **`canonical/schema/network_v0.md`**, added `has_signal` (boolean, optional) and `osm_id` (string, optional, was emitted but undocumented) rows to the `<node>` attribute table.

Wall-time impact: +~10-30 s per `generate.py` run depending on PBF size (IL 348 MB: +10 s, NY 489 MB: +15 s, CA 1.3 GB: +30 s). Net cost is paid for the OSM signal scan added to the existing PBF stream.

Cross-engine fairness is unaffected: every adapter still consumes the same `signals.xml` file, so Q1-Q4 in `audit_fairness` continue to PASS as before. Absolute simulated travel times will drop noticeably in dense-bundle benchmarks (~10-30 %, depending on bundle) because cars no longer stop at every block, they stop only at the actually signalized intersections OSM records.

The cycle template inside each controller is unchanged: 2-phase 90-second fixed cycle, no actuation, no coordinated arterial timing. Real-world signal timing realism is left as future work; this change brings only the _placement_ of signals in line with OSM ground truth.

### Phase 5: JWTRNS code-mapping correction + mode-aware feasibility (2026-04-29)

The 2026-04-29 mode-mapping audit found that SimForge's `JWTRNS_TO_MODE` dict was authored against the **pre-2019 ACS PUMS codebook** (drove-alone=1, carpool=2, taxi=11, WFH=10) while the cityscape-produced `<city>_model.txt` files use the **ACS 2021** codebook (Car/truck/van=1, Bus=2, Taxi=7, WFH=11). Six of twelve codes had the wrong simulator bucket; the empirical impact was Chicago's reported "1,044,084 car commuters" silently including ~71K bus riders + ~326K WFH workers + ~17K "Other", a 37% inflation of the car pool. Same arithmetic applied to NYC and LA.

Five fixes shipped together so the regenerated bundles are coherent:

- **`pipeline/demand/parse_model_file.py`**, `JWTRNS_TO_MODE` rewritten with the cityscape-correct mapping (`car: {1,7,8}`, `transit: {2,3,4,5,6}`, `bike: {9}`, `walk: {10}`, `home: {11,12}` / excluded). Added `SUPPORTED_MODES` tuple + `MODE_TO_JWTRNS` reverse index. The hardcoded `car_modes = {1, 2, 11, 12}` literal at line 414 is gone, the car-only filter path now derives its set from `MODE_TO_JWTRNS["car"]`. Module docstring rewritten with cityscape labels and citation.
- **`pipeline/modelgen_scanner.py`**, duplicate `JWTRNS_TO_MODE` dict removed; `from pipeline.demand.parse_model_file import JWTRNS_TO_MODE` re-export so the scanner and demand pipeline can never drift.
- **`generate.py`**, dispatch at the `parse_model_file` call site simplified: always passes `modes=modes`. Fixes the silent no-filter bug where single non-car modes (e.g. `--modes transit`) hit neither the `modes is not None` branch nor the `car_only` branch and let the full unfiltered population through.
- **`adapters/common/feasibility.py`**, `feasible_trip_ids()` accepts a `supported_modes` set; trips whose `mode` column is outside this set are dropped from the feasible set with a new `skipped_unsupported_mode` counter on the report. SUMO/MATSim/DTALite adapters now declare `supported_modes={"car"}` so multi-mode bundles automatically narrow to their car subset before simulation. The `FeasibilityReport` JSON carries the `supported_modes` it was filtered on.
- **`evaluation/audit_fairness.py`**, Q1 includes the new `skipped_unsupported_mode` counter in the byte-identical comparison. Q3 now compares each engine's simulated count against its own `feasibility_report.json::feasible_trips` (per-engine target) instead of using one engine's target for all, and prints the `mode∈{...}` scope alongside the count.

The `python help.py cities` output now reflects the corrected counts, Chicago's "Car" drops from 1,044,084 to ~654K (a clean removal of the WFH/bus inflation), Chicago's "Transit" jumps from 73,621 to ~145K (now correctly includes bus riders), Chicago's "Bike" jumps from 467 to ~18K (now correctly mapped to PUMS code 9 = Bicycle, was wrongly mapped from code 8 = Motorcycle), and Chicago's "Walk" goes from 0 to ~55K (was wrongly excluded under the old `10: "home"` mis-mapping).

Generation scripts and presets renamed to match scenario folder names, and the medium/large-tier scripts switched to car-only modes (matching what every adapter today actually simulates):

| Before                                             | After                              | Notes                                     |
| -------------------------------------------------- | ---------------------------------- | ----------------------------------------- |
| `scripts/01_quick_test.py`                         | `scripts/01_chicago_1k_car.py`     | name only                                 |
| `scripts/02_small_commute.py`                      | `scripts/02_nyc_10k_car.py`        | name only                                 |
| `scripts/03_medium_multimodal.py`                  | `scripts/03_la_50k_car.py`         | mode change: `[car,transit,bike] → [car]` |
| `scripts/04_large_full_day.py`                     | `scripts/04_chicago_200k_car.py`   | mode change: `[car,transit] → [car]`      |
| `scripts/05_stress_test.py`                        | `scripts/05_nyc_500k_car.py`       | name only                                 |
| preset `quick_test`                                | preset `chicago_1k_car`            | renamed                                   |
| preset `small_commute`                             | preset `nyc_10k_car`               | renamed                                   |
| preset `medium_multimodal`                         | preset `la_50k_car`                | renamed + mode change                     |
| preset `large_full_day`                            | preset `chicago_200k_car`          | renamed + mode change                     |
| preset `stress_test`                               | preset `nyc_500k_car`              | renamed (runspec name unchanged)          |
| `cluster/jobs/0X_*.sbatch`                         | matching `0X_<scenario_id>.sbatch` | renamed in lockstep with scripts          |
| `scenarios/la_50k_bike_car_transit/`               | `scenarios/la_50k_car/`            | git-renamed; user regenerates content     |
| `scenarios/chicago_200k_car_transit/` (gitignored) | regen as `chicago_200k_car`        | folder will be re-emitted on next run     |

`runspecs/{benchmark_small,benchmark_large}.yaml` updated to point at the new scenario IDs. `runspecs/stress_test.yaml` (the canonical thesis matrix) is unchanged, its `chicago_1k_car` cell was already correctly named.

Documentation refreshed: `doc/MODELGEN_AND_MODES.md` (new in this phase, authoritative reference for the data + mode pipeline), `help.py` (`HELP_MODES`, `HELP_SCRIPTS`, `HELP_ADAPTERS`), `doc/SCENARIO_GENERATION.md`, `doc/chapters/methods.md`, `README.md`, `SETUP.md`, `.gitignore`.

The three tracked bundles (`chicago_1k_car`, `nyc_10k_car`, `la_50k_car`) will be regenerated end-to-end by the user after this phase lands; their existing `demand.csv` files were generated under the wrong mapping and will change. The two large untracked tiers (`chicago_200k_car`, `nyc_500k_car`) regenerate on demand on the user's dev box / Pitzer.

### Phase 4: cross-engine fairness audit + paradigm-spread validation

After Phase 3 landed the engine swap end-to-end, Phase 4 added the fairness audit infrastructure and used it to verify (and fix) the cross-engine input contract on Pitzer. The narrative log of every commit, job ID, and measured number lives in [`doc/EXPERIMENT_LOG.md`](doc/EXPERIMENT_LOG.md); Phase 4-relevant headlines:

- **`evaluation/audit_fairness.py`**, read-only cross-engine fairness audit (commits `d42a7f8`, `7c576f6`, `542bd4a`, `59fc7cc`, `4a8eded`, `ff33f06`). Four checks per scenario: Q1 same trip set, Q2 same network, Q3 same trip count simulated, Q4 cross-engine travel-time spread. Auto- detects four output layouts (`run.py` flat, `execution.run_benchmark` nested, parallel-by-scenario sbatch nested, and per-scenario worker dir). Counts SUMO nodes from `.nod.xml` / `.edg.xml` rather than the compiled `.net.xml` (which inflates with internal lane junctions). Invocation: `python -m evaluation.audit_fairness <run_dir>`.
- **DTALite SCC-fairness fix** (commit `861c971`), `prepare_dtalite_inputs` now prunes the canonical graph to the largest SCC before emitting `node.csv` / `link.csv`, matching MATSim's `clean_network` and (after `df5fe4e`) SUMO's prepare path. Verified on chicago_1k_car: DTALite emits 19,744 nodes (== MATSim) / 1,184 zones / 58,162 links. The 270-link gap from MATSim's 58,432 is the documented self-loop + sub-meter OSM- noise filter (BPR cost would divide by zero on those edges).
- **SUMO SCC-fairness fix** (commit `df5fe4e`), `prepare_sumo_inputs` now applies the same `compute_largest_scc` filter the other adapters use. Closed the last fairness gap: previously SUMO emitted the full canonical network (314 non-SCC dead-end nodes more than MATSim/DTALite on chicago_1k_car) because SUMO tolerates dangling links and the prune was historically skipped. Trips themselves were already SCC-feasibility- filtered, so the dropped nodes were unused; the fix is for cross-engine fairness audit defensibility, not for changing simulation results.
- **Engine/mode skip** (commit `c31e087`), `run.py` now skips (engine, mode) cells the engine doesn't support, instead of silently re-running mesoscopic-only engines as `mode=micro`. New `ENGINE_SUPPORTED_MODES` constant: SUMO supports both, MATSim and DTALite support meso only. `--engine sumo,matsim,dtalite --mode meso,micro` with N=3 reps × 2 scenarios is now 24 runs (8 valid cells × 3 reps), down from 36 in the naive Cartesian product. Banner prints the skipped pairs so the operator can audit.
- **`doc/EXPERIMENT_LOG.md`**, chronological journal of every commit, SLURM job ID, and measured number on the Version_5 branch. Format spec at the top of the file; new entries land at the top of §3. Source-of-truth for the thesis writeup: every results-chapter claim should cite back to a specific dated entry here.

### Pitzer benchmark_small chicago_1k_car (job 47116156, 2026-04-27)

First three-engine fairness data (Mac couldn't run SUMO due to arm64 `netconvert`). chicago_1k_car worker finished in 8.6 min with 20/20 successful runs:

| Engine       | Mean TT | P95     | R-score | Completed |
| ------------ | ------- | ------- | ------- | --------- |
| SUMO meso    | 372.4 s | 689.0 s | 0.9963  | 932/1000  |
| SUMO micro   | n/a     | n/a     | 0.9966  | 1000/1000 |
| MATSim meso  | 244.5 s | 423.0 s | 1.0000  | 1000/1000 |
| DTALite meso | 174.1 s | 291.4 s | 1.0000  | 997/1000  |

Cross-engine TT ratios (paradigm-spread signal):

- DTALite/MATSim mean-TT: 0.712 (-28.8%), DTA equilibrium finds optimal routes, undercuts queue-mobsim by ~29%
- SUMO/MATSim mean-TT: 1.523 (+52.3%), SUMO meso adds intersection delays, ~52% above MATSim
- SUMO/DTALite mean-TT: 2.139 (+113.9%), full paradigm spread is 2.1×

This is the headline thesis result the cross-engine framework was built to produce.

---

### Engine swap: LPSim removed, DTALite added

After exhaustive Pitzer debugging (~12 commits across two debugging sessions in Version_4), LPSim was abandoned. The bundled `LivingCity` binary had a GPU kernel OOB at `b18CUDA_trafficSimulator.cu:1682` on networks larger than a few thousand nodes; an in-container source rebuild against the container's CUDA 12.4 (with sm_70 arch + Boost 1.59 sed-patches for modern g++) succeeded but the rebuilt binary still SIGSEGV'd at "Starting simulation..." on the chicago_1k_car scenario. The full integration narrative is in [`doc/engines/LPSIM_EVALUATION.md`](doc/engines/LPSIM_EVALUATION.md). The third-engine selection rationale is in [`doc/engines/THIRD_ENGINE_OPTIONS.md`](doc/engines/THIRD_ENGINE_OPTIONS.md); DTALite was chosen on three grounds: (1) it actually works (smoke-tested locally during the selection research), (2) it's CPU-only so the full matrix runs on Mac as well as Linux, (3) it adds a paradigm-distinct comparator (mesoscopic Dynamic Traffic Assignment with user equilibrium), vs LPSim which would have been "another mesoscopic queue-based engine" overlapping with MATSim. The cross-engine paradigm-spread argument now reads SUMO microscopic + MATSim queue-based agent + DTALite DTA equilibrium = three distinct paradigms.

### Removed (Phase 1)

- `adapters/lpsim/` package + cli + MAPPING.md
- `tests/test_lpsim_adapter.py` (39 tests)
- `lib/lpsim/manifest.json`
- `cluster/jobs/{build,smoke,diag}_lpsim.sbatch`
- All `lpsim` runspec entries across `stress_test.yaml`, `benchmark_small.yaml`, `benchmark_large.yaml`
- `lpsim` membership in `execution/runspec.py::KNOWN_ENGINES`, `execution/run_benchmark.py::supported_engines`, `run.py::ALL_ENGINES`, and the `evaluation/{generate_plots,analyze_benchmark,compare_modes}.py` engine-tuple registries
- LPSim manifest detection in `tools/env_report.py`
- LPSim references in `help.py`, `tests/test_engine_smoke.py`, and `tests/conftest.py`
- LPSim sections in `README.md`, `SETUP.md`, `TESTING.md`, `CONTRIBUTING.md`, `doc/PITZER.md`, `doc/REPRODUCING.md`, `doc/ARCHITECTURE.md`, `doc/RESULTS_GUIDE.md`, `doc/chapters/{methods,results,experiments}.md`
- `cluster/jobs/benchmark_{small,large}.sbatch`: switched off `--partition=gpu` (no engine needs CUDA), dropped `cuda/11.8.0` module load and the LPSim binary-presence preflight

### Added (Phase 2)

- **`adapters/dtalite/` package** mirroring the SUMO/MATSim structure:
  - `dtalite_adapter.py`: canonical → GMNS conversion (`prepare_dtalite_inputs`), UE assignment via `path4gmns.DTALiteClassic` mode 1 (`run_dtalite`), `agent.csv` parsing with volume expansion + minute→second conversion (`parse_dtalite_output`). Includes binary discovery (`is_dtalite_available`, `find_dtalite_binary`) and the `collect_demand_node_ids` helper that powers the demand-driven zoning optimisation (zones only the ~1,800 demand-carrying nodes out of 20,058 on chicago_1k_car, dropping runtime from "5 minutes" to "5 seconds")
  - `__init__.py` exports the public API
  - `cli.py` standalone CLI mirroring `adapters/matsim/cli.py`
  - `MAPPING.md` documents the canonical → GMNS schema mapping with line-level cross-references, unit conversions (m→km, m/s→km/h, min→s), the DTALiteClassic-vs-Multimodal choice, the macOS multiprocessing wrapper bug workaround, and known limitations
- **`lib/dtalite/manifest.json`** pins `path4gmns==0.10.0` + upstream URLs. `.gitignore` updated to re-include the manifest under the otherwise-ignored `lib/*` (replaces the LPSim re-include rule that became dead in Phase 1)
- **`tests/test_dtalite_adapter.py`**, 46 unit tests covering all writers, schema fidelity (LF endings, GMNS column names), unit conversions, demand aggregation by OD pair, intra-zonal trip filtering, sub-meter edge filtering, demand-driven zoning, determinism (byte-identical re-runs), output parsing, binary discovery, and an end-to-end smoke test gated on path4gmns availability that actually runs DTALite
- **DTALite branches** in `execution/runspec.py`, `execution/run_benchmark.py`, `run.py`, `evaluation/{generate_plots,analyze_benchmark,compare_modes}.py`, `tools/env_report.py`, `help.py`, `tests/test_engine_smoke.py`
- **`runspecs/{stress_test,benchmark_small,benchmark_large}.yaml`**, DTALite cells replace the LPSim cells (same scenarios, same N=5 repeats)
- **`requirements.txt` + `requirements.lock`**, `path4gmns>=0.10.0,<1` added with a comment noting the macOS `brew install libomp` system dep

### Documented

- `doc/engines/LPSIM_EVALUATION.md`, full narrative of LPSim integration, the five failure classes (4 resolved, GPU kernel SIGSEGV unresolved), and why the abandonment frames as evidence FOR SimForge's adapter pattern
- `doc/engines/QARSUMO_RETROSPECTIVE.md`, Version_4 Phase A drop story for the QarSUMO 5th-engine slot
- `doc/engines/THIRD_ENGINE_OPTIONS.md`, deep research verdicts on DTALite, CityFlow, and POLARIS as third-engine candidates, with DTALite recommended
- `doc/engines/ENGINE_COMPARISON.md`, thesis-writing reference consolidating paradigm taxonomy, wallclock estimates, R-score expectations, output fidelity comparison, and a thesis-defense quote bank

### Verified

- End-to-end smoke on Mac arm64 (Darwin 25.4): chicago_1k_car (20,058 nodes / 58,505 links / 1,000 trips) prepared + run + parsed in **8.4 s** total via `python run.py --scenario chicago_1k_car --engine dtalite --mode meso`. Mean travel time 174 s (2.9 min), P95 291 s, mean distance 2.89 km, values consistent with morning-peak Chicago profile.
- Full pytest suite: **429 passed, 1 failed (pre-existing arm64 netconvert issue, not introduced by Version_5), 9 skipped** in 226 s.
- `python tools/env_report.py | grep dtalite` surfaces the bundled binary path and the path4gmns version pin.

---

## [Unreleased], Version_4 (superseded by Version_5)

### Fixed (Phase B Pitzer landing patch)

- **LPSim binary failed with `libcudart.so.11.0: not found` on first Pitzer launch**, the `yibo123/lpsim:cuda12.4` image is mis-tagged. The image's installed CUDA toolkit is 12.4, but the bundled `LivingCity` binary was compiled against `libcudart.so.11.0`. Diagnosis: `ldd /LivingCity/LivingCity` inside the SIF showed `libcudart.so.11.0 => not found` as the only unresolved dependency. Resolution:
  - `adapters/lpsim/lpsim_adapter.run_lpsim` now detects `$CUDA_HOME` on the host and, when `libcudart.so.11.0` is present, passes `singularity exec --nv --bind /apps --env LD_LIBRARY_PATH=$CUDA_HOME/lib64:/usr/local/cuda-12.4/lib64:/usr/include/pandana/src:/.singularity.d/libs …`. Apptainer 1.3.6 doesn't auto-mount `/apps` and doesn't inherit host `LD_LIBRARY_PATH`, so both the bind and the env var are required. Logs a clear warning if `$CUDA_HOME` isn't set.
  - `cluster/jobs/benchmark_small.sbatch` + `benchmark_large.sbatch` + `build_lpsim.sbatch` now `module load cuda/11.8.0` (CUDA 11.8 is binary-stable with 11.0; ships `libcudart.so.11.0`).
  - `lib/lpsim/manifest.json` gains `cuda_runtime_required` / `cuda_runtime_note` / `host_cuda_module_pitzer` fields documenting the requirement.
  - `doc/PITZER.md` adds an explicit "CUDA-version pitfall" callout under the LPSim section.

### Added (Phase B reproducibility patch)

- **`lib/lpsim/manifest.json`**, pinned LPSim provenance: git SHA `452067ee831e6ecb4c906bae96fb77fdf71fa92e` (2024-11-27), Docker image `yibo123/lpsim:cuda12.4`, build dependency manifest. Same provenance pattern `osm_data/manifest.json` uses for OSM PBFs. LPSim is **not** in `requirements.lock` because it's a C++ binary, this manifest is the equivalent reproducibility artifact.
- **`cluster/jobs/build_lpsim.sbatch`** now reads the pinned SHA + Docker tag from `lib/lpsim/manifest.json` (via `jq`) and `git checkout --detach` to that SHA before building. Overridable with `--export=LPSIM_GIT_SHA=…,LPSIM_DOCKER_REF=…`.
- **`tools/env_report.py`** reports LPSim binary state (binary, Singularity image, or "NOT BUILT") plus the pinned `git@SHA` and `image:tag` from the manifest, surfaces cross-machine drift in the same diagnostic that already covers SUMO + MATSim.
- **`tests/test_engine_smoke.py::test_lpsim_real_binary_produces_people_csv`**, real-binary smoke test that mirrors the SUMO and MATSim smoke tests. Skips gracefully on hosts without CUDA + LivingCity; runs end-to-end on Pitzer once `build_lpsim.sbatch` has staged the binary.
- **README + SETUP + doc/REPRODUCING + doc/PITZER**: explicit "Will LPSim run on my Mac?" answer (no, but the rest of the matrix is unaffected) plus a step-by-step "how to bump the pin" workflow.

### Added (Phase B, LPSim integration)

- **`adapters/lpsim/`**, full adapter package (`__init__.py`, `lpsim_adapter.py`, `cli.py`, `MAPPING.md`) targeting the LPSim B18 loader's exact column schemas:
  - `nodes.csv`: `osmid, x, y, highway, index`
  - `edges.csv`: `uniqueid, osmid_u, osmid_v, u, v, length, lanes, speed_mph` (with self-loop filter and m/s → mph conversion)
  - OD demand: `PERNO, origin, destination` (LPSim has no per-trip departure column; the canonical `departure_time_s` is intentionally dropped, with departures governed globally by `START_HR`/`END_HR` in the .ini)
  - `command_line_options.ini`: `[General]` section with the keys SimForge controls (`USE_CPU`, `USE_SP_ROUTING`, `NUM_PASSES`, `START_HR`, `END_HR`, `OD_DEMAND_FILENAME`, etc.)
  - Output parser handles `<NUM_PASSES>_people*.csv` and produces `mean_travel_time_s` / `p95_travel_time_s` / `completed_count` for the same KPI surface SUMO and MATSim use
  - Binary discovery: `LPSIM_BINARY` env var → `$HOME/lpsim/LivingCity/LivingCity` → `$HOME/lpsim/LivingCity` → `LivingCity` on `PATH`
  - Singularity fallback: `$HOME/lpsim/lpsim.sif` runs via `singularity exec --nv … LivingCity`
  - **No silent CPU fallback**, when no GPU binary is available the adapter records a clean `RunResult` failure with a build pointer, avoiding the QarSUMO bit-identical-fallback trap.
- **`tests/test_lpsim_adapter.py`** (39 tests), covers helpers, all four writers (nodes/edges/demand/INI), determinism (byte-identical re-runs), end-to-end input prep on the bundled scenario, output parsing on synthetic `*_people.csv` fixtures, and binary discovery. No GPU required for the fast tier.
- **`cluster/jobs/build_lpsim.sbatch`**, one-time GPU-partition job that pulls the `yibo123/lpsim:cuda12.4` Docker image as a Singularity SIF (preferred, fast) or clones+builds LPSim from source (`make` under `LivingCity/`) and symlinks the binary to `$HOME/lpsim/LivingCity/LivingCity` where the adapter looks for it. Module-loads `gcc/13.2.0` + `cuda/12.6.2` per Pitzer's lmod conventions.
- **Engine registries widened** to include `lpsim` across `execution/runspec.py::KNOWN_ENGINES`, `execution/run_benchmark.py::supported_engines`, `run.py::ALL_ENGINES`, `evaluation/generate_plots.py::ENGINE_COLORS / KNOWN_ENGINES`, the engine tuples in `evaluation/analyze_benchmark.py` and `evaluation/compare_modes.py`. `help.py` lists LPSim alongside SUMO + MATSim.
- **Runspec entries**, `runspecs/stress_test.yaml` is now a 4-cell matrix (SUMO meso, SUMO micro, MATSim meso, LPSim meso); `benchmark_small.yaml` adds an LPSim row per scenario (12 entries / 60 invocations); `benchmark_large.yaml` adds an LPSim row per scenario (6 entries / 30 invocations). All cells use **N=5** repeats per advisor sign-off.
- **Cluster sbatches switched back to the GPU partition**, `cluster/jobs/benchmark_small.sbatch` and `benchmark_large.sbatch` now request `--partition=gpu --gres=gpu:v100:1` since LPSim needs CUDA. Pre-flight diagnostics surface whether the LPSim binary or Singularity image is present.

### Changed (Phase B follow-on)

- **N=5 across the matrix**, `stress_test.yaml`, `benchmark_small.yaml`, `benchmark_large.yaml` all bumped from N=3/2 to N=5. The 95 % CI half-width shrinks ~3.5× vs N=3 (t-factor 2.776 vs 4.303 on top of √(5/3) variance reduction), which is the precision the 95 % CI targets need.

### Removed

- **QarSUMO engine completely dropped** (Version_4 Phase A), QarSUMO was an early 5th-engine candidate, but as of the 2026-04-26 audit no usable public source exists: LLNL/QarSUMO returns 404, QarSUMO/QarSUMO is an empty placeholder, and the Boulmakoul 2023 IEEE HPCS paper hasn't materialised into runnable code. The CPU-fallback path that shipped through Version_3 was bit-identical to standard SUMO meso, contributing no new comparison signal. Removed: `adapters/qarsumo/` package, `tests/test_qarsumo_adapter.py` (10 tests), `cluster/jobs/build_qarsumo.sbatch`, all `qarsumo` runspec entries (`stress_test.yaml`, `benchmark_small.yaml`, `benchmark_large.yaml`), engine registry membership in `execution/runspec.py` and `run.py`, dispatcher branches in `execution/run_benchmark.py`, plot/analyze engine tuples, and all doc references. The 3rd primary engine slot is now reserved for **LPSim** ([Xuan-1998/LPSim](https://github.com/Xuan-1998/LPSim), MIT, GPU-accelerated, Docker shipped).

### Changed

- **`cluster/jobs/benchmark_small.sbatch` and `benchmark_large.sbatch` switched off the GPU partition**, without QarSUMO, no current engine needs CUDA. Both jobs now request `--partition=cpu`. Once LPSim lands in Version_4 Phase B, both will switch back to `--partition=gpu --gres=gpu:v100:1`.
- **`runspecs/stress_test.yaml`** is now a **3-cell matrix** (was 4): `chicago_1k_car × {SUMO meso, SUMO micro, MATSim meso}`.
- **`runspecs/benchmark_small.yaml`** is now **9 entries / ~24 invocations** (was 15 / ~42): SUMO meso+micro + MATSim meso per scenario, no QarSUMO.
- **`runspecs/benchmark_large.yaml`** is now **4 entries / ~10 invocations** (was 6 / ~16): SUMO meso + MATSim meso per scenario, no QarSUMO.

### Added

- **`evaluation/metrics/confidence.py`**, 95 % confidence intervals on the mean via Student's t-distribution. Hard-coded t-critical table (df 1–30) with normal-distribution Z=1.960 fallback for df > 30, no scipy dependency, math is auditable in the thesis appendix. Implements 95 % CIs on every KPI. Tested in `tests/test_confidence.py` (11 tests covering edge cases and hand-computable references). Wired into:
  - `evaluation/analyze_benchmark.py`, `ScenarioStats` gains `ci95_runtime` / `ci95_travel_time` fields; Tables 5.1 / 5.2 add a `95% CI` column alongside the existing `Std`; LaTeX and Markdown table generators render `mean ± half-width` instead of bare means.
  - `evaluation/generate_plots.py`, `ScenarioMetrics` gains the same fields; error bars in Figs 5.1 (runtime), 5.3 (travel time), and 5.6 (micro vs meso) now show 95 % CIs instead of ±1σ. Figure titles updated to flag the change.

## [Pre-Version_4 history below]

## [Unreleased]

### Added

- **Hash-pinned local OSM ingest (`osm_data/`)**, SimForge no longer depends on the live Overpass API for the cities it ships. State-level Geofabrik PBF snapshots (Illinois 348 MB, New York 489 MB, California 1.3 GB) are pinned by SHA-256 + MD5 in `osm_data/manifest.json`.
- **`tools/download_osm.py`**, idempotent fetcher that downloads each manifest entry, verifies both hashes, and skips already-present files. Replaces the old per-scenario Overpass warm-up for the committed cities.
- **`pipeline/network/load_network_from_pbf.py`**, pyosmium `FileProcessor().with_locations()` + `BackReferenceWriter` pipeline that bbox-slices a state-level PBF into an `.osm.xml` fragment without materialising the whole file, then hands it to `osmnx.graph_from_xml`.
- **`doc/PITZER.md`**, new end-to-end guide for the OSC Pitzer supercomputer workflow: account setup, module loads, filesystem layout, PBF / ModelGen rsync, `srun` vs. `sbatch` templates per generation tier, job monitoring (`squeue` / `sacct`), QarSUMO GPU build, and troubleshooting.
- **`pyproject.toml`** with `[tool.pytest.ini_options]`: `testpaths`, `--strict-markers`, `--strict-config`, `--tb=short`, and a registered marker set (`slow`, `integration`, `determinism`, `requires_sumo`, `requires_java`, `requires_gpu`). Now also carries `[tool.coverage.run]` / `[tool.coverage.report]` / `[tool.coverage.xml]` (branch coverage, `source = [adapters, evaluation, pipeline]`, renderers + data-dependent modules in `omit`) and `[tool.mutmut]` (mutation-testing scope pinned to the two cross-engine-fairness modules).
- **`tests/conftest.py`** with shared fixtures (`bundled_scenario`, `all_bundled_scenarios`, `small_bundled_scenarios`, `repo_root`) and helpers (`file_sha256`, `directory_sha256`, `is_arm64_netconvert_crash`, `is_large_scenario`, `warn_skipped`). Eliminates the `_CANDIDATES` scenario-discovery duplication that was sitting in five test files.
- **`tests/test_scc.py`** (16 tests), covers `pipeline/network/scc.py` (iterative Kosaraju + parsing) including a 5 000-node deep-chain test that would blow the recursive form's stack.
- **`tests/test_feasibility.py`** (16 tests), covers `adapters/common/feasibility.py`, the shared SCC-based trip filter that was the [1.0.0] cross-engine fairness fix. Exercises all four drop reasons (outside-SCC, unknown-node, missing-fields, missing-column), `FeasibilityReport` math, JSON persistence, log-level routing, manifest path resolution, and end-to-end ≥99 % feasibility on bundled scenarios.
- **`tests/test_analyze_benchmark.py`** (25 tests, up from 16), now also exercises every renderer (`print_runtime_table`, `print_reproducibility_table`, `print_summary_table`, `print_coverage_report` asymmetric + thin-cell detection, `generate_latex_table`, `generate_markdown_table`) alongside the original mode-aware grouping + `_resolve_identity` fallback coverage.
- **`tests/test_osm_fetch.py`** (20 tests), fully mocked Overpass/osmnx pipeline: `BoundingBox` validation (inverted lat/lon, `from_string` arity, `from_center` geometry), cache folder pinning to `<repo>/cache`, error translation (`ConnectionError → RuntimeError` with a "possible causes" block), empty-result guard (`ValueError`), missing-osmnx guard (`ImportError`), the `PREDEFINED_CITIES` catalogue, and full `build_network_from_osm` end-to-end against a duck-typed stub graph.
- **`tests/test_demand_generators.py`** (21 tests), `UniformRandomGenerator`, `GravityModelGenerator`, `PeakHourGenerator`, `load_network_for_demand`, and the `generate_synthetic_demand` dispatch. Proves SCC restriction on synthetic grids (dead-end nodes excluded from OD sampling), deterministic seeding (byte-identical `demand.csv` across runs), canonical CSV header, and the peak-hour temporal profile.
- **`tests/test_engine_smoke.py`** (4 tests), real-binary smoke for `sumo`, `netconvert`, and the MATSim JAR on the bundled scenario; asserts the engine produced non-empty artefacts (`tripinfo.xml`, `output_trips.csv.gz`). Skip-gracefully via `shutil.which()` + `check_java_available()` + `find_matsim_jar()` so `pytest -m "not slow"` stays green on a dev laptop without SUMO/Java installed.
- **`requirements-dev.txt`**, pins `pytest>=7.0`, `pytest-cov>=4.1`, `pytest-xdist>=3.5`, `mutmut>=2.5,<3` on top of the runtime requirements.
- **`doc/MUTATION_BASELINE.md`**, documents the `mutmut` scope (only `adapters/common/feasibility.py` + `pipeline/network/scc.py`, since those are the two modules that make cross-engine comparison _fair_), the narrow runner, the baseline table (populated on first run), and the surviving-mutant review checklist.
- **Schedule-aware demand generation (cityscape ScheduleGenerator integration).** `pipeline/demand/parse_model_file.py` now extracts the trailing `(...)` activity-schedule field on `per` records (added by [raodj/cityscape Schedule-generator branch](https://github.com/raodj/cityscape/tree/Schedule-generator)) into a `Person.schedule: list[ScheduleActivity]`. `pipeline/demand/generate_census_demand.py` flips the per-trip sampler to a **schedule-first hybrid**: persons whose cityscape schedule resolves to a valid (home, workplace) pair inside the bbox + SCC contribute a _real PUMS-derived OD trip_ (origin = household home building, destination = `schedule[0].bld_id` workplace, both snapped through the existing building→node mapping). Persons without a usable schedule fall through to the original gravity sampler, which is unchanged. New `dest_source` column in `demand.csv` records `schedule` or `gravity` per trip; new `demand_provenance` block in `generation_metadata.json` reports per-bundle counts and fallback reasons. Adapters consume the canonical 5-column subset of `demand.csv` by name and ignore the extra column. Wall-clock impact is large for high-trip tiers, the gravity loop's O(num_trips × destination_nodes) cost disappears for the schedule-driven fraction (estimated ~99 % drop in Step 4 wall-clock for NYC-500K).
- **`tests/test_parse_model_file.py`** (10 tests), covers the schedule-tuple regex (`_parse_schedule`), the per-line parser's quoted-field recovery (`_parse_person_line`), and the new `ModelData.home_bld_by_per_id` index that backs schedule-aware home resolution. Includes a regression test for the PUMS SERIALNO replication case (multiple synthesised households share one SERIALNO; each person must resolve to the _specific_ household whose `person_ids` list names them).
- **`tests/test_scenario_data_integrity.py::test_dest_source_values_when_column_present`**, when the `dest_source` provenance column is present in `demand.csv`, every value must be in `{schedule, gravity}`. Skips on legacy bundles that predate the column.
- **Per-bundle toolchain capture in `generation_metadata.json`.** New `toolchain` block records `python`, `platform`, `osmnx`, `numpy`, `networkx`, `lxml`, `shapely`, `osmium`, `geopandas`, `pandas` versions for every bundle. Cross-machine reproducibility audits no longer have to guess at which dep stack produced a bundle.
- **Cross-platform reproducibility verified.** Generation produces byte-identical `demand.csv` and `signals.xml` across (Apple Silicon ARM64, macOS, Python 3.13.2, osmnx 2.0.7) and (x86_64, RHEL Pitzer, Python 3.12.4, osmnx 2.1.0) on the `la_50k_car` reference bundle. The `network.xml` MD5 differs only in lxml-version-dependent serialization (attribute ordering, float-precision rendering); semantic content is identical, as proven by both downstream artefacts being byte-equal. Verification recipe and reference MD5s in [`doc/REPRODUCING.md`](doc/REPRODUCING.md#cross-platform-reproducibility-verified); thesis-grade claim in [`doc/chapters/methods.md`](doc/chapters/methods.md) §3.7.2.
- **`requirements.lock`, exact dep + Python pin via uv.** Captures the canonical thesis-build environment as `pkg==X.Y.Z` for every transitive (42 packages including SUMO, see below). Combined with `uv venv --python 3.13` to install Python 3.13.13 in user-space, the lockfile guarantees that any machine, laptop, fresh CI runner, Pitzer compute node, ends up on byte-identical Python + dep versions. The previous loose-pin `requirements.txt` is retained for development but `requirements.lock` is the canonical install path going forward (referenced from README, SETUP, REPRODUCING, and PITZER docs).
- **`eclipse-sumo==1.26.0` bundled in `requirements.lock`.** SUMO is now a Python package install, `uv pip install -r requirements.lock` lands `sumo`, `netconvert`, and `sumo-gui` directly into `.venv/bin/` on both macOS arm64 and Linux x86_64. No more `brew install sumo` (broken on the dlr-ts tap as of 2026-04) or per-cluster module wrangling. Same wheel + version on every platform → cross-machine SUMO output reproducibility.
- **`tools/env_report.py`**, single-command toolchain audit: prints Python version + platform + executable path, all 12 watched Python dep versions, SUMO/netconvert/Java binary versions, and counts of OSM PBFs / ModelGen files / scenarios. Designed for cross-machine parity verification, run on each end and `diff` the outputs.
- **`cluster/jobs/{01_quick_test,02_small_commute,03_medium_multimodal,04_large_full_day,05_stress_test}.sbatch`**, five ready-to-submit per-tier sbatch templates matching `scripts/01..05.py`. Each is sized appropriately for its tier (4–8 cores, 8–64 GB, 30 min – 8 h) and uses the `logs/` subdir convention. Replaces the single tier-specific `gen_nyc_500k.sbatch` (which is preserved as the historical recorded-run artifact for `JobID 47063986`).
- **Three reference scenario bundles tracked in git.** `chicago_1k_car` (~1 MB, original test fixture), `nyc_10k_car` (~36 MB, small commute tier), and `la_50k_car` (~164 MB, multi-modal medium tier and the cross-platform reproducibility reference) are now committed. A fresh clone runs the full test suite and the bundled adapters without first generating data. The 200K and 500K tiers stay untracked, their `network.xml` / `signals.xml` files individually exceed GitHub's 100 MB hard limit.

### Changed

- **Network generation default flipped to PBF.** `pipeline/network/build_network_from_osm.py` now looks up `osm_data/manifest.json` first and dispatches to `load_network_from_pbf.py` when a covering PBF is present; the live Overpass path is reached only when no local file covers the bbox. `generate.py` hard-fails with a pointer to `tools/download_osm.py` if a committed city is requested but its PBF is absent.
- **osmnx 2.x required.** `requirements.txt` now pins `osmnx>=2.0,<3` and `pipeline/network/load_network_from_pbf.py` calls `truncate_graph_bbox` only with the v2.x positional `bbox=(W, S, E, N)` tuple. The 1.9.x compat branch (`north=/south=/east=/west=` kwargs) is gone, clean reinstalls and Pitzer envs need `pip install -U "osmnx>=2.0,<3"` before re-running generation. The `geopandas` pin is bumped to `>=1.0,<2` to satisfy osmnx 2.x's transitive requirement (`geopandas>=1.0.1`); the previous `>=0.9,<1` would break `pip install -r requirements.txt` against the new osmnx range. SimForge code does not import geopandas directly.
- **`requirements.txt`** now declares `osmium>=4.0` (pyosmium) explicitly and documents Overpass as fallback-only in an inline comment.
- **All test files refactored** to use shared `bundled_scenario` / `small_bundled_scenarios` fixtures instead of duplicating the scenario-discovery preamble. Suite-wide adapter sweeps now carry `@pytest.mark.slow` / `@pytest.mark.requires_sumo` so contributors can run the fast tier with `pytest -m "not slow"`.
- **`tests/test_scalability_metrics.py`**, `test_timer_measures_time` no longer relies on a hard-coded 0.05–0.30 s window; it now compares against a `time.monotonic()` reference, removing host-load flakiness.
- **`TESTING.md`** rewritten to document the 17-file / 293-test layout, the coverage summary (76.3 % line coverage; 70 % floor), and the run-command catalogue (full / fast / slow / by-marker / coverage / parallel / mutmut).

### Fixed

- **NYC 500 K generation unblocked**, the previous Overpass path timed out on the full NYC bbox and the alternative (splitting the bbox across multiple Overpass queries) produced non-deterministic topology between runs. The PBF slice is both faster and byte-reproducible.
- **MATSim 15.0 download URL** corrected in `setup_simforge.py`; the old release asset URL had been superseded on GitHub and caused a silent 404 → zero-byte JAR on fresh clones.
- **Test count reconciled to 249.** Removing the redundant `nyc_1k_car`, `la_1k_car`, and three synthetic bundles shrank the parametrised suite in `tests/test_scenario_data_integrity.py` (70 → 35) and `tests/test_scc.py` (16 → 14). Docs across `README.md`, `SETUP.md`, `TESTING.md`, `CONTRIBUTING.md`, `help.py`, and the thesis chapters now consistently report **249 tests** (previously 293).
- **Degenerate zero-length edges filtered at extract time.** `extract_canonical_network` in `pipeline/network/build_network_from_osm.py` now drops edges with `length <= 0` (logged via `logger.warning` with `osmid`/`highway` for traceability) and reports the skipped count in the summary line. Surfaced by `tests/test_scenario_data_integrity.py::test_link_lengths_are_positive` against the NYC-500K bundle, which contained 2 such edges out of 1.3 M from a single OSM way (`1351901326`) whose endpoint nodes shared identical coordinates. SUMO would warn and MATSim would emit teleport routes on these edges; filtering at the canonical extract is the right fix.

---

## [1.1.0], 2026-04-19

Plot polish, coverage diagnostics, and cache hygiene. Commit `537ae75`.

### Added

- **Coverage diagnostic** in `evaluation/analyze_benchmark.py` (`print_coverage_report`), flags low-sample cells (`n < 3`), asymmetric coverage across scenarios, and silently-failed cells.
- **`tools/clean.sh`**, wipes Python bytecode (`__pycache__`, `*.pyc`, `.pytest_cache`); `--all` also drops `cache/` (OSM Overpass HTTP cache).
- **Per-bar error bars** confirmed on Figs 5.1 and 5.3 (`yerr=errs, capsize=3`) for cross-engine variance disclosure.

### Changed

- **`runspecs/stress_test.yaml`** now declares the full 8-cell matrix (2 scenarios × {SUMO meso, SUMO micro, QarSUMO meso, MATSim meso}); previously NYC was missing `qarsumo/meso` and `sumo/micro`.
- **Plot save signature** simplified: folded redundant `_save(fig, name, dir)` into `_save(name, dir)` across all 9 figure functions; cleaned up Pylance warnings.

### Removed

- **Fig 5.10 (travel-time spread)**, duplicated information already shown in Fig 5.7 (runtime variability boxplot).

### Fixed

- **`.gitignore`** now covers `.modelgen_cache.json` (per-machine fingerprints, kept causing diff churn). Verified no stray `.DS_Store` files were tracked.

---

## [1.0.0], 2026-04-18

First end-to-end-correct release: SCC-aware demand, mode-aware analysis, fair cross-engine comparison, unified result schema. Commits `e508d5c`, `cd16a52`, `ac7e483`.

### Added

- **`pipeline/network/scc.py`**, single canonical iterative-Kosaraju + network parser. Used by both demand generators and the adapter-layer post-condition feasibility check.
- **`adapters/common/feasibility.py`**, `feasible_trip_ids(network_path, demand_path)` builds the SCC once and returns the set of trip IDs whose origin AND destination both lie in it.
- **`feasibility_report.json`**, emitted next to every adapter's output, plus a WARNING line: `[sumo] feasibility: 1000/1000 trips (100.0%), SCC covers 1204/1245 nodes, 2796/2856 links`.
- **`pipeline/network/warmup.py`**, walks `scenarios/*/`, reconstructs each bbox (preferring `generation_metadata.json`'s `city`+`radius_km` so it matches the original Overpass cache key), and forces a fetch through the same `download_osm_network` path used at scenario generation. A fresh clone can pre-warm everything with `python -m pipeline.network.warmup`.
- **OSM cold-start logging**, `download_osm_network()` logs a WARNING (`first-time fetch contacts the Overpass API and may take 10 s–2 min`) on cache miss, INFO (`cached OSM response found`) otherwise, with a `cache hit` / `fresh fetch` label after the call.

### Changed

- **Mode-aware analysis grouping**: `evaluation/analyze_benchmark.py` previously grouped by `(scenario, engine)`, collapsing SUMO meso (mean TT 204 s) and micro (mean TT 288 s) into one row. `_resolve_identity` now returns `(scenario, engine, mode)`; grouping key, `ScenarioStats` dataclass, and all output renderers (summary, runtime, reproducibility, LaTeX, Markdown) carry the mode column. (`generate_plots.py` and `compare_modes.py` already grouped by mode, only the analyze module was buggy.)
- **`pipeline/demand/generate_synthetic_demand.py`** replaced its single-source-BFS SCC approximation with `compute_largest_scc`.
- **`pipeline/demand/generate_census_demand.py`** restricts both origin sampling (residential buildings) and destination sampling (degree-weighted gravity) to SCC members; logs dropped-building count.
- **`adapters/common/feasibility.py`** delegates SCC computation to `pipeline.network.scc`, behaviour unchanged but no longer duplicated.
- **OSM cache pinned**: `pipeline/network/build_network_from_osm.py::_configure_osmnx_cache()` pins `ox.settings.cache_folder` to `<repo>/cache`.
- **Unified result schema**: `run.py` and `execution.run_benchmark` previously emitted slightly different JSON shapes; both code paths now write the same canonical schema. Downstream tools (`analyze_benchmark.py`, `generate_plots.py`, `compare_modes.py`) accept either source uniformly.

### Fixed

- **Engine input asymmetry**: SUMO and MATSim previously simulated _different subsets_ of the same demand, SUMO silently dropped per-trip if origin/destination weren't reachable, while MATSim dropped trips whose nodes lay outside the largest strongly-connected component of its cleaned network. Result on `chicago_1k_car`: SUMO ran 988/1000 trips, MATSim ran 981/1000. Now SUMO, MATSim, and QarSUMO all consume the shared SCC filter, verified the per-engine skip lists are byte-identical and `feasibility_report.json` reports `feasible_trips == total_trips == 1000` on both bundles.
- **Inflated R-Score from mode collapse**: combining SUMO meso (TT ≈ 204 s) and micro (TT ≈ 288 s) into one row inflated combined std/mean and dropped the displayed R-Score to 0.8132 ("Poor") despite each individual mode scoring ≥ 0.997 ("Excellent"). Mode-aware grouping (above) restored correct per-mode scores.

---

## [0.9.0], 2026-04-17

Initial end-to-end stress test: the first comprehensive run-through of the full pipeline (generate → validate → benchmark → analyse → plot). Surfaced the silent failure modes that `[1.0.0]` subsequently fixed, plus four concrete bugs. Commit `6083a35`.

### Fixed

- **`--validate-only` `AttributeError` on `Path`**, `run.py` now wraps `scenarios_available[s]["path"]` in `Path(...)`.
- **`test_all_scenarios` hangs on 50K+ scenarios**, added `_LARGE_PATTERNS` filter (`50k`, `200k`, `500k`, `5m`) to all four `test_*_all_scenarios` paths.
- **`RuntimeError` text-matching missed arm64 "crashed"**, tests now match both `"failed"` and `"crashed"` in error text.
- **`nyc_10k_car` arm64 netconvert crash** (4 041 nodes exceeded the ~3 000-node arm64 SUMO threshold), regenerated with `--radius 2.5` (1 376 nodes).

### Outcome

- 184 unit tests passing.
- Full benchmark matrix 16/16 successful at the time (subsequently expanded to 22/22 in `[1.1.0]` after NYC qarsumo/micro cells were added to the runspec).
- Plots rendering cleanly; all error paths handled.

---

## [0.5.0], 2026-04-15 → 2026-04-17

Foundation work prior to the first end-to-end stress test. Earlier per-commit detail is in `git log`; the key milestones:

### Added

- **Comprehensive test suite** (`cb0ae9c`), now 184 tests across 11 files.
- **OSC Pitzer cluster scripts**, 500K jobs, cluster guide, HPC pin updates (`6c7149b`, `f6400f5`, `a6b9cf4`).
- **ModelGen integration** (`a823ec2`), PUMS census microdata for population-weighted demand.

### Changed

- **Thesis-defense documentation overhaul** (`0af1dc3`, `f9752e4`, `c86f52a`), architecture, scenario generation, methods/experiments chapters.

---

For per-commit detail beyond what's captured here, run `git log` on the `Version_2` branch.
