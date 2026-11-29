#!/bin/bash
# E1 diagnostic (T-ITS revision, 2026-11-04): tables and metrics for the jam-threshold test. Reads the
# diagnostic runs, the rev3 runs, the interim tables and the multi-queue tables read-only; writes to
# diag_jamthreshold/out.
#SBATCH --account=PMIU0110
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
W=$HOME/simforge_rev3_runs
NEW=$HOME/SimForge_rev3
SIF=$HOME/SimForge/containers/simforge_phase-14-canonical-routes.sif
D=$W/diag_jamthreshold
S=$HOME/simforge_rev2_checks/e1_step4
mkdir -p "$D/out"
echo "job $SLURM_JOB_ID on $(hostname) at $(date)"
RUN=(singularity exec --bind "$D/runs:/workspace/diag_runs:ro" --bind "$W/runs:/workspace/sumo_runs:ro"
     --bind "$W/e1_step4_mid:/workspace/tables:ro" --bind "$W/diag_multiqueue/out:/workspace/mq:ro"
     --bind "$D/out:/workspace/out" --bind "$S:/workspace/step4:ro" --bind "$D:/workspace/diag:ro")
for d in adapters pipeline evaluation; do
    RUN+=(--bind "$NEW/$d:/workspace/SimForge/$d:ro")
done
RUN+=("$SIF")
"${RUN[@]}" python -u /workspace/diag/analyze.py /workspace/diag_runs /workspace/sumo_runs /workspace/tables /workspace/mq /workspace/out
echo "analysis finished rc=$? at $(date)"
