# Shared setup for the fixed-network sweep (sourced by the sbatch scripts). Code: ~/SimForge_rev3, the same export of commit aaeaa13
# as the E1 SUMO runs, bind-mounted over the code folders of the published container image, so the engines stay SUMO 1.26.0, MATSim
# 15.0 and Java 17. Bundles: ~/SimForge_sweep/scenarios. Outputs, the route cache and logs go to ~/simforge_sweep_runs.
W=$HOME/simforge_sweep_runs
NEW=$HOME/SimForge_rev3
BUNDLES=$HOME/SimForge_sweep/scenarios
SIF=$HOME/SimForge/containers/simforge_phase-14-canonical-routes.sif
mkdir -p "$W/runs" "$W/cache" "$W/logs"
cd "$W"
RUN=(singularity exec
     --bind "$BUNDLES:/workspace/SimForge/scenarios:ro"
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
