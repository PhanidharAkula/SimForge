# Shared setup for the E1 rerun jobs on the regenerated bundles (sourced by the sbatch scripts).
# New code: ~/SimForge_rev2 (git archive of the commit in SIMFORGE_COMMIT, plus the two large
# bundles), bind-mounted over the code folders of the published container image, so the engines stay
# SUMO 1.26.0 / MATSim 15.0 / Java 17 exactly as in the published runs. Outputs, the route cache and
# logs go to ~/simforge_rev2_runs.
W=$HOME/simforge_rev2_runs
NEW=$HOME/SimForge_rev2
SIF=$HOME/SimForge/containers/simforge_phase-14-canonical-routes.sif
mkdir -p "$W/runs" "$W/cache" "$W/logs"
cd "$W"
RUN=(singularity exec
     --bind "$NEW/scenarios:/workspace/SimForge/scenarios:ro"
     --bind "$W/runs:/workspace/SimForge/runs"
     --bind "$W/cache:/workspace/SimForge/cache"
     --bind "$W/logs:/workspace/SimForge/logs"
     --bind "$W/plan:/workspace/plan:ro")
for d in adapters pipeline evaluation execution tools runspecs scripts visualization canonical; do
    RUN+=(--bind "$NEW/$d:/workspace/SimForge/$d:ro")
done
RUN+=(--pwd /workspace/SimForge "$SIF")
echo "job ${SLURM_JOB_ID:-local} on $(hostname) at $(date)"
echo "code commit $(cat "$NEW/SIMFORGE_COMMIT")"
echo "container $(sha256sum "$SIF" | cut -c1-64)"
