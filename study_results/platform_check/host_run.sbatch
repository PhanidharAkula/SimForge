#!/bin/bash
# Platform check, operating systems: la_50k at the baseline, seed 42, SUMO, MATSim and DTALite, run with the code of commit
# aaeaa13 directly on Cardinal's RHEL 9 host (the project's virtual environment: eclipse-sumo 1.26.0, path4gmns 0.10.0; the
# MATSim 15.0 jar, md5 8e7a89ae80b025a4d107844650b1e5c7 as in the image; OpenJDK 17 from the cluster's module), then compared
# with the published runs made in the Debian 12 container (compare.py).
# Submit from the work folder holding pc_*.yaml and compare.py: sbatch host_run.sbatch
#SBATCH --account=PMIU0110
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=24
#SBATCH --time=02:00:00
#SBATCH --job-name=platform_host
#SBATCH --output=%x_%j.out
set -uo pipefail
W=$HOME/simforge_platform_check
CODE=$HOME/SimForge_rev3
cd "$W"; mkdir -p runs cache logs
for d in adapters pipeline evaluation execution tools canonical scripts visualization runspecs scenarios; do ln -sfn "$CODE/$d" "$d"; done
ln -sfn "$HOME/SimForge/lib" lib
module load openjdk/17.0.8.1_1
export PATH="$HOME/SimForge/.venv/bin:$PATH"
echo "host $(hostname), $(grep PRETTY_NAME /etc/os-release), $(uname -m), cpu $(lscpu | sed -n 's/^Model name: *//p')"
echo "code commit $(cat "$CODE/SIMFORGE_COMMIT"); $(java -version 2>&1 | head -1); $(sumo --version | head -1); jar md5 $(md5sum lib/matsim-15.0/matsim-15.0.jar | cut -c1-32)"
for C in pc_B0_sumo pc_B0_matsim pc_dtalite; do
    python -u -m execution.run_benchmark "$W/$C.yaml" --scenario la_50k_car --output "runs/$C/la_50k_car" > "logs/${C}.log" 2>&1
    echo "$C rc=$? at $(date)"
done
P3=$HOME/simforge_rev3_runs/runs/ladder_B0_sumo/la_50k_car/sumo/meso/seed_42
P2=$HOME/simforge_rev2_runs/runs/ladder_B0_matsim/la_50k_car/matsim/meso/seed_42/output
PD=$HOME/simforge_dtalite_runs/runs/dtalite_la_50k/la_50k_car/dtalite/meso/seed_42
python -B compare.py \
    "la_50k B0 s42, RHEL host vs Debian container" sumo runs/pc_B0_sumo/la_50k_car/sumo/meso/seed_42/tripinfo.xml "$P3/tripinfo.xml" \
    "la_50k B0 s42, RHEL host vs Debian container" matsim runs/pc_B0_matsim/la_50k_car/matsim/meso/seed_42/output/output_trips.csv.gz "$P2/output_trips.csv.gz" \
    "la_50k s42, RHEL host vs Debian container" dtalite runs/pc_dtalite/la_50k_car/dtalite/meso/seed_42/agent.csv "$PD/agent.csv"
