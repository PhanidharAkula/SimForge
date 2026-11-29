#!/bin/bash
# Platform check, architectures: chicago_1k at the baseline, seed 42, MATSim and DTALite, run with the code of commit aaeaa13
# on macOS arm64 (Apple Silicon), then compared with the published runs made on Cardinal (x86_64) in the container.
# SUMO is not run: its network compiler does not build chicago_1k on Apple Silicon.
#
# Run from a checkout of commit aaeaa13 (git worktree add <dir> aaeaa13), with lib/matsim-15.0/matsim-15.0.jar present
# (md5 8e7a89ae80b025a4d107844650b1e5c7, as in the image), the project's virtual environment (path4gmns 0.10.0), and an arm64
# Java first on PATH (here Homebrew's OpenJDK 23.0.2). PUB holds the two published files copied from the cluster:
#   ~/simforge_rev2_runs/runs/ladder_B0_matsim/chicago_1k_car/matsim/meso/seed_42/output/output_trips.csv.gz
#   ~/simforge_dtalite_runs/runs/dtalite_chicago_1k/chicago_1k_car/dtalite/meso/seed_42/agent.csv
#   bash mac_run.sh <path to study_results/platform_check> <PUB folder>
set -euo pipefail
PC="$1"; PUB="$2"
echo "$(uname -sm), macOS $(sw_vers -productVersion); $(java -version 2>&1 | head -1); code $(git rev-parse --short HEAD)"
sed 's/la_50k/chicago_1k/g; s/pc_B0_matsim/pc_mac_matsim/; s/timeout_s: 7200/timeout_s: 3600/' "$PC/pc_B0_matsim.yaml" > pc_mac_matsim.yaml
sed 's/la_50k/chicago_1k/g; s/pc_dtalite/pc_mac_dtalite/; s/dtalite_la_50k/dtalite_chicago_1k/' "$PC/pc_dtalite.yaml" > pc_mac_dtalite.yaml
for C in pc_mac_matsim pc_mac_dtalite; do
    python -m execution.run_benchmark "$C.yaml" --scenario chicago_1k_car --output "runs/$C/chicago_1k_car" > "$C.log" 2>&1
done
python -B "$PC/compare.py" \
    "chicago_1k B0 s42, macOS arm64 vs Cardinal x86_64 container" matsim runs/pc_mac_matsim/chicago_1k_car/matsim/meso/seed_42/output/output_trips.csv.gz "$PUB/output_trips.csv.gz" \
    "chicago_1k s42, macOS arm64 vs Cardinal x86_64 container" dtalite runs/pc_mac_dtalite/chicago_1k_car/dtalite/meso/seed_42/agent.csv "$PUB/agent.csv"
