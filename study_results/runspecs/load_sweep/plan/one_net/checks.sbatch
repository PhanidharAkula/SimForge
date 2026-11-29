#!/bin/bash
# Checks on SUMO's runs on one compiled net per network. Read-only, and safe while runs are still going. Submit from ~/simforge_sweep_runs/one_net: sbatch ../plan/one_net/checks.sbatch
#SBATCH --account=PMIU0110
#SBATCH --job-name=one_net_checks
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=01:00:00
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
cd "$HOME/simforge_sweep_runs/one_net"
python3 -u ../plan/one_net/checks.py checks 8
echo "checks finished rc=$? at $(date)"
