#!/bin/bash
# E1 step 4 (T-ITS revision, 2026-11-05): nyc_500k C3a and A3a at the 10:00 window from the timed-out runs,
# then the independent cross-check. Reads the rev3 runs and the five-tier tables read-only; writes to
# nyc500k_partial/out. Submit from ~/simforge_rev3_runs/nyc500k_partial: sbatch partial_job.sbatch
#SBATCH --account=PMIU0110
#SBATCH --job-name=rev3_nyc500k_partial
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
D=$W/nyc500k_partial
S=$HOME/simforge_rev2_checks/e1_step4
mkdir -p "$D/out"
echo "job $SLURM_JOB_ID on $(hostname) at $(date)"
echo "code commit $(cat "$NEW/SIMFORGE_COMMIT")"
echo "partial_tables.py md5 $(md5sum "$D/partial_tables.py" | cut -c1-32); metrics.py md5 $(md5sum "$S/metrics.py" | cut -c1-32)"
RUN=(singularity exec --bind "$W/runs:/workspace/sumo_runs:ro" --bind "$W/e1_step4:/workspace/e1:ro"
     --bind "$D/out:/workspace/out" --bind "$S:/workspace/step4:ro" --bind "$D:/workspace/partial:ro")
for d in adapters pipeline evaluation; do
    RUN+=(--bind "$NEW/$d:/workspace/SimForge/$d:ro")
done
RUN+=("$SIF")
"${RUN[@]}" python -u /workspace/partial/partial_tables.py /workspace/sumo_runs /workspace/e1 /workspace/out
echo "tables and metrics finished rc=$? at $(date)"
python3 -u "$D/crosscheck_partial.py" "$W/runs" "$D/out" | tee "$D/out/results/crosscheck_output.txt"
echo "cross-check finished at $(date)"
