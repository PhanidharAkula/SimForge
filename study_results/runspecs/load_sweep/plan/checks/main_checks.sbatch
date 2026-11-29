#!/bin/bash
# Checks on the sweep's main runs. Read-only, and safe while runs are still going. Submit from ~/simforge_sweep_runs: sbatch plan/checks/main_checks.sbatch
#SBATCH --account=PMIU0110
#SBATCH --job-name=sweep_main_checks
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=02:00:00
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
source "$HOME/simforge_sweep_runs/plan/jobs/common.sh"
python3 -u plan/checks/main_checks.py runs/main_checks 8
echo "main checks finished rc=$? at $(date)"
