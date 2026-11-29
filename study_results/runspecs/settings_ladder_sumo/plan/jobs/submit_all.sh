#!/bin/bash
# Submit the E1 SUMO reruns with the route-connection fix: 13 jobs in two stages, so the fix is seen
# working on real runs before the long jobs start.
#   bash ~/simforge_rev3_runs/plan/jobs/submit_all.sh small   # 3 jobs: chicago_1k, nyc_10k (ladder, sensitivity)
#   bash ~/simforge_rev3_runs/plan/jobs/submit_all.sh large   # 10 jobs: la_50k, chicago_200k, nyc_500k
# Refuses to start without the five route-cache files, and refuses any config and scenario that
# already has an output folder, so nothing gets overwritten by a second submission.
set -euo pipefail
cd "$HOME/simforge_rev3_runs"
STAGE=${1:?usage: submit_all.sh small|large}
mkdir -p logs

N=$( (ls cache/canonical_routes/canonical_routes_*.jsonl 2>/dev/null || true) | wc -l)
[ "$N" = 5 ] || { echo "expected 5 route-cache files, found $N; not submitting"; exit 1; }

LADDER_ALL="ladder_B0_sumo ladder_C1_sumo ladder_C2_sumo ladder_C3a_sumo ladder_A2_sumo ladder_A3a_sumo"
LADDER_MAIN="ladder_B0_sumo ladder_C1_sumo ladder_C2_sumo ladder_A2_sumo"
SENS="sens_junction_sumo sens_tele60_sumo sens_tele900_sumo sens_eager_sumo"

check() {  # scenario configs
    local c
    for c in $2; do
        [ ! -e "runs/$c/$1" ] || { echo "runs/$c/$1 already exists; not submitting"; exit 1; }
    done
}

submit() {  # name scenario configs mem time
    local id
    id=$(sbatch --parsable --job-name="$1" --cpus-per-task=2 --mem="$4" --time="$5" \
         --export=ALL,SCENARIO="$2",CONFIGS="$3" plan/jobs/run_configs.sbatch)
    echo "$1 $id"
}

# Memory follows the rev2 peaks (sacct MaxRSS) with at least a factor of 2; Cardinal allocates cores
# in proportion to memory, so smaller requests charge fewer core hours. Time limits follow the rev2
# run times with room to spare; a job that holds C3a or A3a alone allows 5 seeds at the per-run
# timeout (la_50k 2 h, the large tiers 4 h) plus prep.
case "$STAGE" in
small)
    check chicago_1k_car "$LADDER_ALL"
    check nyc_10k_car "$LADDER_ALL"
    check nyc_10k_car "$SENS"
    submit rev3_ladder_chicago_1k_car chicago_1k_car "$LADDER_ALL" 8G 04:00:00   # rev2 4 min, 0.8 GB
    submit rev3_ladder_nyc_10k_car    nyc_10k_car    "$LADDER_ALL" 8G 12:00:00   # rev2 1 h 40 min, 1.1 GB
    submit rev3_sens_nyc_10k_car      nyc_10k_car    "$SENS"       8G 04:00:00   # rev2 1 min, 1.0 GB
    ;;
large)
    check la_50k_car "$LADDER_ALL"
    check chicago_200k_car "$LADDER_ALL"
    check nyc_500k_car "$LADDER_ALL"
    check nyc_500k_car "$SENS"
    submit rev3_ladder_main_la_50k_car     la_50k_car       "$LADDER_MAIN"    16G 12:00:00   # rev2 about 9 min, 3.7 GB
    submit rev3_ladder_C3a_la_50k_car      la_50k_car       ladder_C3a_sumo   16G 12:00:00   # rev2 5 h 40 min
    submit rev3_ladder_A3a_la_50k_car      la_50k_car       ladder_A3a_sumo   16G 12:00:00   # rev2 6 h 25 min, 2.4 GB
    submit rev3_ladder_main_chicago_200k_car chicago_200k_car "$LADDER_MAIN"  16G 12:00:00   # rev2 31 min, 5.9 GB
    submit rev3_ladder_C3a_chicago_200k_car chicago_200k_car ladder_C3a_sumo  16G 1-00:00:00 # rev2 14 h 14 min, 3.7 GB
    submit rev3_ladder_A3a_chicago_200k_car chicago_200k_car ladder_A3a_sumo  16G 1-00:00:00 # rev2 9 h 57 min, 4.0 GB
    submit rev3_ladder_main_nyc_500k_car   nyc_500k_car     "$LADDER_MAIN"    32G 1-00:00:00 # rev2 3 h 02 min, 14.1 GB
    submit rev3_ladder_C3a_nyc_500k_car    nyc_500k_car     ladder_C3a_sumo   48G 1-00:00:00 # rev2 20 h (all timed out), 15.5 GB
    submit rev3_ladder_A3a_nyc_500k_car    nyc_500k_car     ladder_A3a_sumo   48G 1-00:00:00 # rev2 20 h (all timed out), 15.7 GB
    submit rev3_sens_nyc_500k_car          nyc_500k_car     "$SENS"           32G 1-00:00:00 # rev2 3 h 35 min, 14.7 GB
    ;;
*)
    echo "usage: submit_all.sh small|large"; exit 1
    ;;
esac
