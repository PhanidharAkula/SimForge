#!/bin/bash
# Run one E3 follow-up configuration on la_50k, as E1's run_configs.sbatch does. Submit with submit.sh runs.
# Writes runs/<config>/la_50k_car/sumo/meso/seed_<N>/ and benchmark_results_<config>.json. The adapter's own compiled net and
# connections are deleted afterwards, since the run used the union net through --net-file, as in the sweep and E8.
#SBATCH --account=PMIU0110
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
source "$HOME/simforge_e3f_runs/plan/jobs/common.sh"
RUN+=(--bind "$W/inputs:/workspace/e3f:ro" --pwd /workspace/SimForge "$SIF")
echo "config $CONFIG"
md5sum inputs/routes_matsim_*.rou.xml inputs/la_50k_union.net.xml
"${RUN[@]}" python -u -m execution.run_benchmark "/workspace/plan/runspecs/$CONFIG.yaml" \
    --scenario la_50k_car --output "runs/$CONFIG/la_50k_car" > "logs/${CONFIG}_la_50k_car_${SLURM_JOB_ID}.log" 2>&1
echo "$CONFIG finished rc=$? at $(date)"
find "runs/$CONFIG/la_50k_car" -type f \( -name net.net.xml -o -name connections.con.xml \) -delete
