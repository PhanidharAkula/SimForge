#!/bin/bash
# E1 diagnostic (T-ITS revision, 2026-11-04), outside the protocol: SUMO's C3a with
# --meso-jam-threshold 1, one configuration and scenario. Same code, container, scenarios and route
# cache as the rev3 runs; outputs go to diag_jamthreshold/runs, so the protocol's runs/ stays as it is.
# Submit from ~/simforge_rev3_runs: sbatch --job-name=... --time=... --export=ALL,CONFIG=<name>,SCENARIO=<id> ...
#SBATCH --account=PMIU0110
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
W=$HOME/simforge_rev3_runs
NEW=$HOME/SimForge_rev3
SIF=$HOME/SimForge/containers/simforge_phase-14-canonical-routes.sif
D=$W/diag_jamthreshold
mkdir -p "$D/runs" "$W/logs"
cd "$W"
RUN=(singularity exec
     --bind "$NEW/scenarios:/workspace/SimForge/scenarios:ro"
     --bind "$D/runs:/workspace/SimForge/runs"
     --bind "$W/cache:/workspace/SimForge/cache"
     --bind "$W/logs:/workspace/SimForge/logs"
     --bind "$D:/workspace/diag:ro")
for d in adapters pipeline evaluation execution tools runspecs scripts visualization canonical; do
    RUN+=(--bind "$NEW/$d:/workspace/SimForge/$d:ro")
done
RUN+=(--pwd /workspace/SimForge "$SIF")
echo "job ${SLURM_JOB_ID:-local} on $(hostname) at $(date)"
echo "code commit $(cat "$NEW/SIMFORGE_COMMIT")"
echo "container $(sha256sum "$SIF" | cut -c1-64)"
echo "scenario $SCENARIO; config $CONFIG"
"${RUN[@]}" python -u -m execution.run_benchmark "/workspace/diag/$CONFIG.yaml" \
    --scenario "$SCENARIO" --output "runs/$CONFIG/$SCENARIO" \
    > "logs/${CONFIG}_${SCENARIO}_${SLURM_JOB_ID}.log" 2>&1
echo "$CONFIG finished rc=$? at $(date)"
