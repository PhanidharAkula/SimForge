#!/bin/bash
# Fixed-network sweep (T-ITS revision, E2), NYC at 10 km: build its six bundles with the public generator, 3 at a time, with the same
# (75k and 100k turned out to need gravity trips and are dropped: bundle_checks_output_6levels_2026-11-07.txt)
# command as ../build_bundles.sh (seed 42, 06:00-10:00, cars only) at LA's trip counts.
# Run from the repo root: bash study_results/runspecs/load_sweep/plan/nyc10/build_bundles.sh <out dir>
set -u
OUT=$1
mkdir -p "$OUT/logs"
build() {
    thousands=$1
    id=$(printf "sweep_nyc_r10_%03dk_car" "$thousands")
    if [ -f "$OUT/$id/manifest.xml" ]; then echo "$id exists"; return 0; fi
    .venv/bin/python generate.py --city nyc --radius 10 --trips $((thousands * 1000)) --start-time 21600 --end-time 36000 --seed 42 --output "$OUT/$id" --id "$id" > "$OUT/logs/$id.log" 2>&1
    echo "$id rc=$? at $(date +%H:%M:%S)"
}
export -f build
export OUT
printf '%s\n' 100 75 50 25 10 5 | xargs -P 3 -L 1 bash -c 'build "$0"'
echo "all finished at $(date +%H:%M:%S)"
