#!/bin/bash
# E1 rerun (T-ITS revision, 2026-11-05): SUMO's C3a at nyc_500k with a longer time limit, so it reaches
# 30:00. The runspec's 46-hour limit stops SUMO before this job's 48 hours and records the result. Same
# code, container, scenario and route cache as the rev3 runs; outputs go to long_C3a/runs, so the
# protocol's runs/ stays as it is. Submit from ~/simforge_rev3_runs: sbatch long_C3a/run_job.sbatch
#SBATCH --account=PMIU0110
#SBATCH --job-name=rev3_long_C3a_nyc_500k_car
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=32G
#SBATCH --time=48:00:00
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
W=$HOME/simforge_rev3_runs
NEW=$HOME/SimForge_rev3
SIF=$HOME/SimForge/containers/simforge_phase-14-canonical-routes.sif
D=$W/long_C3a
CONFIG=ladder_C3a_long_sumo
SCENARIO=nyc_500k_car
mkdir -p "$D/runs" "$W/logs"
cd "$W"
RUN=(singularity exec
     --bind "$NEW/scenarios:/workspace/SimForge/scenarios:ro"
     --bind "$D/runs:/workspace/SimForge/runs"
     --bind "$W/cache:/workspace/SimForge/cache"
     --bind "$W/logs:/workspace/SimForge/logs"
     --bind "$D:/workspace/long:ro")
for d in adapters pipeline evaluation execution tools runspecs scripts visualization canonical; do
    RUN+=(--bind "$NEW/$d:/workspace/SimForge/$d:ro")
done
RUN+=(--pwd /workspace/SimForge "$SIF")
echo "job ${SLURM_JOB_ID:-local} on $(hostname) at $(date)"
echo "code commit $(cat "$NEW/SIMFORGE_COMMIT")"
echo "container $(sha256sum "$SIF" | cut -c1-64)"
echo "scenario $SCENARIO; config $CONFIG"
"${RUN[@]}" python -u -m execution.run_benchmark "/workspace/long/$CONFIG.yaml" \
    --scenario "$SCENARIO" --output "runs/$CONFIG/$SCENARIO" \
    > "logs/${CONFIG}_${SCENARIO}_${SLURM_JOB_ID}.log" 2>&1
echo "$CONFIG finished rc=$? at $(date)"
