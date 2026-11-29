#!/bin/bash
# Fixed-network demand sweep (T-ITS revision, E2): build the 22 new bundles with the public generator, 4 at a time.
# Run from the repo root: bash study_results/runspecs/load_sweep/plan/build_bundles.sh <out dir>
# Levels that already exist are not rebuilt: la_50k_car is LA at 50,000 trips and nyc_500k_car is NYC at 500,000.
set -u
OUT=$1
mkdir -p "$OUT/logs"
build() {
    city=$1; radius=$2; thousands=$3
    id=$(printf "sweep_%s_r%s_%03dk_car" "$city" "$radius" "$thousands")
    if [ -f "$OUT/$id/manifest.xml" ]; then echo "$id exists"; return 0; fi
    .venv/bin/python generate.py --city "$city" --radius "$radius" --trips $((thousands * 1000)) --start-time 21600 --end-time 36000 --seed 42 --output "$OUT/$id" --id "$id" > "$OUT/logs/$id.log" 2>&1
    echo "$id rc=$? at $(date +%H:%M:%S)"
}
export -f build
export OUT
{
    for t in 5 10 25 75 100; do echo "la 10 $t"; done
    for t in 5 10 25 50 75 100 200 300; do echo "chicago 15 $t"; done
    for t in 5 10 25 50 75 100 200 300 400; do echo "nyc 20 $t"; done
} | xargs -P 4 -L 1 bash -c 'build "$0" "$1" "$2"'
echo "all finished at $(date +%H:%M:%S)"
