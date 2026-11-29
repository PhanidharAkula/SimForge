#!/bin/bash
# Submit the DTALite reruns (T-ITS revision, E5) in two stages, so the first is seen working before the rest start.
#   bash ~/simforge_dtalite_runs/plan/jobs/submit.sh first   # chicago_1k, seeds 42 and 43
#   bash ~/simforge_dtalite_runs/plan/jobs/submit.sh rest    # nyc_10k, la_50k, chicago_200k, nyc_500k
# Refuses any runspec that already has an output folder, so nothing gets overwritten by a second submission. Memory is about twice
# each tier's estimate from the zone count (149 bytes per zone pair); Cardinal charges cores in proportion to memory.
set -euo pipefail
cd "$HOME/simforge_dtalite_runs"
STAGE=${1:?usage: submit.sh first|rest}
mkdir -p logs

run() {  # spec scenario mem time
    [ ! -e "runs/$1" ] || { echo "runs/$1 already exists; not submitting"; exit 1; }
    local id
    id=$(sbatch --parsable --job-name="e5_$1" --cpus-per-task=8 --mem="$3" --time="$4" \
         --export=ALL,SCENARIO="$2",SPEC="$1" plan/jobs/run_dtalite.sbatch)
    echo "$1 $id"
}

case "$STAGE" in
first)
    run dtalite_chicago_1k chicago_1k_car 16G 02:00:00
    ;;
rest)
    run dtalite_nyc_10k nyc_10k_car 16G 04:00:00
    run dtalite_la_50k la_50k_car 64G 12:00:00
    run dtalite_chicago_200k chicago_200k_car 128G 1-00:00:00
    run dtalite_nyc_500k nyc_500k_car 460G 1-00:00:00
    ;;
*)
    echo "unknown stage $STAGE"; exit 1
    ;;
esac
