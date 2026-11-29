# Study results

The result files and scripts behind every number in Akula and Rao, "Attributable Cross-Simulator Benchmarking for Urban Traffic Simulation: Reproducibility, Consistency, and Network- and Load-Dependent Divergence" (manuscript under review, 2026). Section, table and figure numbers below are the manuscript's.

## How the results were made

Every run executed on the Ohio Supercomputer Center's Cardinal cluster inside the pinned container image (`sha256:723fc687d5ea7c01805c4f471c8487acc913a26976daee5acbb7fe8aeb4f0153`, SUMO 1.26.0, MATSim 15.0, Path4GMNS 0.10.0). Code: SUMO, sweep, demand-draw and DTALite runs at commit `aaeaa13` (DTALite at `nyc_10k` at `e52246b`, which numbers DTALite's zones from 1); the MATSim ladder runs at `79604b9` (later commits do not change MATSim's inputs, and a rerun at `aaeaa13` is byte-identical, `demand_draws/xplat_compare_2026-11-28.txt`); MATSim with route choice at `f5a714d`. Two small checks ran outside the image: the MATSim 2026.0 check (`matsim_version_check/`, which records its own versions) and the single-road test (`capacity_test/`, SUMO 1.26.0 from the project's virtual environment). The discharge test in `capacity_test/discharge/` ran in the pinned image.

The raw run outputs (tens of gigabytes) are not in the repository, nor are the per-trip tables extracted from them (about 1.2 GB compressed: 283 MB for the settings-ladder runs, 731 MB for the sweep, 142 MB for the demand draws). The files here are computed from those per-trip tables by the scripts in `scripts/`, which ran on the cluster; the paths inside the scripts are the cluster's. The configuration of every run is in `runspecs/` (see `runspecs/README.md`).

Experiment labels used in file and script names: E1 settings ladder at the five tiers; E2 fixed-network demand sweep (with New York at 10 km); E3 MATSim with route choice, and its follow-up running SUMO on MATSim's settled routes; E5 DTALite at every tier; E6 the trips both engines complete; E7 run times; E8 further demand draws and the cross-CPU check.

## Where each number comes from

| Manuscript | Files |
|---|---|
| Section III-B, Table I (the bundles of all five tiers) | `scenarios/` in the repository for `chicago_1k`, `nyc_10k` and `la_50k`; `bundles/chicago_200k_car.tar.xz` and `bundles/nyc_500k_car.tar.xz` (see Scenario bundles below) |
| Table I (network sizes), Section III-C (demand shares) | `bundles/bundle_checks_output_2026-10-20.txt`; school chains, commuters stopping at a school, departures: `bundles/demand_composition_2026-11-29.txt` (`scripts/demand_composition.py`) |
| Section III-D (shared routes are the fastest at free flow) | `bundles/routing_comparison_new_bundles_2026-10-20.txt` |
| Section III-D, V-C, Table III (DTALite: run time, memory, travel times, banned turns) | `dtalite/e5_compare_2026-11-28.txt`, `dtalite/run_records.csv` (zones, engine time, peak memory), `dtalite/sacct_2026-11-28.txt` (SLURM's raw accounting, peak memory in KiB) |
| Table III (run times) | `runtime_and_compared_trips/e6_e7_2026-11-28.txt` (E7) |
| Section IV-C (MATSim's free-flow rounding, exact on 4,291 delay-free trips) | `settings_ladder/matsim_rounding_check_2026-10-22.txt` (`scripts/matsim_checks.py`; 631 of 631 at `chicago_1k`, 3,660 of 3,660 at `nyc_10k`) |
| Section V-A (identical inputs, 761,000 trips) | `settings_ladder/input_checks.txt` |
| Section V-A (Q1-Q5 audit, seeds 42 and 46) | `settings_ladder/audit_B0_seed42.txt`, `settings_ladder/audit_B0_seed46.txt` (job `runspecs/settings_ladder_sumo/audit_job.sbatch`) |
| Section V-B (index R per engine) | `settings_ladder/per_engine.csv` (column `R`) |
| Section V-B, Fig. 2 (demand draws, engine seeds) | `demand_draws/spread.csv`, `demand_draws/draws.csv`, `demand_draws/e8_report_2026-11-28.txt` |
| Section V-B (repeatability, two CPU generations) | `demand_draws/xplat_compare_2026-11-28.txt` |
| Section V-D, V-E, Table IV (baseline) | `settings_ladder/per_cell.csv`, rows `B0 baseline`, window `30:00` |
| Section V-E (the trips both engines complete) | `runtime_and_compared_trips/e6_e7_2026-11-28.txt` (E6) |
| Section V-E (teleports in the compared trips) | `settings_ladder/per_cell.csv`, columns `sumo_completed_teleported`, `ratio_no_tele_corr`; SUMO's own statistics in `settings_ladder/summary.csv` |
| Sections V-E, V-F (SUMO's arrivals without a teleport, after one, and not completed; why MATSim's cannot be split) | `settings_ladder/arrival_split.csv` (`scripts/arrival_split.py`), `settings_ladder/matsim_event_types_chicago_200k_B0_s42.txt` |
| Section V-F, Fig. 3 (settings ladder on fixed trips) | `settings_ladder/decomposition.csv` (set `settings` for Fig. 3(a), set `all` for the stuck rule and Fig. 3(b)), `interaction.csv`, `noise.csv`, `late_trips_output.txt` |
| Table V (sensitivity) | `settings_ladder/sensitivity.csv` |
| Section V-F (saturated single-road test; discharge at matched capacity, both engines) | `capacity_test/`; `capacity_test/discharge/` |
| Section V-F (SUMO queue options) | `settings_ladder/queue_options/` |
| Section V-G, Fig. 4 (load sweep) | `load_sweep/per_cell.csv` (ratios), `load_sweep/route_checks.csv`, `route_checks_nyc10.csv`, `load_index2.csv` (load), `load_sweep/ladder/` (ladder at each level), `load_sweep/panel.csv` (New York panel of 5,000 trips) |
| Section V-G (New York at 10 km, interpolated comparison) | `load_sweep/nyc10_reading_2026-11-07.txt` |
| Section V-G (Chicago's per-lane queues) | `load_sweep/chicago_gap_2026-11-07.txt`, `mq_test_2026-11-07.txt`, `mq_where_2026-11-07.txt` |
| Section V-G (`chicago_200k` against the 100,000-trip level) | `load_sweep/am_check_2026-11-07.txt` |
| Section V-G (one compiled network per city, and the effect of per-level networks) | `load_sweep/one_net_checks_2026-11-07.txt`, `load_sweep/per_level_networks/` |
| Section VI-B (MATSim with route choice) | `replanning/` |
| Section VI-D (MATSim 2026.0 reproduces MATSim 15.0) | `matsim_version_check/` |
| Tables I, III, IV, V (rebuilt from the files above) | `tables/tables_output_2026-11-29.txt` (`scripts/tables.py`) |
| Every run's configuration | `runspecs/` |

Key columns: `ratio_corr` is the SUMO/MATSim ratio of mean travel time with MATSim's per-link rounding removed, on the trips both engines complete by the window's end; `matched` is that number of trips; `sumo_completion` and `matsim_completion` are shares of all trips with a recorded arrival by the window's end (in SUMO, including arrivals after a teleport; a vehicle teleported past its last edge has no recorded arrival); values are means over the seeds in `seeds`, with `_min` and `_max` over seeds where given.

## Figures

Fig. 1 is drawn in TikZ from `figures/fig_overview.tex` at every compile. Figs. 2 to 4 are plotted by the scripts in `figures/` from the files above, with the shared style in `figures/simforge_style.py` (Python 3.13, matplotlib 3.10.8). Run from this folder, for example `python figures/fig_ladder.py`; each script rewrites its PDF and a PNG preview byte for byte.

| Figure | Script | Input | Output PDF md5 |
|---|---|---|---|
| Fig. 2 | `figures/fig_spread_draws.py` | `demand_draws/spread.csv` | `25373f4b973833bf8217e0a04a0c8f9e` |
| Fig. 3 | `figures/fig_ladder.py` | `settings_ladder/decomposition.csv` | `4a3a4b70693f6cfdbcf797d75add3277` |
| Fig. 4 | `figures/fig_sweep_ratio.py` | `load_sweep/per_cell.csv`, `route_checks.csv`, `route_checks_nyc10.csv`, `load_index2.csv` | `219a7980840475ea47f3f4f2f99c24be` |

## Tables

`scripts/tables.py` rebuilds Tables I, III, IV and V from the files above and, given the manuscript's `main.tex`, compares every cell with it. On 2026-11-29 every cell matched (`tables/tables_output_2026-11-29.txt` is its output). Table II lists the settings and how each is treated; it is text, not data.

## Scenario bundles

The bundles of `chicago_1k`, `nyc_10k` and `la_50k` are tracked in `scenarios/`. Those of `chicago_200k` and `nyc_500k` (26 MB and 59 MB) are in `bundles/` as `.tar.xz` archives of their four canonical files and manifest; extract them into the repository's `scenarios/` folder (`tar -xJf study_results/bundles/nyc_500k_car.tar.xz -C scenarios`, from the repository root). Their manifests and networks are byte-identical to the copies the runs used on the cluster (manifest SHA-256 `60a41063fd4948a6...` for `chicago_200k`, `32485596c1fd1f7d...` for `nyc_500k`), and every file matches its manifest hash.

## Regression tests

Each error found in the submitted runs is guarded by tests in the repository's `tests/`:

| Error in the submitted runs | Fix | Tests |
|---|---|---|
| SUMO and MATSim ran to different end times | One end time for both, set in the runspec (`end_time_s`) | `test_run_benchmark.py` (`test_sumo_options_reach_the_command_line`, `test_matsim_config_from_options`) |
| The networks kept ways closed to cars | Car-only network filter | `test_network_filter.py` |
| The shared routes minimized the number of links | Fastest routes at free flow | `test_fastest_routing.py` |
| SUMO's compiled networks lacked some moves the routes used | A connections file declaring every route move | `test_sumo_connections.py` |
| MATSim drove an extra link at the end of each trip | MATSim drives exactly the shared route | `test_matsim_run_options.py` (`test_route_mode_drives_exactly_the_shared_route`, `test_legacy_mode_reproduces_the_extra_end_link`), `test_matsim_adapter.py` |
| DTALite's zones at `nyc_10k` (rerun) | Zones numbered from 1 | `test_dtalite_adapter.py` (`test_zone_id_is_node_id_plus_one_when_no_filter`) |

On 2026-11-29, `python -m pytest --runslow` on these seven files passed 168 of 169 tests; the one skipped test needs an x86-64 `netconvert` to build `chicago_1k`'s network. The correction for MATSim's per-link rounding, made in the analysis rather than the code, is checked by `settings_ladder/matsim_rounding_check_2026-10-22.txt`.
