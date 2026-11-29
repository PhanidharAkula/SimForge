#!/bin/bash
# E5 comparison (analysis/dtalite_e5/e5_compare.py) for the given items, read-only on the runs, bundles and E1 tables.
#SBATCH --account=PMIU0110
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G
#SBATCH --time=02:00:00
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
cd ~/simforge_dtalite_runs/analysis
echo "job ${SLURM_JOB_ID} on $(hostname) at $(date); script md5 $(md5sum e5_compare.py | cut -c1-32)"
python3 -B e5_compare.py ~/simforge_dtalite_runs/runs ~/SimForge_rev3/scenarios ~/simforge_rev3_runs/e1_step4 $ITEMS
echo "finished rc=$? at $(date)"
