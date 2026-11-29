#!/bin/bash
# SUMO's sweep runs on one compiled net per network, one stage at a time, so each is seen working before the next starts.
#   bash ~/simforge_sweep_runs/plan/one_net/submit.sh nets     # copy the three nets, checked against their sources
#   bash ~/simforge_sweep_runs/plan/one_net/submit.sh anchor   # 2 jobs: repeats of two compiled-network test runs
#   bash ~/simforge_sweep_runs/plan/one_net/submit.sh main     # 42 jobs: two per level
# Refuses to start the engine stages without the three nets and all 23 route-cache files, and refuses any config and scenario that
# already has an output folder, so nothing gets overwritten by a second submission.
set -euo pipefail
W=$HOME/simforge_sweep_runs
O=$W/one_net
STAGE=${1:?usage: submit.sh nets|anchor|main}
mkdir -p "$O/runs" "$O/logs" "$O/nets"
cd "$O"

SUMO_MAIN="ladder_B0_sumo ladder_C1_sumo ladder_C2_sumo"
SUMO_C3A="ladder_C3a_sumo"
SCRIPT=$W/plan/one_net/run_configs.sbatch

copy_net() {  # city source
    [ ! -e "nets/$1.net.xml" ] || { echo "nets/$1.net.xml already exists; not copying"; exit 1; }
    cp "$2" "nets/$1.net.xml"
    [ "$(md5sum < "$2")" = "$(md5sum < "nets/$1.net.xml")" ] || { echo "nets/$1.net.xml differs from $2"; exit 1; }
    echo "nets/$1.net.xml from $2"
}

ready() {
    local routes
    [ "$(md5sum -c nets_md5.txt --quiet 2>/dev/null && echo ok)" = ok ] || { echo "nets differ from nets_md5.txt; not submitting"; exit 1; }
    routes=$(ls "$W"/cache/canonical_routes/canonical_routes_*.jsonl | wc -l)
    [ "$routes" -eq 23 ] || { echo "expected 23 route-cache files, found $routes; not submitting"; exit 1; }
}

check() {  # scenario configs
    local c
    for c in $2; do
        [ ! -e "runs/$c/$1" ] || { echo "runs/$c/$1 already exists; not submitting"; exit 1; }
    done
}

run() {  # name scenario configs mem time
    local id
    id=$(sbatch --parsable --job-name="$1" --cpus-per-task=2 --mem="$4" --time="$5" --export=ALL,SCENARIO="$2",CONFIGS="$3" "$SCRIPT")
    echo "$1 $id"
}

level() {  # scenario trips-in-thousands
    local s=$1 k=$2 mem time
    if [ "$k" -le 25 ]; then mem=16G; time=02:00:00
    elif [ "$k" -le 100 ]; then mem=16G; time=06:00:00
    else mem=32G; time=1-00:00:00; fi
    check "$s" "$SUMO_MAIN $SUMO_C3A"
    run "one_sumo_$s" "$s" "$SUMO_MAIN" "$mem" "$time"
    run "one_C3a_$s" "$s" "$SUMO_C3A" 16G 14:00:00
}

case "$STAGE" in
nets)
    copy_net la "$W/runs/ladder_B0_sumo/sweep_la_r10_100k_car/sumo/meso/seed_42/net.net.xml"
    copy_net chicago "$W/runs/ladder_B0_sumo/sweep_chicago_r15_300k_car/sumo/meso/seed_42/net.net.xml"
    copy_net nyc "$HOME/simforge_rev3_runs/runs/ladder_B0_sumo/nyc_500k_car/sumo/meso/seed_42/net.net.xml"
    md5sum nets/*.net.xml | tee nets_md5.txt
    ;;
anchor)
    ready
    check sweep_nyc_r20_005k_car anchor_B0_sumo
    check la_50k_car anchor_C3a_sumo
    run one_anchor_B0 sweep_nyc_r20_005k_car anchor_B0_sumo 16G 02:00:00
    run one_anchor_C3a la_50k_car anchor_C3a_sumo 16G 02:00:00
    ;;
main)
    ready
    for k in 5 10 25 75; do level "$(printf 'sweep_la_r10_%03dk_car' "$k")" "$k"; done
    level la_50k_car 50
    for k in 5 10 25 50 75 100 200; do level "$(printf 'sweep_chicago_r15_%03dk_car' "$k")" "$k"; done
    for k in 5 10 25 50 75 100 200 300 400; do level "$(printf 'sweep_nyc_r20_%03dk_car' "$k")" "$k"; done
    ;;
*)
    echo "usage: submit.sh nets|anchor|main"; exit 1
    ;;
esac
