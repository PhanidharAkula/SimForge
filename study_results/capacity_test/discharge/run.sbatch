#!/bin/bash
# Discharge test: run the four runspecs written by make_inputs.py on all nine corridors, through SimForge's own
# pipeline (execution.run_benchmark) in the published container image, with the code of commit aaeaa13 bind-mounted
# over the image's code folders, as for the published SUMO runs (MATSim's inputs are the same at aaeaa13 and at
# 79604b9, the ladder MATSim runs' commit).
# Submit from the work folder W (holding scenarios/ and runspecs/): sbatch run.sbatch
#SBATCH --account=PMIU0110
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --time=02:00:00
#SBATCH --job-name=discharge
#SBATCH --output=logs/%x_%j.out
set -uo pipefail
W=$HOME/simforge_discharge
CODE=$HOME/SimForge_rev3
SIF=$HOME/SimForge/containers/simforge_phase-14-canonical-routes.sif
cd "$W"; mkdir -p runs cache logs
RUN=(singularity exec
     --bind "$W/scenarios:/workspace/SimForge/scenarios:ro"
     --bind "$W/runs:/workspace/SimForge/runs"
     --bind "$W/cache:/workspace/SimForge/cache"
     --bind "$W/logs:/workspace/SimForge/logs"
     --bind "$W/runspecs:/workspace/plan/runspecs:ro")
for d in adapters pipeline evaluation execution tools runspecs scripts visualization canonical; do
    RUN+=(--bind "$CODE/$d:/workspace/SimForge/$d:ro")
done
RUN+=(--pwd /workspace/SimForge "$SIF")
echo "job ${SLURM_JOB_ID:-local} on $(hostname) at $(date)"
echo "code commit $(cat "$CODE/SIMFORGE_COMMIT")"
echo "container $(sha256sum "$SIF" | cut -c1-64)"
for C in discharge_B0_sumo discharge_C2_sumo discharge_B0_matsim discharge_C2_matsim; do
    for S in $(ls "$W/scenarios"); do
        "${RUN[@]}" python -u -m execution.run_benchmark "/workspace/plan/runspecs/$C.yaml" \
            --scenario "$S" --output "runs/$C/$S" > "logs/${C}_${S}.log" 2>&1
        echo "$C $S rc=$? at $(date)"
    done
done
