#!/bin/bash
# E1 step 4 (T-ITS revision, 2026-11-06): the nyc_500k C3a table to 30:00 from the long run, its metrics, and the independent
# cross-check. Reads the runs and the five-tier tables read-only; writes to long_C3a/out. Submit from ~/simforge_rev3_runs/long_C3a:
# sbatch table_job.sbatch
#SBATCH --account=PMIU0110
#SBATCH --job-name=rev3_long_C3a_table
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err
set -uo pipefail
W=$HOME/simforge_rev3_runs
NEW=$HOME/SimForge_rev3
SIF=$HOME/SimForge/containers/simforge_phase-14-canonical-routes.sif
D=$W/long_C3a
S=$HOME/simforge_rev2_checks/e1_step4
mkdir -p "$D/out"
echo "job $SLURM_JOB_ID on $(hostname) at $(date)"
echo "code commit $(cat "$NEW/SIMFORGE_COMMIT")"
echo "long_table.py md5 $(md5sum "$D/long_table.py" | cut -c1-32); metrics.py md5 $(md5sum "$S/metrics.py" | cut -c1-32)"
RUN=(singularity exec --bind "$D/runs/ladder_C3a_long_sumo/nyc_500k_car:/workspace/long_run:ro" --bind "$W/runs:/workspace/sumo_runs:ro"
     --bind "$W/e1_step4:/workspace/e1:ro" --bind "$W/nyc500k_partial/out:/workspace/partial:ro" --bind "$D/out:/workspace/out"
     --bind "$S:/workspace/step4:ro" --bind "$D:/workspace/long:ro")
for d in adapters pipeline evaluation; do
    RUN+=(--bind "$NEW/$d:/workspace/SimForge/$d:ro")
done
RUN+=("$SIF")
"${RUN[@]}" python -u /workspace/long/long_table.py /workspace/long_run /workspace/sumo_runs /workspace/e1 /workspace/partial /workspace/out
echo "table and metrics finished rc=$? at $(date)"
python3 -u "$D/crosscheck_long.py" "$D/runs/ladder_C3a_long_sumo/nyc_500k_car/sumo/meso/seed_42/tripinfo.xml" "$D/out" | tee "$D/out/results/crosscheck_output.txt"
echo "cross-check finished at $(date)"
