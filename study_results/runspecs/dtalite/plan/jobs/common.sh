# Shared setup for the DTALite reruns (T-ITS revision, E5), sourced by the sbatch script. Code: ~/SimForge_rev3, the export of commit
# aaeaa13 used by the E1 and sweep runs, bind-mounted over the code folders of the published container image, so DTALite stays
# path4gmns 0.10.0. Bundles: ~/SimForge_rev3/scenarios, the five tiers E1 ran. Outputs, cache and logs go to ~/simforge_dtalite_runs.
W=$HOME/simforge_dtalite_runs
NEW=${CODE:-$HOME/SimForge_rev3}  # CODE=$HOME/SimForge_rev4 for the zone-id fix (commit e52246b)
BUNDLES=$HOME/SimForge_rev3/scenarios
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
echo "cpu $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | sed 's/^ //')"
echo "code commit $(cat "$NEW/SIMFORGE_COMMIT")"
echo "container $(sha256sum "$SIF" | cut -c1-64)"
