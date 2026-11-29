#!/bin/bash
# Fill the route cache for a list of sweep bundles, so the engine jobs only ever read it. The cache file name is a hash of network,
# demand, feasible trips and algorithm, so the runs hit it whatever path or worker count they use. Each bundle logs its routing time.
# Submit with: sbatch --export=ALL,SCENARIOS="<scenario ids>" ...
#SBATCH --account=PMIU0110
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=24
#SBATCH --mem=64G
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
source "$HOME/simforge_sweep_runs/plan/jobs/common.sh"
echo "scenarios: $SCENARIOS"
"${RUN[@]}" python -u -c '
import logging, sys, time
from pathlib import Path
from adapters.common.canonical_routes import compute_canonical_routes_for_scenario
logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(message)s")
for s in sys.argv[1:]:
    t0 = time.monotonic()
    routes = compute_canonical_routes_for_scenario(
        scenario_dir=Path("scenarios") / s, workers=23,
        cache_root=Path("cache/canonical_routes"), supported_modes={"car"}, algorithm="fastest")
    print(s, len(routes), "routes in", round(time.monotonic() - t0, 1), "s", flush=True)
' $SCENARIOS
echo "prewarm finished rc=$? at $(date)"
