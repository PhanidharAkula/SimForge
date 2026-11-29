#!/bin/bash
# Run a list of E8 configurations for one bundle, one after another (the sweep's run_configs.sbatch, with E8's folders).
# Submit with: sbatch --export=ALL,SCENARIO=<scenario_id>,CONFIGS="<runspec names>",KEEP_EVENTS=<0|1> ...
# Each configuration writes to runs/<config>/<scenario>/<engine>/meso/seed_42/ and its own benchmark_results_<config>.json. With
# KEEP_EVENTS=0, MATSim's two event files are deleted once a configuration has finished, as in the sweep; with SUMO, the adapter's
# own compiled net and connections are deleted, since the run used the city's net through --net-file.
#SBATCH --account=PMIU0110
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
source "$HOME/simforge_e8_runs/plan/jobs/common.sh"
echo "scenario $SCENARIO; configs: $CONFIGS; keep events: $KEEP_EVENTS"
for C in $CONFIGS; do
    "${RUN[@]}" python -u -m execution.run_benchmark "/workspace/plan/runspecs/$C.yaml" \
        --scenario "$SCENARIO" --output "runs/$C/$SCENARIO" \
        > "logs/${C}_${SCENARIO}_${SLURM_JOB_ID}.log" 2>&1
    echo "$C finished rc=$? at $(date)"
    if [ "$KEEP_EVENTS" = 0 ]; then
        find "runs/$C/$SCENARIO" -type f \( -name output_events.xml.gz -o -name 0.events.xml.gz \) -delete
    fi
    find "runs/$C/$SCENARIO" -type f \( -name net.net.xml -o -name connections.con.xml \) -delete
done
