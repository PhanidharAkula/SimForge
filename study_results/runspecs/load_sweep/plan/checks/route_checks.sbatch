#!/bin/bash
# Route checks and the final load measure, after the prewarm jobs. Submit from ~/simforge_sweep_runs: sbatch plan/checks/route_checks.sbatch
#SBATCH --account=PMIU0110
#SBATCH --job-name=sweep_route_checks
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
source "$HOME/simforge_sweep_runs/plan/jobs/common.sh"
PYTHONPATH=/workspace/SimForge "${RUN[@]}" python -u /workspace/plan/checks/route_checks.py runs/route_checks.csv
echo "route checks finished rc=$? at $(date)"
