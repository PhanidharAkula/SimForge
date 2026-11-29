# Shared setup for SUMO's sweep runs on one compiled net per network (sourced by the sbatch script). Same code export, container,
# bundles and route cache as the main stage (../jobs/common.sh). Outputs and logs go to ~/simforge_sweep_runs/one_net, so the main
# stage's folders are not touched, and the three nets are mounted read-only at /workspace/nets.
W=$HOME/simforge_sweep_runs
O=$W/one_net
NEW=$HOME/SimForge_rev3
BUNDLES=$HOME/SimForge_sweep/scenarios
SIF=$HOME/SimForge/containers/simforge_phase-14-canonical-routes.sif
mkdir -p "$O/runs" "$O/logs"
cd "$O"
RUN=(singularity exec
     --bind "$BUNDLES:/workspace/SimForge/scenarios:ro"
     --bind "$O/runs:/workspace/SimForge/runs"
     --bind "$W/cache:/workspace/SimForge/cache"
     --bind "$O/logs:/workspace/SimForge/logs"
     --bind "$O/nets:/workspace/nets:ro"
     --bind "$W/plan:/workspace/plan:ro")
for d in adapters pipeline evaluation execution tools runspecs scripts visualization canonical; do
    RUN+=(--bind "$NEW/$d:/workspace/SimForge/$d:ro")
done
RUN+=(--pwd /workspace/SimForge "$SIF")
echo "job ${SLURM_JOB_ID:-local} on $(hostname) at $(date)"
echo "code commit $(cat "$NEW/SIMFORGE_COMMIT")"
echo "container $(sha256sum "$SIF" | cut -c1-64)"
