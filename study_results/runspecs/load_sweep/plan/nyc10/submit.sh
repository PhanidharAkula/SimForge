#!/bin/bash
# NYC at 10 km (T-ITS revision, E2), one stage at a time, so each is seen working before the next starts.
#   bash ~/simforge_sweep_runs/plan/nyc10/submit.sh prewarm     # 1 job: routes for the four levels
#   bash ~/simforge_sweep_runs/plan/nyc10/submit.sh routecheck  # 1 job: route checks and the load measure
#   bash ~/simforge_sweep_runs/plan/nyc10/submit.sh main        # 6 jobs: SUMO at 50k on its own compiled network, MATSim at every level
#   bash ~/simforge_sweep_runs/plan/nyc10/submit.sh nets        # copy the 50k level's compiled network to one_net/nets/nyc10.net.xml
#   bash ~/simforge_sweep_runs/plan/nyc10/submit.sh onenet      # 6 jobs: SUMO at 5k-25k on that network
# Refuses a stage whose inputs are missing or differ, and any config and scenario that already has an output folder.
set -euo pipefail
W=$HOME/simforge_sweep_runs
STAGE=${1:?usage: submit.sh prewarm|routecheck|main|nets|onenet}
cd "$W"
LEVELS="5 10 25 50"  # 75k and 100k need gravity trips on this network, so they are dropped
REF=sweep_nyc_r10_050k_car
SUMO_MAIN="ladder_B0_sumo ladder_C1_sumo ladder_C2_sumo"
SUMO_C3A="ladder_C3a_sumo"
MATSIM="ladder_B0_matsim ladder_C2_matsim ladder_C3b_matsim ladder_C3a_matsim"

id() { printf "sweep_nyc_r10_%03dk_car" "$1"; }

bundles() {
    (cd "$HOME/SimForge_sweep/scenarios" && md5sum -c --quiet "$W/plan/nyc10/bundles_md5.txt") || { echo "NYC 10 km bundles differ from bundles_md5.txt; not submitting"; exit 1; }
}

routes() {  # 23 route-cache files from the sweep, plus NYC 10 km's four
    local n
    n=$(ls cache/canonical_routes/canonical_routes_*.jsonl | wc -l)
    [ "$n" -eq 27 ] || { echo "expected 27 route-cache files, found $n; not submitting"; exit 1; }
}

check() {  # root scenario configs
    local c
    for c in $3; do
        [ ! -e "$1/$c/$2" ] || { echo "$1/$c/$2 already exists; not submitting"; exit 1; }
    done
}

run_main() {  # name scenario configs cpus mem time keep_events
    local jid
    jid=$(sbatch --parsable --job-name="$1" --cpus-per-task="$4" --mem="$5" --time="$6" --export=ALL,SCENARIO="$2",CONFIGS="$3",KEEP_EVENTS="$7" plan/nyc10/run_main.sbatch)
    echo "$1 $jid"
}

run_onenet() {  # name scenario configs time
    local jid
    jid=$(cd one_net && sbatch --parsable --job-name="$1" --cpus-per-task=2 --mem=16G --time="$4" --export=ALL,SCENARIO="$2",CONFIGS="$3" "$W/plan/nyc10/run_onenet.sbatch")
    echo "$1 $jid"
}

case "$STAGE" in
prewarm)
    bundles
    scenarios=$(for k in $LEVELS; do printf '%s ' "$(id "$k")"; done)
    jid=$(sbatch --parsable --job-name=sweep_prewarm_nyc10 --time=04:00:00 --export=ALL,SCENARIOS="$scenarios" plan/jobs/prewarm.sbatch)
    echo "sweep_prewarm_nyc10 $jid"
    ;;
routecheck)
    routes
    jid=$(sbatch --parsable plan/nyc10/route_checks.sbatch)
    echo "route_checks_nyc10 $jid"
    ;;
main)
    bundles
    routes
    check runs "$REF" "$SUMO_MAIN $SUMO_C3A"
    for k in $LEVELS; do check runs "$(id "$k")" "$MATSIM"; done
    run_main "sweep_sumo_$REF" "$REF" "$SUMO_MAIN" 2 16G 06:00:00 0
    run_main "sweep_C3a_$REF" "$REF" "$SUMO_C3A" 2 16G 14:00:00 0
    for k in $LEVELS; do
        keep=0
        [ "$k" != 5 ] || keep=1
        run_main "sweep_matsim_$(id "$k")" "$(id "$k")" "$MATSIM" 4 16G 06:00:00 "$keep"
    done
    ;;
nets)
    cache=runs/ladder_B0_sumo/$REF/.cache/sumo
    [ -f "$cache/.prepared" ] || { echo "the 50k level's network isn't compiled yet; try again later"; exit 1; }
    [ ! -e one_net/nets/nyc10.net.xml ] || { echo "one_net/nets/nyc10.net.xml already exists; not copying"; exit 1; }
    cp "$cache/net.net.xml" one_net/nets/nyc10.net.xml
    [ "$(md5sum < "$cache/net.net.xml")" = "$(md5sum < one_net/nets/nyc10.net.xml)" ] || { echo "the copy differs from its source"; exit 1; }
    (cd one_net && md5sum nets/nyc10.net.xml | tee nets_md5_nyc10.txt)
    ;;
onenet)
    routes
    (cd one_net && md5sum -c --quiet nets_md5_nyc10.txt) || { echo "nyc10.net.xml differs from nets_md5_nyc10.txt; not submitting"; exit 1; }
    for k in 5 10 25; do check one_net/runs "$(id "$k")" "$SUMO_MAIN $SUMO_C3A"; done
    for k in 5 10 25; do
        t=06:00:00
        [ "$k" -gt 25 ] || t=02:00:00
        run_onenet "one_sumo_$(id "$k")" "$(id "$k")" "$SUMO_MAIN" "$t"
        run_onenet "one_C3a_$(id "$k")" "$(id "$k")" "$SUMO_C3A" 14:00:00
    done
    ;;
*)
    echo "usage: submit.sh prewarm|routecheck|main|nets|onenet"; exit 1
    ;;
esac
