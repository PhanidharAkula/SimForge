#!/bin/bash
# Submit the fixed-network sweep, one stage at a time, so each is seen working before the next starts.
#   bash ~/simforge_sweep_runs/plan/jobs/submit_all.sh prewarm   # 3 jobs: routes for LA, Chicago, NYC
#   bash ~/simforge_sweep_runs/plan/jobs/submit_all.sh anchor    # 2 jobs: la_50k B0 seed 42, one per engine
#   bash ~/simforge_sweep_runs/plan/jobs/submit_all.sh main      # 66 jobs: three per bundle
# Refuses to start the engine stages without all 23 route-cache files, and refuses any config and scenario that already has an output
# folder, so nothing gets overwritten by a second submission.
set -euo pipefail
cd "$HOME/simforge_sweep_runs"
STAGE=${1:?usage: submit_all.sh prewarm|anchor|main}
mkdir -p logs cache/canonical_routes

LA="5 10 25 75 100"
CHICAGO="5 10 25 50 75 100 200 300"
NYC="5 10 25 50 75 100 200 300 400"
SUMO_MAIN="ladder_B0_sumo ladder_C1_sumo ladder_C2_sumo"
SUMO_C3A="ladder_C3a_sumo"
MATSIM="ladder_B0_matsim ladder_C2_matsim ladder_C3b_matsim ladder_C3a_matsim"

ids() {  # city radius levels
    local k
    for k in $3; do printf "sweep_%s_r%s_%03dk_car " "$1" "$2" "$k"; done
}

route_files() {
    (ls cache/canonical_routes/canonical_routes_*.jsonl 2>/dev/null || true) | wc -l
}

check() {  # scenario configs
    local c
    for c in $2; do
        [ ! -e "runs/$c/$1" ] || { echo "runs/$c/$1 already exists; not submitting"; exit 1; }
    done
}

run() {  # name scenario configs cpus mem time keep_events
    local id
    id=$(sbatch --parsable --job-name="$1" --cpus-per-task="$4" --mem="$5" --time="$6" \
         --export=ALL,SCENARIO="$2",CONFIGS="$3",KEEP_EVENTS="$7" plan/jobs/run_configs.sbatch)
    echo "$1 $id"
}

prewarm() {  # name scenarios time
    local id
    id=$(sbatch --parsable --job-name="$1" --time="$3" --export=ALL,SCENARIOS="$2" plan/jobs/prewarm.sbatch)
    echo "$1 $id"
}

level() {  # city radius k
    local s="sweep_$1_r$2_$(printf %03d "$3")k_car" k=$3 mem time heap_mem heap_time keep=0
    if [ "$k" -le 25 ]; then mem=16G; time=02:00:00   # 16G because netconvert builds the whole network at every level
    elif [ "$k" -le 100 ]; then mem=16G; time=06:00:00
    else mem=32G; time=1-00:00:00; fi
    if [ "$k" -le 100 ]; then heap_mem=16G; heap_time=06:00:00
    elif [ "$k" -le 300 ]; then heap_mem=64G; heap_time=12:00:00
    else heap_mem=96G; heap_time=1-00:00:00; fi
    [ "$k" != 5 ] || keep=1
    check "$s" "$SUMO_MAIN $SUMO_C3A $MATSIM"
    run "sweep_sumo_$s" "$s" "$SUMO_MAIN" 2 "$mem" "$time" 0
    run "sweep_C3a_$s" "$s" "$SUMO_C3A" 2 16G 14:00:00 0
    run "sweep_matsim_$s" "$s" "$MATSIM" 4 "$heap_mem" "$heap_time" "$keep"
}

case "$STAGE" in
prewarm)
    for f in "$HOME"/simforge_rev3_runs/cache/canonical_routes/canonical_routes_*.jsonl; do
        if head -c 200 "$f" | grep -q '"trip_count":50000,'; then cp -n "$f" cache/canonical_routes/; fi
    done
    prewarm sweep_prewarm_la "la_50k_car $(ids la 10 "$LA")" 04:00:00            # 215,000 new trips at about 230 per s
    prewarm sweep_prewarm_chicago "$(ids chicago 15 "$CHICAGO")" 06:00:00        # 765,000 trips at about 160 per s
    prewarm sweep_prewarm_nyc "$(ids nyc 20 "$NYC")" 12:00:00                    # 1,165,000 trips at about 87 per s
    ;;
anchor)
    [ "$(route_files)" -eq 23 ] || { echo "expected 23 route-cache files, found $(route_files); not submitting"; exit 1; }
    check la_50k_car "anchor_B0_sumo anchor_B0_matsim"
    run sweep_anchor_sumo la_50k_car anchor_B0_sumo 2 16G 02:00:00 1
    run sweep_anchor_matsim la_50k_car anchor_B0_matsim 4 16G 02:00:00 1
    ;;
main)
    [ "$(route_files)" -eq 23 ] || { echo "expected 23 route-cache files, found $(route_files); not submitting"; exit 1; }
    for k in $LA; do level la 10 "$k"; done
    for k in $CHICAGO; do level chicago 15 "$k"; done
    for k in $NYC; do level nyc 20 "$k"; done
    ;;
*)
    echo "usage: submit_all.sh prewarm|anchor|main"; exit 1
    ;;
esac
