# Shared setup for the demand-robustness runs (T-ITS revision, E8), sourced by the sbatch scripts. Code: ~/SimForge_rev3, the export
# of commit aaeaa13 used by E1 and the sweep, bind-mounted over the code folders of the published container image. Bundles: the 44
# new draws in ~/SimForge_e8/scenarios. The sweep's one compiled net per city is mounted read-only at /workspace/nets (the anchor runs on it).
# Outputs, the route cache and logs go to ~/simforge_e8_runs, so no earlier folder is touched. The sweep's bundles and route cache are
# mounted read-only too, for the checks against draw 42. The design's fallback nets (build_nets.py) are mounted at /workspace/nets_e8,
# read-only unless NETS_E8_MODE=rw (the job that builds them).
W=$HOME/simforge_e8_runs
NEW=$HOME/SimForge_rev3
BUNDLES=$HOME/SimForge_e8/scenarios
SIF=$HOME/SimForge/containers/simforge_phase-14-canonical-routes.sif
mkdir -p "$W/runs" "$W/cache" "$W/logs" "$W/nets_e8"
cd "$W"
RUN=(singularity exec
     --bind "$BUNDLES:/workspace/SimForge/scenarios:ro"
     --bind "$W/runs:/workspace/SimForge/runs"
     --bind "$W/cache:/workspace/SimForge/cache"
     --bind "$W/logs:/workspace/SimForge/logs"
     --bind "$W/plan:/workspace/plan:ro"
     --bind "$HOME/simforge_sweep_runs/one_net/nets:/workspace/nets:ro"
     --bind "$HOME/SimForge_sweep/scenarios:/workspace/sweep_scenarios:ro"
     --bind "$HOME/simforge_sweep_runs/cache:/workspace/sweep_cache:ro"
     --bind "$W/nets_e8:/workspace/nets_e8:${NETS_E8_MODE:-ro}")
for d in adapters pipeline evaluation execution tools runspecs scripts visualization canonical; do
    RUN+=(--bind "$NEW/$d:/workspace/SimForge/$d:ro")
done
RUN+=(--pwd /workspace/SimForge "$SIF")
echo "job ${SLURM_JOB_ID:-local} on $(hostname) at $(date)"
echo "code commit $(cat "$NEW/SIMFORGE_COMMIT")"
echo "container $(sha256sum "$SIF" | cut -c1-64)"
