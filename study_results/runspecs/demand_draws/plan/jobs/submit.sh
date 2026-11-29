#!/bin/bash
# Submit the demand-robustness runs (T-ITS revision, E8) one stage at a time, so each is seen working before the next starts.
#   bash ~/simforge_e8_runs/plan/jobs/submit.sh prewarm      # 13 jobs: routes for each network and draw, and the anchor bundle
#   bash ~/simforge_e8_runs/plan/jobs/submit.sh routecheck   # 1 job: routes against draw 42, moves against the city nets, load
#   bash ~/simforge_e8_runs/plan/jobs/submit.sh anchor       # 2 jobs: LA 10k draw 42 B0 seed 42, one per engine, on the sweep's nets
#   The route checks found moves missing from the sweep's nets, so the design's fallback follows:
#   bash ~/simforge_e8_runs/plan/jobs/submit.sh nets         # 1 job: one net per city from all five draws (build_nets.py)
#   bash ~/simforge_e8_runs/plan/jobs/submit.sh draw42       # no job: copy draw 42's other 10 bundles and their route-cache files
#   bash ~/simforge_e8_runs/plan/jobs/submit.sh main         # 99 jobs: two per new bundle, and SUMO on each draw-42 level
# The anchor refuses to start unless the sweep's nets match nets_md5.txt and its route-cache file exists; main refuses unless the new
# nets match nets_e8/nets_e8_md5.txt and passed their checks and all 55 route-cache files exist. Every stage refuses a config and
# scenario that already has an output folder, so nothing gets overwritten.
set -euo pipefail
W=$HOME/simforge_e8_runs
STAGE=${1:?usage: submit.sh prewarm|routecheck|anchor|nets|draw42|main}
mkdir -p "$W/runs" "$W/logs" "$W/cache/canonical_routes"
cd "$W"

SUMO="ladder_B0_sumo ladder_C1_sumo ladder_C2_sumo"
MATSIM="ladder_B0_matsim ladder_C2_matsim"
SEEDS="43 44 45 46"
ANCHOR=sweep_la_r10_010k_car

ids() {  # city radius seed levels
    local k
    for k in $4; do printf "sweep_%s_r%s_%03dk_g%s_car " "$1" "$2" "$k" "$3"; done
}

ready() {  # number of route-cache files expected
    local routes
    (cd "$HOME/simforge_sweep_runs/one_net" && md5sum -c --quiet nets_md5.txt) || { echo "city nets differ from nets_md5.txt; not submitting"; exit 1; }
    routes=$(ls cache/canonical_routes/canonical_routes_*.jsonl | wc -l)
    [ "$routes" -ge "$1" ] || { echo "expected $1 route-cache files, found $routes; not submitting"; exit 1; }
}

ready_e8() {
    grep -q "^all checks passed" nets_e8/build_nets_checks.txt || { echo "the fallback nets have not passed their checks; not submitting"; exit 1; }
    (cd nets_e8 && md5sum -c --quiet nets_e8_md5.txt) || { echo "fallback nets differ from nets_e8_md5.txt; not submitting"; exit 1; }
    local routes
    routes=$(ls cache/canonical_routes/canonical_routes_*.jsonl | wc -l)
    [ "$routes" -eq 55 ] || { echo "expected 55 route-cache files, found $routes; not submitting"; exit 1; }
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

bundle() {  # scenario trips-in-thousands [sumo-only]
    local s=$1 k=$2 smem stime mmem mtime
    if [ "$k" -le 25 ]; then smem=16G; stime=02:00:00
    elif [ "$k" -le 100 ]; then smem=16G; stime=06:00:00
    else smem=32G; stime=1-00:00:00; fi
    if [ "$k" -le 100 ]; then mmem=16G; mtime=06:00:00; else mmem=64G; mtime=12:00:00; fi
    if [ "${3:-}" = sumo-only ]; then
        check "$s" "$SUMO"
        run "e8_sumo_$s" "$s" "$SUMO" 2 "$smem" "$stime" 0
        return
    fi
    check "$s" "$SUMO $MATSIM"
    run "e8_sumo_$s" "$s" "$SUMO" 2 "$smem" "$stime" 0
    run "e8_matsim_$s" "$s" "$MATSIM" 4 "$mmem" "$mtime" 0
}

DRAW42="sweep_la_r10_010k_car la_50k_car sweep_la_r10_100k_car sweep_chicago_r15_010k_car sweep_chicago_r15_050k_car sweep_chicago_r15_100k_car
sweep_chicago_r15_300k_car sweep_nyc_r20_010k_car sweep_nyc_r20_050k_car sweep_nyc_r20_100k_car sweep_nyc_r20_300k_car"

k_of() {  # trips in thousands of a draw-42 scenario id
    case "$1" in la_50k_car) echo 50 ;; *) echo "$1" | sed -E 's/.*_0*([0-9]+)k_car/\1/' ;; esac
}

case "$STAGE" in
prewarm)
    [ -d "$HOME/SimForge_e8/scenarios/$ANCHOR" ] || cp -r "$HOME/SimForge_sweep/scenarios/$ANCHOR" "$HOME/SimForge_e8/scenarios/"
    for s in $SEEDS; do
        prewarm "e8_prewarm_la_g$s" "$(ids la 10 "$s" "10 50 100")" 02:00:00          # 160,000 trips at about 230 per s
        prewarm "e8_prewarm_chicago_g$s" "$(ids chicago 15 "$s" "10 50 100 300")" 04:00:00   # 460,000 trips at about 160 per s
        prewarm "e8_prewarm_nyc_g$s" "$(ids nyc 20 "$s" "10 50 100 300")" 06:00:00       # 460,000 trips at about 87 per s
    done
    prewarm e8_prewarm_anchor "$ANCHOR" 01:00:00
    ;;
routecheck)
    sbatch --parsable --job-name=e8_route_checks --cpus-per-task=4 --mem=64G --time=06:00:00 plan/jobs/route_checks.sbatch
    ;;
anchor)
    ready 1
    check "$ANCHOR" "anchor_B0_sumo anchor_B0_matsim"
    run e8_anchor_sumo "$ANCHOR" anchor_B0_sumo 2 16G 02:00:00 1
    run e8_anchor_matsim "$ANCHOR" anchor_B0_matsim 4 16G 02:00:00 1
    ;;
nets)
    [ ! -e nets_e8/la.net.xml ] || { echo "nets_e8 already built; not submitting"; exit 1; }
    sbatch --parsable plan/jobs/build_nets.sbatch
    ;;
draw42)
    grep -q "^all checks passed" nets_e8/build_nets_checks.txt || { echo "build the nets first"; exit 1; }
    for s in $DRAW42; do
        if [ ! -d "$HOME/SimForge_e8/scenarios/$s" ]; then
            cp -r "$HOME/SimForge_sweep/scenarios/$s" "$HOME/SimForge_e8/scenarios/"
        fi
        (cd "$HOME/SimForge_sweep/scenarios/$s" && find . -type f | sort | xargs md5sum) > /tmp/e8_a_$$
        (cd "$HOME/SimForge_e8/scenarios/$s" && find . -type f | sort | xargs md5sum) > /tmp/e8_b_$$
        cmp -s /tmp/e8_a_$$ /tmp/e8_b_$$ || { echo "$s: copy differs from the sweep's bundle"; exit 1; }
        echo "$s: bundle copied and equal to the sweep's"
    done
    rm -f /tmp/e8_a_$$ /tmp/e8_b_$$
    while read -r s f root; do
        src="$HOME/simforge_sweep_runs/cache/canonical_routes/$f"
        [ "$root" = /workspace/sweep_cache/canonical_routes ] || src="cache/canonical_routes/$f"
        [ -e "cache/canonical_routes/$f" ] || cp "$src" cache/canonical_routes/
        # line 1 is a header with the time the routes were computed; the routes must be the same
        [ "$(tail -n +2 "$src" | md5sum)" = "$(tail -n +2 "cache/canonical_routes/$f" | md5sum)" ] \
            || { echo "$s: routes in $f differ from its source"; exit 1; }
        echo "$s: route-cache file $f in place, routes equal to the sweep's"
    done < nets_e8/draw42_cache_files.txt
    ls cache/canonical_routes/canonical_routes_*.jsonl | wc -l
    ;;
main)
    ready_e8
    for s in $DRAW42; do
        bundle "$s" "$(k_of "$s")" sumo-only
    done
    for s in $SEEDS; do
        for k in 10 50 100; do bundle "$(printf 'sweep_la_r10_%03dk_g%s_car' "$k" "$s")" "$k"; done
        for k in 10 50 100 300; do bundle "$(printf 'sweep_chicago_r15_%03dk_g%s_car' "$k" "$s")" "$k"; done
        for k in 10 50 100 300; do bundle "$(printf 'sweep_nyc_r20_%03dk_g%s_car' "$k" "$s")" "$k"; done
    done
    ;;
*)
    echo "usage: submit.sh prewarm|routecheck|anchor|nets|draw42|main"; exit 1
    ;;
esac
