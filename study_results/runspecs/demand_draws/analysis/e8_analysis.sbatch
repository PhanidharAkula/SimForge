#!/bin/bash
# E8 analysis: run links, per-trip tables, metrics and ladder with E1's scripts unchanged (e8_tables.py, in the published container with the
# rev3 code mounted), the spread across the five draws and the readings (e8_spread.py, same container), and an independent
# recomputation of sample cells from the raw outputs (e8_crosscheck.py, host python). Read only on the runs, the bundles and the
# sweep's results; writes ~/simforge_e8_runs/analysis. Submit from ~/simforge_e8_runs/analysis: sbatch e8_analysis.sbatch
#SBATCH --account=PMIU0110
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=24
#SBATCH --mem=128G
#SBATCH --time=04:00:00
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
S=$HOME/simforge_e8_runs/analysis
E1S=$HOME/simforge_rev2_checks/e1_step4
NEW=$HOME/SimForge_rev3
SIF=$HOME/SimForge/containers/simforge_phase-14-canonical-routes.sif
cd "$S"
echo "job $SLURM_JOB_ID on $(hostname) at $(date); code commit $(cat "$NEW/SIMFORGE_COMMIT")"
echo "E1 scripts md5: extract $(md5sum "$E1S/extract.py" | cut -c1-32), metrics $(md5sum "$E1S/metrics.py" | cut -c1-32), ladder $(md5sum "$E1S/ladder.py" | cut -c1-32)"
md5sum e8_common.py e8_tables.py e8_spread.py e8_crosscheck.py
RUN=(singularity exec --bind "$E1S:/workspace/step4:ro")
for d in adapters pipeline evaluation; do
    RUN+=(--bind "$NEW/$d:/workspace/SimForge/$d:ro")
done
RUN+=("$SIF")
SINGULARITYENV_SIMFORGE_ROOT=/workspace/SimForge "${RUN[@]}" python -u "$S/e8_tables.py" 24 || { echo "tables failed rc=$? at $(date)"; exit 1; }
echo "tables finished at $(date)"
"${RUN[@]}" python -u "$S/e8_spread.py" "$S/e8_report_2026-11-28.txt" || { echo "spread failed rc=$? at $(date)"; exit 1; }
echo "spread finished at $(date)"
python3 -B "$S/e8_crosscheck.py" "$S/e8_crosscheck_2026-11-28.txt"
echo "crosscheck finished rc=$? at $(date)"
du -sh "$S"
