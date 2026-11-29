#!/bin/bash
# NYC at 10 km: route checks and the final load measure, after its prewarm job. Submit from ~/simforge_sweep_runs: sbatch plan/nyc10/route_checks.sbatch
#SBATCH --account=PMIU0110
#SBATCH --job-name=route_checks_nyc10
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
source "$HOME/simforge_sweep_runs/plan/jobs/common.sh"
PYTHONPATH=/workspace/SimForge "${RUN[@]}" python -u /workspace/plan/nyc10/route_checks.py runs/route_checks_nyc10.csv
echo "route checks finished rc=$? at $(date)"
