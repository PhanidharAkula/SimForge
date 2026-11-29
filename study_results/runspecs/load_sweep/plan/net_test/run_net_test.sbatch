#!/bin/bash
# Fixed-network sweep (T-ITS revision, E2), diagnostic outside the protocol: SUMO on a level's own compiled net or on the compiled net
# of the network's largest level. Same container, trips, routes and options as the sweep's runs, the same command as the adapter's
# run_sumo plus --net-file and --route-files. The sweep's and E1's run folders are mounted read-only; outputs go to
# diag_net/runs/<own|reference>/<row>/<scenario>, and a folder that already exists is never run again.
# Submit from ~/simforge_sweep_runs: sbatch --export=ALL,STAGE=<control|test|compare> plan/net_test/run_net_test.sbatch
#   control  12 runs on each level's own net; their tripinfo must equal the sweep's byte for byte
#   test     33 runs on the largest level's net, then the comparison
#   compare  the comparison alone
#SBATCH --account=PMIU0110
#SBATCH --job-name=net_test
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=03:00:00
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
W=$HOME/simforge_sweep_runs
REV3=$HOME/simforge_rev3_runs/runs
D=$W/diag_net
SIF=$HOME/SimForge/containers/simforge_phase-14-canonical-routes.sif
mkdir -p "$D/runs"
cd "$W"
echo "job ${SLURM_JOB_ID:-local} on $(hostname) at $(date); stage $STAGE"
echo "container $(sha256sum "$SIF" | cut -c1-64)"

SPEED_TAU="--default.speeddev 0 --meso-tauff 1.73 --meso-taufj 1.73"
declare -A ROW_ARGS=([B0]="" [C2]="$SPEED_TAU" [C3a]="$SPEED_TAU --time-to-teleport -1")
SWEEP_NET=/workspace/sweep_runs/ladder_B0_sumo
LEVELS="sweep_la_r10_005k_car sweep_la_r10_025k_car la_50k_car
        sweep_chicago_r15_005k_car sweep_chicago_r15_025k_car sweep_chicago_r15_050k_car sweep_chicago_r15_100k_car
        sweep_nyc_r20_005k_car sweep_nyc_r20_025k_car sweep_nyc_r20_050k_car sweep_nyc_r20_100k_car"

run_one() {  # run_one <own|reference> <row> <scenario>
    local kind=$1 row=$2 scen=$3 root=/workspace/sweep_runs host=$W/runs
    if [ "$scen" = la_50k_car ]; then root=/workspace/rev3_runs; host=$REV3; fi
    local src="ladder_${row}_sumo/$scen/sumo/meso/seed_42" net
    net="$root/$src/net.net.xml"
    if [ "$kind" = reference ]; then
        case "$scen" in
            sweep_la_*|la_*) net=$SWEEP_NET/sweep_la_r10_100k_car/sumo/meso/seed_42/net.net.xml ;;
            sweep_chicago_*) net=$SWEEP_NET/sweep_chicago_r15_300k_car/sumo/meso/seed_42/net.net.xml ;;
            sweep_nyc_*) net=/workspace/rev3_runs/ladder_B0_sumo/nyc_500k_car/sumo/meso/seed_42/net.net.xml ;;
            *) echo "no reference net for $scen"; return ;;
        esac
    fi
    local out="$D/runs/$kind/$row/$scen" inner="/workspace/diag/runs/$kind/$row/$scen"
    if [ -e "$out" ]; then echo "$kind $row $scen: folder exists, not run"; return; fi
    mkdir -p "$out"
    cp "$host/$src/toy.sumocfg" "$out/"
    local start=$SECONDS
    # shellcheck disable=SC2086
    timeout --kill-after=30 3600 singularity exec \
        --bind "$W/runs:/workspace/sweep_runs:ro" --bind "$REV3:/workspace/rev3_runs:ro" --bind "$D:/workspace/diag" \
        --pwd "$inner" "$SIF" \
        sumo -c "$inner/toy.sumocfg" --seed 42 --ignore-route-errors --mesosim --end 108000 \
        --statistic-output stats.xml --duration-log.statistics --error-log sumo_warnings.log \
        ${ROW_ARGS[$row]} --summary-output summary.xml --summary-output.period 300 \
        --net-file "$net" --route-files "$root/$src/routes.rou.xml" > "$out/run.log" 2>&1
    echo "$kind $row $scen rc=$? $((SECONDS - start)) s"
}

case "$STAGE" in
    control)
        for scen in sweep_la_r10_005k_car sweep_chicago_r15_005k_car sweep_nyc_r20_005k_car; do
            for row in B0 C2 C3a; do run_one own "$row" "$scen"; done
        done
        run_one own B0 la_50k_car
        run_one own B0 sweep_chicago_r15_100k_car
        run_one own C3a sweep_chicago_r15_100k_car
        python3 -u plan/net_test/compare.py control "$D" 2
        ;;
    test)
        for scen in $LEVELS; do
            for row in B0 C2 C3a; do run_one reference "$row" "$scen"; done
        done
        python3 -u plan/net_test/compare.py test "$D" 2
        ;;
    compare)
        python3 -u plan/net_test/compare.py test "$D" "${SLURM_CPUS_PER_TASK:-2}"
        ;;
    *) echo "unknown stage $STAGE" ;;
esac
echo "stage $STAGE finished rc=$? at $(date)"
