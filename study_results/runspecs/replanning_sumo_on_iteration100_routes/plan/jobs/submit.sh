#!/bin/bash
# Submit the E3 follow-up one stage at a time, so each is checked before the next:
#   bash ~/simforge_e3f_runs/plan/jobs/submit.sh build   # 1 job: route files and the union net; read inputs/build_checks.txt
#   bash ~/simforge_e3f_runs/plan/jobs/submit.sh runs    # 6 jobs, one per configuration
# Every stage refuses a configuration that already has an output folder, so nothing gets overwritten.
set -euo pipefail
W=$HOME/simforge_e3f_runs
STAGE=${1:?usage: submit.sh build|runs}
CACHE=canonical_routes_927ef5047454be208606141e85da7c703203d59541391897b1d202a210679610.jsonl  # la_50k, E1's
CONFIGS="e3f_B0_sumo_shared e3f_C2_sumo_shared e3f_B0_sumo_matsim42 e3f_B0_sumo_matsim43 e3f_C2_sumo_matsim42 e3f_C2_sumo_matsim43"
mkdir -p "$W/runs" "$W/logs" "$W/cache/canonical_routes" "$W/inputs"
cd "$W"
case "$STAGE" in
build)
    [ -e "cache/canonical_routes/$CACHE" ] || cp "$HOME/simforge_rev3_runs/cache/canonical_routes/$CACHE" cache/canonical_routes/
    cmp "cache/canonical_routes/$CACHE" "$HOME/simforge_rev3_runs/cache/canonical_routes/$CACHE"
    sbatch --parsable plan/jobs/build_inputs.sbatch
    ;;
runs)
    grep -q "union moves missing from it 0 " inputs/build_checks.txt || { echo "build checks not passed; not submitting"; exit 1; }
    for C in $CONFIGS; do
        [ ! -e "runs/$C/la_50k_car" ] || { echo "runs/$C/la_50k_car already exists; not submitting"; exit 1; }
    done
    for C in $CONFIGS; do
        echo "$C $(sbatch --parsable --job-name="$C" --export=ALL,CONFIG="$C" plan/jobs/run_configs.sbatch)"
    done
    ;;
*)
    echo "usage: submit.sh build|runs"; exit 1
    ;;
esac
