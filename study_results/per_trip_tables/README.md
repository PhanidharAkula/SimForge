# SimForge per-trip tables

Per-trip tables behind the study in Akula and Rao, "Attributable Cross-Simulator Benchmarking for Urban Traffic Simulation: Reproducibility, Consistency, and Network- and Load-Dependent Divergence" (manuscript under review, 2026). They are extracted from the raw outputs of SUMO 1.26.0 (mesoscopic) and MATSim 15.0 runs made on the Ohio Supercomputer Center's Cardinal cluster in one container image, `ghcr.io/phanidharakula/simforge:db8d786` (registry digest `sha256:7e3e0739629fe286e2603b5a3bc28831a6e566054be3d960d16d27e2242b349c`; the SIF file the jobs ran has SHA-256 `723fc687d5ea7c01805c4f471c8487acc913a26976daee5acbb7fe8aeb4f0153`), with the code of the commit named in the repository's `study_results/README.md` mounted over it. The software, the scenario bundles, the run configurations, and the scripts that read these tables and write every reported number are in the SimForge repository and its archive (`study_results/`, DOI 10.5281/zenodo.21385983).

## Folders

Folder names are those of the cluster's work folders, so the scripts in `study_results/scripts/` find the files where they expect them.

| Folder | Experiment | Read by |
|---|---|---|
| `e1_step4/` | E1 settings ladder at the five tiers (`chicago_1k`, `nyc_10k`, `la_50k`, `chicago_200k`, `nyc_500k`), single steps, sensitivity runs, seeds 42 to 46 | `metrics.py`, `ladder.py`, `late_trips.py`, `crosscheck_ladder.py`, `e6_e7.py`, `e5_compare.py`, `e3_analysis.py` |
| `sweep/tables/` | E2 fixed-network demand sweep, one compiled network per city | `metrics_sweep.py`, `crosscheck_sweep.py`, `am_check.py`, `chicago_gap.py` |
| `sweep/levelnet/` | E2 with SUMO's network compiled at each demand level; only the SUMO tables and `summary.csv` are here, the MATSim, static and route tables are the same files as in `sweep/tables/` (`links.txt` lists each one) | `metrics_sweep.py`, `crosscheck_sweep.py` |
| `sweep/long/` | The 24-hour run with the stuck rule off at `nyc_500k` | `metrics_sweep.py`, `crosscheck_sweep.py` |
| `sweep/partial/` | Runs cut at their time limit, read up to the last complete record | `metrics_sweep.py`, `crosscheck_sweep.py` |
| `e8/tables/` | E8 further demand draws (five draws at 11 network-levels) | `e8_common.py`, `e8_tables.py` |

## Files

Each folder holds:

- `runs/<config>__<scenario>__s<seed>.csv.gz`, one row per trip of the scenario. SUMO: `trip`, `status` (1 arrived, 2 teleported past its arrival edge, 0 no tripinfo record), `tt` (duration plus departure delay, s, from the scheduled departure), `depart_delay` (s), `teleports`, `speed_factor`. MATSim: `trip`, `status` (1 arrived, 0 not in `output_trips`), `tt` (`trav_time`, s, from the scheduled departure), `wait` (`wait_time`, s).
- `static/<scenario>.csv.gz`, one row per trip: `trip`, `sched_dep` (s), `n_links`, `ff_exact` (s, the sum of length over free speed along the route), `ff_matsim` (s, MATSim's free-flow time with its per-link rounding), `route_len` (m).
- `routes/<scenario>.csv.gz`, one row per trip: `trip`, `edges` (the shared route, space-separated link ids of the bundle's network).
- `summary.csv`, one row per run: configuration, scenario, seed, engine, run status and run time, trips, arrivals, and SUMO's own statistics.
- `checks.txt` where present: the extraction's input identity and consistency checks.

A trip completes when `status` is 1 and `sched_dep + tt` is at most the window's end (30:00, that is 108,000 s, unless stated). `SHA256SUMS` lists every file's checksum.

## License

CC BY 4.0. Please cite the paper and the SimForge software archive.
