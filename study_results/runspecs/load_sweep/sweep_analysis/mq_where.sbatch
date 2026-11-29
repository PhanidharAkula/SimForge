#!/bin/bash
# Chicago's reversed gap (T-ITS revision, E2), diagnostic outside the protocol: where SUMO's per-lane queues save time. SUMO's C2 at Chicago
# 50k, seed 42, on Chicago's network, with --meso-multi-queue at its default (on) and false (off), each with edgeData output over the whole run
# (an output only: the run with the default must still reproduce the one-network tripinfo byte for byte). Same command as mq_test.sbatch plus
# --additional-files. Outputs go to ~/simforge_sweep_runs/diag_mq/<edon|edoff>/sweep_chicago_r15_050k_car, then mq_where.py runs.
# Submit from ~/simforge_sweep_runs/sweep_analysis: sbatch mq_where.sbatch
#SBATCH --account=PMIU0110
#SBATCH --job-name=mq_where
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err
set -uo pipefail
W=$HOME/simforge_sweep_runs
D=$W/diag_mq
SIF=$HOME/SimForge/containers/simforge_phase-14-canonical-routes.sif
S=sweep_chicago_r15_050k_car
echo "job ${SLURM_JOB_ID:-local} on $(hostname) at $(date)"
echo "container $(sha256sum "$SIF" | cut -c1-64)"
C2="--default.speeddev 0 --meso-tauff 1.73 --meso-taufj 1.73"
src="ladder_C2_sumo/$S/sumo/meso/seed_42"
for kind in edon edoff; do
    out="$D/$kind/$S"; inner="/workspace/diag/$kind/$S"
    if [ -e "$out" ]; then echo "$kind: folder exists, not run"; continue; fi
    mkdir -p "$out"
    cp "$W/one_net/runs/$src/toy.sumocfg" "$out/"
    printf '<additional>\n    <edgeData id="whole" file="edgedata.xml" begin="21600" end="108000" excludeEmpty="true"/>\n</additional>\n' > "$out/edgedata.add.xml"
    extra=""
    [ "$kind" = edoff ] && extra="--meso-multi-queue false"
    start=$SECONDS
    # shellcheck disable=SC2086
    timeout --kill-after=30 3600 singularity exec \
        --bind "$W/one_net/runs:/workspace/one_net_runs:ro" --bind "$W/one_net/nets:/workspace/nets:ro" --bind "$D:/workspace/diag" \
        --pwd "$inner" "$SIF" \
        sumo -c "$inner/toy.sumocfg" --seed 42 --ignore-route-errors --mesosim --end 108000 \
        --statistic-output stats.xml --duration-log.statistics --error-log sumo_warnings.log \
        $C2 --summary-output summary.xml --summary-output.period 300 \
        --net-file /workspace/nets/chicago.net.xml --route-files "/workspace/one_net_runs/$src/routes.rou.xml" \
        --additional-files "$inner/edgedata.add.xml" $extra > "$out/run.log" 2>&1
    echo "$kind rc=$? $((SECONDS - start)) s"
done
python3 -u "$W/sweep_analysis/mq_where.py"
echo "finished at $(date)"
