#!/bin/bash
# Submit the eight E3 runs (2 rows x 2 seeds x 2 tiers), each its own job. Copies E1's nyc_10k and la_50k route files into this run
# folder's cache first, and refuses any runspec and scenario that already has an output folder.
#   bash ~/simforge_e3_runs/plan/jobs/submit.sh
set -euo pipefail
W=$HOME/simforge_e3_runs
cd "$W"
mkdir -p logs cache/canonical_routes
for f in "$HOME"/simforge_rev3_runs/cache/canonical_routes/canonical_routes_*.jsonl; do
    if head -c 200 "$f" | grep -q -E '"trip_count":(10000|50000),'; then cp -n "$f" cache/canonical_routes/; fi
done
n=$(for f in cache/canonical_routes/canonical_routes_*.jsonl; do head -c 200 "$f"; echo; done | grep -c -E '"trip_count":(10000|50000),')
[ "$n" -eq 2 ] || { echo "expected the nyc_10k and la_50k route files, found $n; not submitting"; exit 1; }
for spec in e3_B0_matsim_s42 e3_B0_matsim_s43 e3_C2_matsim_s42 e3_C2_matsim_s43; do
    for scen in nyc_10k_car la_50k_car; do
        [ ! -e "runs/$spec/$scen" ] || { echo "runs/$spec/$scen already exists; not submitting"; exit 1; }
        if [ "$scen" = nyc_10k_car ]; then t=04:00:00; else t=08:00:00; fi
        id=$(sbatch --parsable --job-name="${spec}_${scen%_car}" --cpus-per-task=6 --mem=24G --time="$t" \
             --export=ALL,SCENARIO="$scen",SPEC="$spec" plan/jobs/run_e3.sbatch)
        echo "$spec $scen $id"
    done
done
