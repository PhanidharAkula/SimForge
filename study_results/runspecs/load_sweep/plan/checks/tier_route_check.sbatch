#!/bin/bash
# Routes of the E1 tiers against the sweep's. Submit from ~/simforge_sweep_runs: sbatch plan/checks/tier_route_check.sbatch
#SBATCH --account=PMIU0110
#SBATCH --job-name=sweep_tier_routes
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=00:30:00
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
source "$HOME/simforge_sweep_runs/plan/jobs/common.sh"
PYTHONPATH=/workspace/SimForge "${RUN[@]:0:2}" --bind "$HOME/SimForge_rev3/scenarios:/workspace/tier_scenarios:ro" --bind "$HOME/simforge_rev3_runs/cache:/workspace/tier_cache:ro" "${RUN[@]:2}" python -u /workspace/plan/checks/tier_route_check.py runs/tier_route_check.txt
echo "tier route check finished rc=$? at $(date)"
