#!/bin/bash
# E1 step 5 (T-ITS revision, 2026-11-05): the Q1-Q5 audit on the baseline runs, rev3 SUMO and rev2 MATSim, through a folder of symlinks in the layout the audit reads.
#SBATCH --account=PMIU0110
#SBATCH --job-name=rev3_e1_audit
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=32G
#SBATCH --time=01:00:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err
set -uo pipefail
W=$HOME/simforge_rev3_runs
NEW=$HOME/SimForge_rev3
SIF=$HOME/SimForge/containers/simforge_phase-14-canonical-routes.sif
A=$W/audit_B0
for s in chicago_1k_car nyc_10k_car la_50k_car chicago_200k_car nyc_500k_car; do
    mkdir -p "$A/$s"
    ln -sfn "$W/runs/ladder_B0_sumo/$s/sumo" "$A/$s/sumo"
    ln -sfn "$HOME/simforge_rev2_runs/runs/ladder_B0_matsim/$s/matsim" "$A/$s/matsim"
done
RUN=(singularity exec --bind "$NEW/scenarios:/workspace/SimForge/scenarios:ro" --bind "$NEW/evaluation:/workspace/SimForge/evaluation:ro" --pwd /workspace/SimForge "$SIF")
echo "job $SLURM_JOB_ID on $(hostname) at $(date); code commit $(cat "$NEW/SIMFORGE_COMMIT")"
for seed in 42 46; do
    "${RUN[@]}" python -u -m evaluation.audit_fairness "$A" "$seed" > "$W/audit_B0_seed$seed.txt" 2>&1
    echo "seed $seed rc=$? at $(date)"
done
grep -E "FAIRNESS AUDIT|\[PASS\]|\[FAIL\]|\[WARN\]|simulates|feasible " "$W/audit_B0_seed42.txt"
