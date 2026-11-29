#!/bin/bash
# One E3 run: one runspec (row and seed) on one scenario. Submit with: sbatch --export=ALL,SCENARIO=<scenario_id>,SPEC=<runspec> ...
# Everything MATSim writes is kept (events and plans only at iterations 0 and 100, by the runspec's write_interval).
#SBATCH --account=PMIU0110
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
source "$HOME/simforge_e3_runs/plan/jobs/common.sh"
echo "scenario $SCENARIO; runspec $SPEC; cpus ${SLURM_CPUS_PER_TASK:-?}; mem ${SLURM_MEM_PER_NODE:-?} MB"
"${RUN[@]}" python -u -m execution.run_benchmark "/workspace/plan/runspecs/$SPEC.yaml" \
    --scenario "$SCENARIO" --output "runs/$SPEC/$SCENARIO" \
    > "logs/${SPEC}_${SCENARIO}_${SLURM_JOB_ID}.log" 2>&1
echo "harness finished rc=$? at $(date)"
tr "\r" "\n" < "logs/${SPEC}_${SCENARIO}_${SLURM_JOB_ID}.log" | grep -a -E "matsim +meso" | tail -2
d=$(ls -d runs/$SPEC/$SCENARIO/matsim/meso/seed_* 2>/dev/null | head -1)
[ -n "$d" ] && grep -a -E "lastIteration|maxAgentPlanMemorySize|ReRoute|ChangeExpBeta" "$d/config.xml" && tail -3 "$d/output/scorestats.txt" 2>/dev/null
