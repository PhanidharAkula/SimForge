#!/bin/bash
# E3 follow-up inputs (../build_inputs.py): MATSim's iteration-100 routes as SUMO route files, and one net with every move of the
# shared and the MATSim routes. Read only on E1's la_50k SUMO run folder and the E3 runs. Submit with submit.sh build.
#SBATCH --account=PMIU0110
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=32G
#SBATCH --time=01:00:00
#SBATCH --job-name=e3f_build
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
source "$HOME/simforge_e3f_runs/plan/jobs/common.sh"
E1D=$HOME/simforge_rev3_runs/runs/ladder_C2_sumo/la_50k_car/sumo/meso/seed_42
RUN+=(--bind "$W/inputs:/workspace/e3f" --bind "$E1D:/workspace/e1_sumo:ro" --bind "$HOME/simforge_e3_runs/runs:/workspace/e3_runs:ro"
      --pwd /workspace/SimForge "$SIF")
"${RUN[@]}" python -u /workspace/plan/build_inputs.py
echo "build finished rc=$? at $(date)"
