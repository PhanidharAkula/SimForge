# Saturated single-road test

Behind Section V-F's single-road numbers (SUMO's sustained flow of 1,607 veh/h per lane at 13.89 m/s with its default speed variation, and 2,157 veh/h without it). `meso_capacity_test.py` builds a straight corridor of three 1,000 m edges, inserts 3,000 veh/h per lane for 2 hours, and counts arrivals per lane between 1 and 2 hours, with SUMO 1.26.0 in mesoscopic mode and the SimForge car type. It compares the measurement with SUMO's headway formula, per lane 3600/(tau + 7.5/v), at tau 1.13 s (free to free) and 1.73 s (jam to free). The MATSim column is MATSim's nominal flow capacity at the baseline (1,800 veh/h per lane), not a measurement.

`output_2026-09-28.txt` is the output used in the manuscript. Rerun on 2026-11-29 from the repository root with the project's virtual environment (`python study_results/capacity_test/meso_capacity_test.py <work dir>`), the script reproduced it byte for byte.
