#!/bin/bash
# E8 stage E: SUMO then MATSim, la_50k B0 seed 42, on the cluster named by CLUSTER. Submit with submit.sh.
#SBATCH --account=PMIU0110
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err
set -uo pipefail
source "$HOME/simforge_e8_xplat/plan/common.sh"
for CFG in e8x_B0_sumo e8x_B0_matsim; do
    "${RUN[@]}" python -u -m execution.run_benchmark "/workspace/plan/runspecs/$CFG.yaml" \
        --scenario la_50k_car --output "runs/$CFG/la_50k_car" > "logs/${CFG}_${SLURM_JOB_ID}.log" 2>&1
    echo "$CFG finished rc=$? at $(date)"
done
