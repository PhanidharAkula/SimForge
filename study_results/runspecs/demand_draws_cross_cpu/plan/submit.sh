#!/bin/bash
# Submit E8 stage E on one cluster, from that cluster's login node:
#   bash ~/simforge_e8_xplat/plan/submit.sh cardinal     (on Cardinal)
#   bash ~/simforge_e8_xplat/plan/submit.sh pitzer       (on Pitzer)
# Refuses if that cluster's run folders exist, so nothing is overwritten. The route-cache file is E1's for la_50k; its routes must
# equal the source's.
set -euo pipefail
CLUSTER=${1:?usage: submit.sh cardinal|pitzer}
W=$HOME/simforge_e8_xplat/$CLUSTER
F=canonical_routes_927ef5047454be208606141e85da7c703203d59541391897b1d202a210679610.jsonl
SRC=$HOME/simforge_rev3_runs/cache/canonical_routes/$F
mkdir -p "$W/cache/canonical_routes" "$W/logs"
for c in e8x_B0_sumo e8x_B0_matsim; do
    [ ! -e "$W/runs/$c/la_50k_car" ] || { echo "$W/runs/$c/la_50k_car exists; not submitting"; exit 1; }
done
[ -e "$W/cache/canonical_routes/$F" ] || cp "$SRC" "$W/cache/canonical_routes/"
[ "$(tail -n +2 "$SRC" | md5sum)" = "$(tail -n +2 "$W/cache/canonical_routes/$F" | md5sum)" ] || { echo "route-cache copy differs"; exit 1; }
cd "$W"
# both clusters' default partition (batch) is inactive; their cpu partitions hold the general nodes
sbatch --parsable --partition=cpu --job-name="e8x_$CLUSTER" --export=ALL,CLUSTER="$CLUSTER" "$HOME/simforge_e8_xplat/plan/run.sbatch"
