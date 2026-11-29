#!/bin/bash
# Fixed-network sweep (T-ITS revision, E2), analysis steps 1 and 2: link the runs (make_roots.py), then the per-trip tables (extract_sweep.py) inside the published container with the rev3 code mounted. Runs are read only; output goes to ~/simforge_sweep_runs/analysis. Submit from ~/simforge_sweep_runs/sweep_analysis: sbatch extract_job.sbatch
#SBATCH --account=PMIU0110
#SBATCH --job-name=sweep_extract
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=28
#SBATCH --mem=128G
#SBATCH --time=04:00:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err
set -uo pipefail
S=$HOME/simforge_sweep_runs/sweep_analysis
E1S=$HOME/simforge_rev2_checks/e1_step4
NEW=$HOME/SimForge_rev3
SIF=$HOME/SimForge/containers/simforge_phase-14-canonical-routes.sif
echo "job $SLURM_JOB_ID on $(hostname) at $(date); code commit $(cat "$NEW/SIMFORGE_COMMIT")"
echo "E1's extract.py md5 $(md5sum "$E1S/extract.py" | cut -c1-32)"
python3 -u "$S/make_roots.py" || exit 1
singularity exec --bind "$E1S:/workspace/step4:ro" --bind "$NEW/adapters:/workspace/SimForge/adapters:ro" \
    --bind "$NEW/pipeline:/workspace/SimForge/pipeline:ro" "$SIF" python -u "$S/extract_sweep.py" 24
echo "extract finished rc=$? at $(date)"
du -sh "$HOME/simforge_sweep_runs/analysis"
