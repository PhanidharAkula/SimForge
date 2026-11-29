# Shared setup for the E3 follow-up (T-ITS revision, R2.1): SUMO on MATSim's replanned routes at la_50k, sourced by the sbatch
# scripts. Code: ~/SimForge_rev3, the export of commit aaeaa13 that E1's SUMO runs used, bind-mounted over the code folders of the
# published container image; E1's bundles. Outputs, the route cache, logs and the built inputs go to ~/simforge_e3f_runs, so no
# earlier folder is touched. Each sbatch script adds its own binds and then the image.
W=$HOME/simforge_e3f_runs
NEW=$HOME/SimForge_rev3
SIF=$HOME/SimForge/containers/simforge_phase-14-canonical-routes.sif
mkdir -p "$W/runs" "$W/cache" "$W/logs" "$W/inputs"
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
echo "job ${SLURM_JOB_ID:-local} on $(hostname) at $(date)"
echo "code commit $(cat "$NEW/SIMFORGE_COMMIT")"
echo "container $(sha256sum "$SIF" | cut -c1-64)"
