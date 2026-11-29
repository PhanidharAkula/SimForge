# E8 stage E, cross-platform reproducibility: la_50k B0 seed 42, SUMO and MATSim, the same container image and code on Cardinal and
# Pitzer (both OSC, shared home directory). Code ~/SimForge_rev3 (aaeaa13), E1's la_50k bundle and route-cache file. Outputs under
# ~/simforge_e8_xplat/<cluster>, so no earlier folder is touched. Sourced by run.sbatch with CLUSTER set.
C=${CLUSTER:?set CLUSTER to cardinal or pitzer}
W=$HOME/simforge_e8_xplat/$C
NEW=$HOME/SimForge_rev3
SIF=$HOME/SimForge/containers/simforge_phase-14-canonical-routes.sif
mkdir -p "$W/runs" "$W/cache/canonical_routes" "$W/logs"
cd "$W"
RUN=(singularity exec
     --bind "$NEW/scenarios:/workspace/SimForge/scenarios:ro"
     --bind "$W/runs:/workspace/SimForge/runs"
     --bind "$W/cache:/workspace/SimForge/cache"
     --bind "$W/logs:/workspace/SimForge/logs"
     --bind "$HOME/simforge_e8_xplat/plan:/workspace/plan:ro")
for d in adapters pipeline evaluation execution tools runspecs scripts visualization canonical; do
    RUN+=(--bind "$NEW/$d:/workspace/SimForge/$d:ro")
done
RUN+=(--pwd /workspace/SimForge "$SIF")
echo "job ${SLURM_JOB_ID:-local} on $(hostname) ($C) at $(date)"
echo "cpu: $(lscpu | grep 'Model name' | sed 's/.*: *//')"
echo "code commit $(cat "$NEW/SIMFORGE_COMMIT")"
echo "container $(sha256sum "$SIF" | cut -c1-64)"
