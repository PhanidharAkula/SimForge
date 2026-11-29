#!/bin/bash
# E8 route checks (../route_checks.py), read-only on bundles, caches and nets: same route as draw 42 for the same origin and
# destination, every route move in the city's SUMO net, and the load measure. Output: ~/simforge_e8_runs/runs/route_checks_e8.csv
#SBATCH --account=PMIU0110
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
source "$HOME/simforge_e8_runs/plan/jobs/common.sh"
"${RUN[@]}" python -u /workspace/plan/route_checks.py runs/route_checks_e8.csv
echo "route checks finished rc=$? at $(date)"
