#!/bin/bash
#SBATCH --job-name=m2026_test
#SBATCH --account=PMIU0110
#SBATCH --time=00:30:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --output=%x_%j.out
set -euo pipefail
cd "$1"
J=$(ls -d ~/matsim2026/jdk-25*)/bin/java
M=~/matsim2026/matsim/matsim-2026.0
echo "host $(hostname) start $(date -Is) dir $1"
$J -version 2>&1 | head -1
start=$(date +%s.%N)
$J -Xmx24g -cp "$M/matsim-2026.0.jar:$M/libs/*" org.matsim.run.RunMatsim config.xml > matsim_stdout.log 2>&1 || { echo "MATSIM FAILED rc=$?"; tail -40 matsim_stdout.log; exit 1; }
end=$(date +%s.%N)
echo "engine_s $(echo "$end - $start" | bc)"
ls output | head -40
