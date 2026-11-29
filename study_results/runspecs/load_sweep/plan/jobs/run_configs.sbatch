#!/bin/bash
# Run a list of sweep configurations for one bundle, one after another.
# Submit with: sbatch --export=ALL,SCENARIO=<scenario_id>,CONFIGS="<runspec names>",KEEP_EVENTS=<0|1> ...
# Each configuration writes to runs/<config>/<scenario>/<engine>/meso/seed_<N>/ and its own benchmark_results_<config>.json, so jobs
# never share an output folder. With KEEP_EVENTS=0, MATSim's two event files are deleted once a configuration has finished: the
# sweep's measures come from output_trips and the leg histogram, and these two files are about 90% of a MATSim run's size.
#SBATCH --account=PMIU0110
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
source "$HOME/simforge_sweep_runs/plan/jobs/common.sh"
echo "scenario $SCENARIO; configs: $CONFIGS; keep events: $KEEP_EVENTS"
for C in $CONFIGS; do
    "${RUN[@]}" python -u -m execution.run_benchmark "/workspace/plan/runspecs/$C.yaml" \
        --scenario "$SCENARIO" --output "runs/$C/$SCENARIO" \
        > "logs/${C}_${SCENARIO}_${SLURM_JOB_ID}.log" 2>&1
    echo "$C finished rc=$? at $(date)"
    if [ "$KEEP_EVENTS" = 0 ]; then
        find "runs/$C/$SCENARIO" -type f \( -name output_events.xml.gz -o -name 0.events.xml.gz \) -delete
    fi
done
