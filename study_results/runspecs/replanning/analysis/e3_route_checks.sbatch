#!/bin/bash
# E3 route checks (e3_route_checks.py), read-only on the E3 runs, E1's tables and the bundles.
#SBATCH --account=PMIU0110
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=01:00:00
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
cd ~/simforge_e3_runs/analysis
echo "job ${SLURM_JOB_ID} on $(hostname) at $(date); md5 $(md5sum e3_route_checks.py e3_analysis.py | cut -c1-32 | tr '\n' ' ')"
python3 -B e3_route_checks.py e3_route_checks_2026-11-28.txt
echo "finished rc=$? at $(date)"
