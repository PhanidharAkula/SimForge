#!/bin/bash
# Fixed-network sweep (T-ITS revision, E2), analysis step 3: the measures (metrics_sweep.py) inside the published container with the rev3 evaluation code mounted. Reads ~/simforge_sweep_runs/analysis and writes its results/. Submit from ~/simforge_sweep_runs/sweep_analysis: sbatch metrics_job.sbatch
#SBATCH --account=PMIU0110
#SBATCH --job-name=sweep_metrics
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=04:00:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err
set -uo pipefail
S=$HOME/simforge_sweep_runs/sweep_analysis
E1S=$HOME/simforge_rev2_checks/e1_step4
NEW=$HOME/SimForge_rev3
SIF=$HOME/SimForge/containers/simforge_phase-14-canonical-routes.sif
echo "job $SLURM_JOB_ID on $(hostname) at $(date); code commit $(cat "$NEW/SIMFORGE_COMMIT")"
echo "E1's metrics.py md5 $(md5sum "$E1S/metrics.py" | cut -c1-32); ladder.py md5 $(md5sum "$E1S/ladder.py" | cut -c1-32)"
SINGULARITYENV_SIMFORGE_ROOT=/workspace/SimForge singularity exec --bind "$E1S:/workspace/step4:ro" \
    --bind "$NEW/evaluation:/workspace/SimForge/evaluation:ro" "$SIF" python -u "$S/metrics_sweep.py"
echo "metrics finished rc=$? at $(date)"
