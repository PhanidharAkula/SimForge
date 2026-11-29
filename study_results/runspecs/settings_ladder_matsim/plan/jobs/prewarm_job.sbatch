#!/bin/bash
# T-ITS revision (2026-10-20): fill the canonical-routes cache with the fastest free-flow routes of
# commit 79604b9 for all five car-only bundles, so the E1 engine jobs only ever read it. Same layout
# as the rerun jobs: code and bundles from ~/SimForge_rev2 mounted read-only over the published
# container, cache in ~/simforge_rev2_runs/cache (the folder the rerun jobs will mount). The cache file
# name is a hash of network, demand, feasible trips and algorithm, so the runs hit it whatever path or
# worker count they use. Each scenario logs a cache hit or miss and the routing time.
#SBATCH --account=PMIU0110
#SBATCH --job-name=rev2_prewarm_routes
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=24
#SBATCH --mem=64G
#SBATCH --time=24:00:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err
set -uo pipefail
SIF=$HOME/SimForge/containers/simforge_phase-14-canonical-routes.sif
NEW=$HOME/SimForge_rev2
W=$HOME/simforge_rev2_runs
mkdir -p "$W/cache"
echo "job $SLURM_JOB_ID on $(hostname) at $(date)"
echo "code commit $(cat "$NEW/SIMFORGE_COMMIT")"
echo "container $(sha256sum "$SIF" | cut -c1-64)"
RUN=(singularity exec
     --bind "$NEW/scenarios:/workspace/SimForge/scenarios:ro"
     --bind "$W/cache:/workspace/SimForge/cache")
for d in adapters pipeline evaluation execution tools runspecs scripts visualization canonical; do
    RUN+=(--bind "$NEW/$d:/workspace/SimForge/$d:ro")
done
RUN+=(--pwd /workspace/SimForge "$SIF")
"${RUN[@]}" python -u -c '
import logging, time
from pathlib import Path
from adapters.common.canonical_routes import compute_canonical_routes_for_scenario
logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(message)s")
for s in ["chicago_1k_car", "nyc_10k_car", "la_50k_car", "chicago_200k_car", "nyc_500k_car"]:
    t0 = time.monotonic()
    routes = compute_canonical_routes_for_scenario(
        scenario_dir=Path("scenarios") / s, workers=23,
        cache_root=Path("cache/canonical_routes"), supported_modes={"car"}, algorithm="fastest")
    print(s, len(routes), "routes in", round(time.monotonic() - t0, 1), "s", flush=True)
'
echo "prewarm finished rc=$? at $(date)"
ls -la "$W/cache/canonical_routes"
