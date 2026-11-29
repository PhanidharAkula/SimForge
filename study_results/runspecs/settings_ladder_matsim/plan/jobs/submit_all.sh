#!/bin/bash
# Submit the E1 reruns on the regenerated bundles: 18 engine jobs. The route cache is filled by the
# prewarm job (job 15731746, ../analysis/rev2_cardinal/prewarm_job.sbatch); pass its job id and the
# engine jobs wait for it to succeed. If it already finished, it must have COMPLETED, or nothing is
# submitted.
# Run from anywhere on Cardinal: bash ~/simforge_rev2_runs/plan/jobs/submit_all.sh 15731746
set -euo pipefail
cd "$HOME/simforge_rev2_runs"
mkdir -p logs
PRE=${1:?usage: submit_all.sh <prewarm job id>}
if squeue -h -j "$PRE" 2>/dev/null | grep -q .; then
    DEP=(--dependency=afterok:"$PRE")
    echo "prewarm $PRE still queued or running; engine jobs wait for it"
else
    STATE=$(sacct -n -X -j "$PRE" -o State | tr -d ' ')
    [ "$STATE" = "COMPLETED" ] || { echo "prewarm $PRE ended as '$STATE'; not submitting"; exit 1; }
    DEP=()
    echo "prewarm $PRE already COMPLETED"
fi

LADDER_SUMO="ladder_B0_sumo ladder_C1_sumo ladder_C2_sumo ladder_C3a_sumo ladder_A2_sumo ladder_A3a_sumo"
LADDER_SUMO_MAIN="ladder_B0_sumo ladder_C1_sumo ladder_C2_sumo ladder_A2_sumo"
LADDER_MATSIM="ladder_B0_matsim ladder_C2_matsim ladder_C3a_matsim ladder_C3b_matsim ladder_A3a_matsim ladder_A3b_matsim"
SENS_SUMO="sens_junction_sumo sens_tele60_sumo sens_tele900_sumo sens_eager_sumo"
SENS_MATSIM="sens_stuck60_matsim sens_stuck900_matsim sens_insertorder_matsim"

submit() {  # name scenario configs cpus mem time
    local id
    id=$(sbatch --parsable "${DEP[@]}" --job-name="$1" \
         --cpus-per-task="$4" --mem="$5" --time="$6" \
         --export=ALL,SCENARIO="$2",CONFIGS="$3" plan/jobs/run_configs.sbatch)
    echo "$1 $id"
}

# Small tiers: all six SUMO configs in one job (rev1: 10 min, 1 h 47 min, 4 h 01 min; la_50k peaked
# at 15.1 of 16 GB, so it gets 32 GB).
submit rev2_ladder_sumo_chicago_1k_car   chicago_1k_car "$LADDER_SUMO"   2 16G 12:00:00
submit rev2_ladder_matsim_chicago_1k_car chicago_1k_car "$LADDER_MATSIM" 4 16G 12:00:00
submit rev2_ladder_sumo_nyc_10k_car      nyc_10k_car    "$LADDER_SUMO"   2 16G 12:00:00
submit rev2_ladder_matsim_nyc_10k_car    nyc_10k_car    "$LADDER_MATSIM" 4 16G 12:00:00
submit rev2_ladder_sumo_la_50k_car       la_50k_car     "$LADDER_SUMO"   2 32G 12:00:00
submit rev2_ladder_matsim_la_50k_car     la_50k_car     "$LADDER_MATSIM" 4 16G 12:00:00

# Large tiers: SUMO with teleporting off (C3a, A3a) gets its own job per config. In rev1 every one of
# those runs hit the 4 h per-run timeout (about 20 h per config), which pushed the chicago_200k job
# past 36 h and the nyc_500k job past 64 GB, and blocked the configs queued behind them.
for s in chicago_200k_car nyc_500k_car; do
    submit "rev2_ladder_sumo_$s" "$s" "$LADDER_SUMO_MAIN" 2 64G 1-00:00:00
    submit "rev2_ladder_sumo_C3a_$s" "$s" ladder_C3a_sumo 2 128G 1-06:00:00
    submit "rev2_ladder_sumo_A3a_$s" "$s" ladder_A3a_sumo 2 128G 1-06:00:00
done
submit rev2_ladder_matsim_chicago_200k_car chicago_200k_car "$LADDER_MATSIM" 4 64G 12:00:00
submit rev2_ladder_matsim_nyc_500k_car     nyc_500k_car     "$LADDER_MATSIM" 4 96G 1-00:00:00

# Sensitivity (rev1: 7 min, 4 min, 5 h 11 min, 1 h 25 min).
submit rev2_sens_sumo_nyc_10k_car    nyc_10k_car  "$SENS_SUMO"   2 16G 12:00:00
submit rev2_sens_matsim_nyc_10k_car  nyc_10k_car  "$SENS_MATSIM" 4 16G 12:00:00
submit rev2_sens_sumo_nyc_500k_car   nyc_500k_car "$SENS_SUMO"   2 64G 1-00:00:00
submit rev2_sens_matsim_nyc_500k_car nyc_500k_car "$SENS_MATSIM" 4 96G 12:00:00
