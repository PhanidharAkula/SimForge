#!/bin/bash
# Run a list of SUMO configurations for one bundle on its network's net, one after another.
# Submit from ~/simforge_sweep_runs/one_net with: sbatch --export=ALL,SCENARIO=<scenario_id>,CONFIGS="<runspec names>" ...
# Each configuration writes to one_net/runs/<config>/<scenario>/sumo/meso/seed_<N>/. The adapter still compiles the level's own net
# before each configuration, and --net-file then replaces it on SUMO's command line. So that nothing in the folder can be mistaken for
# the net SUMO loaded, that own net and the connections file behind it are deleted once the configuration has finished.
#SBATCH --account=PMIU0110
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
source "$HOME/simforge_sweep_runs/plan/one_net/common.sh"
echo "scenario $SCENARIO; configs: $CONFIGS"
for C in $CONFIGS; do
    "${RUN[@]}" python -u -m execution.run_benchmark "/workspace/plan/one_net/runspecs/$C.yaml" \
        --scenario "$SCENARIO" --output "runs/$C/$SCENARIO" \
        > "$O/logs/${C}_${SCENARIO}_${SLURM_JOB_ID}.log" 2>&1
    echo "$C finished rc=$? at $(date)"
    find "$O/runs/$C/$SCENARIO" -type f \( -name net.net.xml -o -name connections.con.xml \) -delete
done
