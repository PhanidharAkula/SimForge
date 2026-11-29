#!/bin/bash
# E3 follow-up analysis (e3f_analysis.py), read-only on the follow-up runs, the E3 runs and E1's tables.
#SBATCH --account=PMIU0110
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=32G
#SBATCH --time=01:00:00
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
cd ~/simforge_e3_runs/analysis
echo "job ${SLURM_JOB_ID} on $(hostname) at $(date); md5 $(md5sum e3f_analysis.py e3_analysis.py | cut -c1-32 | tr '\n' ' ')"
python3 -B e3f_analysis.py e3f_report_2026-11-28.txt
echo "finished rc=$? at $(date)"
