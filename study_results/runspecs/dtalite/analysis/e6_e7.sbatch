#!/bin/bash
# E6 and E7 analysis (e6_e7.py), read-only on E1's tables, the bundles and the run folders.
#SBATCH --account=PMIU0110
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
cd ~/simforge_dtalite_runs/analysis
echo "job ${SLURM_JOB_ID} on $(hostname) at $(date); script md5 $(md5sum e6_e7.py | cut -c1-32)"
python3 -B e6_e7.py e6_e7_2026-11-28.txt
echo "finished rc=$? at $(date)"
