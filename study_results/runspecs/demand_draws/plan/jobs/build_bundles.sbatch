#!/bin/bash
# Demand robustness (T-ITS revision, E8): build bundles on Cardinal with the sweep's generator command, changing only --seed.
# Code: ~/SimForge_e8 holds generate.py and pipeline/ copied from ~/SimForge_rev3 (commit aaeaa13), the census model files
# rsynced from the Mac, and osm_data linked to ~/SimForge/osm_data (md5-identical to the Mac's). Python and packages come from the
# published container, whose versions equal the Mac's venv (Python 3.13.13, osmium 4.3.1, osmnx 2.0.7, numpy 2.3.5, lxml 6.0.2).
#   sbatch --export=ALL,STAGE=test,PAR=3 ...   # seed 42 at 5k on each network, into ~/SimForge_e8/test, compared with the sweep
#   sbatch --export=ALL,STAGE=all,PAR=8 ...    # the 44 new bundles, seeds 43-46, into ~/SimForge_e8/scenarios
# Seed 42 keeps the sweep's names (sweep_la_r10_010k_car); other seeds add _g<seed> (sweep_la_r10_010k_g43_car).
#SBATCH --account=PMIU0110
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --output=logs/%x_%j.out
#SBATCH --error=logs/%x_%j.err
set -uo pipefail
R=$HOME/SimForge_e8
SIF=$HOME/SimForge/containers/simforge_phase-14-canonical-routes.sif
cd "$R"
echo "job ${SLURM_JOB_ID:-local} on $(hostname) at $(date); stage $STAGE; $PAR at a time"
echo "cpu $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | sed 's/^ //')"
echo "code commit $(cat SIMFORGE_COMMIT)"
echo "container $(sha256sum "$SIF" | cut -c1-64)"
md5sum modelgen/chicago_model.txt modelgen/la_model.txt modelgen/nyc_model.txt
if [ "$STAGE" = test ]; then OUT=$R/test; else OUT=$R/scenarios; fi
mkdir -p "$OUT" logs/build
build() {
    city=$1; radius=$2; thousands=$3; seed=$4
    if [ "$seed" = 42 ]; then id=$(printf "sweep_%s_r%s_%03dk_car" "$city" "$radius" "$thousands")
    else id=$(printf "sweep_%s_r%s_%03dk_g%s_car" "$city" "$radius" "$thousands" "$seed"); fi
    if [ -f "$OUT/$id/manifest.xml" ]; then echo "$id exists"; return 0; fi
    singularity exec --pwd "$R" "$SIF" python generate.py --city "$city" --radius "$radius" --trips $((thousands * 1000)) \
        --start-time 21600 --end-time 36000 --seed "$seed" --output "$OUT/$id" --id "$id" > "logs/build/$id.log" 2>&1
    echo "$id rc=$? at $(date +%H:%M:%S)"
}
export -f build
export OUT SIF R
case "$STAGE" in
test)
    { echo "la 10 5 42"; echo "chicago 15 5 42"; echo "nyc 20 5 42"; } | xargs -P "$PAR" -L 1 bash -c 'build "$0" "$1" "$2" "$3"'
    for id in sweep_la_r10_005k_car sweep_chicago_r15_005k_car sweep_nyc_r20_005k_car; do
        for f in config.xml demand.csv network.xml signals.xml manifest.xml; do
            a=$(md5sum "$OUT/$id/$f" | cut -c1-32); b=$(md5sum "$HOME/SimForge_sweep/scenarios/$id/$f" | cut -c1-32)
            if [ "$a" = "$b" ]; then echo "same $id/$f $a"; else echo "DIFFERENT $id/$f $a against $b"; fi
        done
    done
    ;;
all)
    for s in 43 44 45 46; do
        for t in 10 50 100; do echo "la 10 $t $s"; done
        for t in 10 50 100 300; do echo "chicago 15 $t $s"; done
        for t in 10 50 100 300; do echo "nyc 20 $t $s"; done
    done | xargs -P "$PAR" -L 1 bash -c 'build "$0" "$1" "$2" "$3"'
    ;;
*)
    echo "unknown stage $STAGE"; exit 1
    ;;
esac
echo "all finished at $(date +%H:%M:%S)"
