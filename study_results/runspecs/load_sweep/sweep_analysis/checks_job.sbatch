#!/bin/bash
# Fixed-network sweep (T-ITS revision, E2), analysis step 4: independent re-computation and nyc_500k against E1 (crosscheck_sweep.py), MATSim's timing check at each 5,000-trip level (E1's matsim_checks.py), and SimForge's fairness audit on B0 at each network's lightest and heaviest sweep level, seeds 42 and 46, through a folder of links in the layout the audit reads. Writes to ~/simforge_sweep_runs/analysis/checks. Submit from ~/simforge_sweep_runs/sweep_analysis: sbatch checks_job.sbatch
#SBATCH --account=PMIU0110
#SBATCH --job-name=sweep_checks
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err
set -uo pipefail
S=$HOME/simforge_sweep_runs/sweep_analysis
E1S=$HOME/simforge_rev2_checks/e1_step4
NEW=$HOME/SimForge_rev3
SIF=$HOME/SimForge/containers/simforge_phase-14-canonical-routes.sif
A=$HOME/simforge_sweep_runs/analysis
C=$A/checks
mkdir -p "$C" "$A/audit_B0"
echo "job $SLURM_JOB_ID on $(hostname) at $(date); code commit $(cat "$NEW/SIMFORGE_COMMIT")"
python3 -u "$S/crosscheck_sweep.py" > "$C/crosscheck.txt" 2>&1
echo "cross-check rc=$? at $(date)"
for s in sweep_la_r10_005k_car sweep_chicago_r15_005k_car sweep_nyc_r20_005k_car; do
    python3 -u "$E1S/matsim_checks.py" "$HOME/simforge_sweep_runs/runs" "$s" 42 > "$C/matsim_checks_$s.txt" 2>&1
    echo "MATSim timing check $s rc=$? at $(date)"
done
for s in sweep_la_r10_005k_car sweep_la_r10_100k_car sweep_chicago_r15_005k_car sweep_chicago_r15_300k_car sweep_nyc_r20_005k_car sweep_nyc_r20_400k_car; do
    mkdir -p "$A/audit_B0/$s"
    ln -sfn "$(readlink -f "$A/roots/sumo/ladder_B0_sumo/$s")/sumo" "$A/audit_B0/$s/sumo"
    ln -sfn "$(readlink -f "$A/roots/matsim/ladder_B0_matsim/$s")/matsim" "$A/audit_B0/$s/matsim"
done
for seed in 42 46; do
    singularity exec --bind "$HOME/SimForge_sweep/scenarios:/workspace/SimForge/scenarios:ro" --bind "$NEW/evaluation:/workspace/SimForge/evaluation:ro" \
        --pwd /workspace/SimForge "$SIF" python -u -m evaluation.audit_fairness "$A/audit_B0" "$seed" > "$C/audit_B0_seed$seed.txt" 2>&1
    echo "audit seed $seed rc=$? at $(date)"
done
tail -n 3 "$C/crosscheck.txt"
grep -h -E "FAIRNESS AUDIT|\[FAIL\]|\[WARN\]" "$C"/audit_B0_seed*.txt
