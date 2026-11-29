#!/bin/bash
# Run a list of E1 SUMO configurations for one scenario, one after another.
# Submit with: sbatch --export=ALL,SCENARIO=<scenario_id>,CONFIGS="<runspec names>" ...
# Each configuration writes to runs/<config>/<scenario>/<engine>/meso/seed_<N>/ and its own
# benchmark_results_<config>.json, so jobs never share an output folder.
#SBATCH --account=PMIU0110
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
source "$HOME/simforge_rev3_runs/plan/jobs/common.sh"
echo "scenario $SCENARIO; configs: $CONFIGS"
for C in $CONFIGS; do
    "${RUN[@]}" python -u -m execution.run_benchmark "/workspace/plan/runspecs/$C.yaml" \
        --scenario "$SCENARIO" --output "runs/$C/$SCENARIO" \
        > "logs/${C}_${SCENARIO}_${SLURM_JOB_ID}.log" 2>&1
    echo "$C finished rc=$? at $(date)"
done
