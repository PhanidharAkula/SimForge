#!/bin/bash
# E3 analysis (e3_analysis.py), read-only on the E3 runs, E1's per-trip tables and E1's MATSim runs.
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
echo "job ${SLURM_JOB_ID} on $(hostname) at $(date); script md5 $(md5sum e3_analysis.py | cut -c1-32)"
python3 -B e3_analysis.py e3_report_2026-11-28.txt e3_series_2026-11-28.csv
echo "finished rc=$? at $(date)"
