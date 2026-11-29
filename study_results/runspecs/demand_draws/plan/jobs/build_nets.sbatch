#!/bin/bash
# E8, the design's fallback (../build_nets.py): one SUMO net per city from all five draws' routes at its largest E8 level, built and
# checked with the SUMO adapter's own functions, read-only on bundles and route caches. Output: ~/simforge_e8_runs/nets_e8.
#SBATCH --account=PMIU0110
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --mem=160G
#SBATCH --time=04:00:00
#SBATCH --job-name=e8_build_nets
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
export NETS_E8_MODE=rw
source "$HOME/simforge_e8_runs/plan/jobs/common.sh"
"${RUN[@]}" python -u /workspace/plan/build_nets.py 12
rc=$?
echo "build_nets finished rc=$rc at $(date)"
[ "$rc" -eq 0 ] && (cd nets_e8 && md5sum la.net.xml chicago.net.xml nyc.net.xml | tee nets_e8_md5.txt)
