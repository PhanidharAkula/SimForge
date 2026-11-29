#!/bin/bash
# NYC at 10 km (T-ITS revision, E2): run a list of SUMO configurations for one bundle on NYC 10 km's network (the 50k level's compiled
# net, one_net/nets/nyc10.net.xml), as ../one_net/run_configs.sbatch does, from nyc10/runspecs_onenet/.
# Submit from ~/simforge_sweep_runs/one_net with: sbatch --export=ALL,SCENARIO=<scenario_id>,CONFIGS="<runspec names>" ...
# Each configuration writes to one_net/runs/<config>/<scenario>/sumo/meso/seed_<N>/. The adapter still compiles the level's own net
# before each configuration, and --net-file then replaces it on SUMO's command line, so that own net and the connections file behind it
# are deleted once the configuration has finished.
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
    "${RUN[@]}" python -u -m execution.run_benchmark "/workspace/plan/nyc10/runspecs_onenet/$C.yaml" \
        --scenario "$SCENARIO" --output "runs/$C/$SCENARIO" \
        > "$O/logs/${C}_${SCENARIO}_${SLURM_JOB_ID}.log" 2>&1
    echo "$C finished rc=$? at $(date)"
    find "$O/runs/$C/$SCENARIO" -type f \( -name net.net.xml -o -name connections.con.xml \) -delete
done
