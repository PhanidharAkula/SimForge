#!/bin/bash
# Chicago's reversed gap (T-ITS revision, E2), diagnostic outside the protocol: SUMO's C2 with --meso-multi-queue false (one queue on every
# segment, as MATSim has one per link), on the city's network, seed 42, at Chicago 25k, 50k and 100k, LA 50k and NYC 50k. A control runs
# Chicago 50k with the option at its default and must reproduce the one-network run byte for byte. Same command as the adapter's run_sumo plus
# --net-file and --route-files, as in rerun_plan_sweep/net_test. The one-network runs are mounted read-only; outputs go to
# ~/simforge_sweep_runs/diag_mq/<default|nomq>/<scenario>, and a folder that exists is never run again.
# Submit from ~/simforge_sweep_runs/sweep_analysis: sbatch mq_test.sbatch
#SBATCH --account=PMIU0110
#SBATCH --job-name=mq_test
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err
set -uo pipefail
W=$HOME/simforge_sweep_runs
D=$W/diag_mq
SIF=$HOME/SimForge/containers/simforge_phase-14-canonical-routes.sif
mkdir -p "$D"
echo "job ${SLURM_JOB_ID:-local} on $(hostname) at $(date)"
echo "container $(sha256sum "$SIF" | cut -c1-64)"
C2="--default.speeddev 0 --meso-tauff 1.73 --meso-taufj 1.73"

run_one() {  # run_one <default|nomq> <scenario> <city>
    local kind=$1 scen=$2 city=$3 src="ladder_C2_sumo/$2/sumo/meso/seed_42" extra=""
    local out="$D/$kind/$scen" inner="/workspace/diag/$kind/$scen"
    if [ -e "$out" ]; then echo "$kind $scen: folder exists, not run"; return; fi
    mkdir -p "$out"
    cp "$W/one_net/runs/$src/toy.sumocfg" "$out/"
    [ "$kind" = nomq ] && extra="--meso-multi-queue false"
    local start=$SECONDS
    # shellcheck disable=SC2086
    timeout --kill-after=30 3600 singularity exec \
        --bind "$W/one_net/runs:/workspace/one_net_runs:ro" --bind "$W/one_net/nets:/workspace/nets:ro" --bind "$D:/workspace/diag" \
        --pwd "$inner" "$SIF" \
        sumo -c "$inner/toy.sumocfg" --seed 42 --ignore-route-errors --mesosim --end 108000 \
        --statistic-output stats.xml --duration-log.statistics --error-log sumo_warnings.log \
        $C2 --summary-output summary.xml --summary-output.period 300 \
        --net-file "/workspace/nets/$city.net.xml" --route-files "/workspace/one_net_runs/$src/routes.rou.xml" $extra > "$out/run.log" 2>&1
    echo "$kind $scen rc=$? $((SECONDS - start)) s"
}

run_one default sweep_chicago_r15_050k_car chicago
for s in sweep_chicago_r15_025k_car sweep_chicago_r15_050k_car sweep_chicago_r15_100k_car; do run_one nomq "$s" chicago; done
run_one nomq la_50k_car la
run_one nomq sweep_nyc_r20_050k_car nyc
python3 -u "$W/sweep_analysis/mq_compare.py"
echo "finished at $(date)"
