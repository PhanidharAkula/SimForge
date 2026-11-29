#!/bin/bash
# E1 diagnostic (T-ITS revision, 2026-11-04), outside the protocol: SUMO's C3a with
# --meso-multi-queue false, one scenario. Same code, container, scenarios and route cache as the rev3
# runs; outputs go to diag_multiqueue/runs, so the protocol's runs/ folder stays as it is.
# Submit from ~/simforge_rev3_runs: sbatch --job-name=... --time=... --export=ALL,SCENARIO=<id> ...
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
D=$W/diag_multiqueue
C=diag_C3a_nomq_sumo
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
echo "scenario $SCENARIO; config $C"
"${RUN[@]}" python -u -m execution.run_benchmark "/workspace/diag/$C.yaml" \
    --scenario "$SCENARIO" --output "runs/$C/$SCENARIO" \
    > "logs/${C}_${SCENARIO}_${SLURM_JOB_ID}.log" 2>&1
echo "$C finished rc=$? at $(date)"
