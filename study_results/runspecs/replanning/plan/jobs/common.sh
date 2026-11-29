# Shared setup for the MATSim replanning runs (T-ITS revision, E3), sourced by the sbatch script. Code: ~/SimForge_rev6, the export
# of commit f5a714d (E1 code plus the MATSim replanning options, their runspec whitelist, and the DTALite zone-id fix), over the code folders of
# the published container image. Bundles: ~/SimForge_rev3/scenarios, the E1 tiers. The route cache holds E1's nyc_10k and la_50k
# route files, copied by submit.sh, so the initial plans drive the shared routes. Outputs and logs go to ~/simforge_e3_runs.
W=$HOME/simforge_e3_runs
NEW=$HOME/SimForge_rev6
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
