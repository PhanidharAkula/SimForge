#!/bin/bash
# One DTALite tier (T-ITS revision, E5). Submit with: sbatch --export=ALL,SCENARIO=<scenario_id>,SPEC=<runspec name> ...
# A side loop stamps the wall-clock time of every assignment iteration DTALite logs, as in the 2026-09-28 la_50k check, so the
# per-iteration cost is known even if a run does not finish. At the end the job prints the md5 of each seed's agent.csv and
# link_performance.csv (repeatability) and the zone count DTALite reports.
#SBATCH --account=PMIU0110
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
source "$HOME/simforge_dtalite_runs/plan/jobs/common.sh"
echo "scenario $SCENARIO; runspec $SPEC; cpus ${SLURM_CPUS_PER_TASK:-?}; mem ${SLURM_MEM_PER_NODE:-?} MB"
OUTDIR="runs/$SPEC/$SCENARIO"
STAMPS="logs/${SPEC}_iterations_${SLURM_JOB_ID}.txt"
(
    last=""
    while true; do
        f=$(ls -t "$OUTDIR"/dtalite/meso/seed_*/log_main.txt 2>/dev/null | head -1)
        if [ -n "$f" ]; then
            cur=$(grep -a -E "Current iteration number|Traffic assignment completes|Done!" "$f" | tail -1)
            if [ -n "$cur" ] && [ "$f $cur" != "$last" ]; then echo "$(date '+%F %T') $f $cur" >> "$STAMPS"; last="$f $cur"; fi
        fi
        sleep 30
    done
) &
MON=$!
"${RUN[@]}" python -u -m execution.run_benchmark "/workspace/plan/runspecs/$SPEC.yaml" \
    --scenario "$SCENARIO" --output "$OUTDIR" \
    > "logs/${SPEC}_${SLURM_JOB_ID}.log" 2>&1
echo "harness finished rc=$? at $(date)"
kill $MON 2>/dev/null
cat "$STAMPS" 2>/dev/null
tr "\r" "\n" < "logs/${SPEC}_${SLURM_JOB_ID}.log" | grep -a -E "dtalite +meso" | tail -4
for f in "$OUTDIR"/dtalite/meso/seed_*/agent.csv "$OUTDIR"/dtalite/meso/seed_*/link_performance.csv; do
    [ -f "$f" ] && md5sum "$f"
done
for f in "$OUTDIR"/dtalite/meso/seed_*/log_main.txt; do
    [ -f "$f" ] && echo "$f: $(grep -a -m1 'number of zones' "$f")"
done
