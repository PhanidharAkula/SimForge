# Run configurations

The runspecs, job scripts, and runspec generators behind every run in the manuscript, copied unchanged from the OSC Cardinal work folders they ran in (only two usage comments in `load_sweep/plan/` were updated to point here). Paths inside them are the cluster's: `$HOME/simforge_*_runs` is the work folder, `$HOME/SimForge_rev2` or `$HOME/SimForge_rev3` the code checkout (a git archive of the commit in its `SIMFORGE_COMMIT` file), and `/workspace/plan` the work folder's `plan/` bind-mounted into the pinned container image. Each `common.sh` shows how the code folders are bind-mounted over the image, so the engines are those of the image while the code is that of the stated commit.

| Folder | Experiment (README labels) | Code commit |
|---|---|---|
| `settings_ladder_sumo/` | E1 SUMO ladder, single steps and sensitivity runs; `diag_multiqueue/`, `diag_jamthreshold/` (queue-option tests), `long_C3a/` (the 24-hour run with the stuck rule off at `nyc_500k`), `nyc500k_partial/`, and `audit_job.sbatch` (the Q1-Q5 audit, output in `../settings_ladder/audit_B0_seed42.txt` and `audit_B0_seed46.txt`) | `aaeaa13` |
| `settings_ladder_matsim/` | E1 MATSim ladder, single steps and sensitivity runs (the SUMO runspecs here are the earlier SUMO runs at this commit, superseded by `settings_ladder_sumo/`); `plan/jobs/prewarm_job.sbatch` fills the shared route cache | `79604b9` |
| `load_sweep/` | E2 fixed-network demand sweep, New York at 10 km (`plan/nyc10/`), one compiled network per city (`plan/one_net/`), route checks, and the analysis jobs (`sweep_analysis/`) | `aaeaa13` |
| `demand_draws/` | E8 further demand draws and the analysis job | `aaeaa13` |
| `demand_draws_cross_cpu/` | E8 repeat on a second CPU generation | `aaeaa13` |
| `replanning/` | E3 MATSim with route choice and its analysis jobs | `f5a714d` |
| `replanning_sumo_on_iteration100_routes/` | E3 follow-up: SUMO on MATSim's iteration-100 routes | `aaeaa13` |
| `dtalite/` | E5 DTALite at every tier (`dtalite_fix_*` are the reruns after the zone-numbering fix) and the E5 to E7 analysis jobs | `aaeaa13` (`nyc_10k` at `e52246b`) |

The discharge and single-road capacity tests carry their own scripts in `../capacity_test/`, and the MATSim 2026.0 check in `../matsim_version_check/`.
