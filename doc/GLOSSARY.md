# SimForge Glossary

Reference for the acronyms and domain terms that appear across the codebase and this documentation set. Entries are alphabetised; cross-references use *italics*.

---

## A

### Adapter
A simulator-specific module under `adapters/<engine>/` that converts a *canonical scenario bundle* into the engine's native input files and parses its output back into a uniform metric object. Adapters are intentionally thin: their only responsibility is byte-deterministic translation.

### AGEP
US Census variable for "Age of person (in years)". Used by HBSchool detection, household members with `0 ≤ AGEP < 18` are treated as school-age dependents, gating the parent's `HBSchool_AM/PM` chain emission. PUMS sentinel `-1` (Not applicable) is excluded.

### AM_PURPOSES / PM_PURPOSES
Module-level frozensets in `pipeline/demand/generate_census_demand.py` listing the trip-purpose labels that consume each peak's budget. `AM_PURPOSES = {HBW_AM, HBSchool_AM, HBW_AM_chained}`; `PM_PURPOSES = {HBW_PM, HBSchool_PM, HBW_PM_chained}`. Re-exported by `evaluation/demand_composition.py` and pinned by `tests/test_parse_model_file.py::test_peak_purpose_sets_cover_all_chain_legs` so a later change that adds a chain leg cannot drift the budget split silently.

### Asymmetric coverage
A *coverage diagnostic* class flagged when an `(engine, mode)` cell is present in some scenarios of a *RunSpec* but missing in others. Caught by `evaluation/analyze_benchmark.py`.

---

## C

### Canonical schema
The simulator-agnostic intermediate representation defined in `canonical/schema/`. A scenario bundle consists of `network.xml`, `demand.csv`, `signals.xml`, `config.xml`, and `manifest.xml`. Documented in `doc/SCENARIO_GENERATION.md`.

### Census tract
A US Census Bureau geographic unit of ~4,000 residents. The *visualization* component uses the Cartographic Boundary 2024 (500k resolution) tract polygons directly as the `od_*` and `travel_time` choropleth geometry, see *Choropleth*.

### Choropleth
A thematic map style in which a scalar value (here: per-tract trip count or per-tract mean travel time) is rendered as a fill color on a pre-defined polygon (here: a US Census tract). SimForge's `od_origins` / `od_destinations` / `travel_time` renderers all use the choropleth style with a CityScape-derived 100-step blue→red log palette (origin/destination density) or `RdYlGn_r` (travel time). Light gray (`#dddddd`) marks tracts with no demand. Implementation: `visualization/render/od_choropleth.py` and `visualization/render/travel_time.py`.

### Cityscape
The C++ activity-based population synthesizer + city-level digital-twin model generator that produces `<city>_model.txt` modelgen files. Developed by D. M. Rao (Miami University CSE); canonical paper: Rao, "CITYSCAPE: A City-Level Digital Twin Model Generator for Simulation & Analyses," *Proc. 2023 Winter Simulation Conference (WSC)*, cited as `rao2023cityscape` in the bibliography. Combines OSM, LandScan, US Census PUMS, and PUMA shapefiles into a streaming text format with `bld`/`hld`/`per` records. SimForge relies on cityscape's `model_gen/ScheduleGenerator.h:211-233` JWTRNS enum and its `schedule[0]/[1]` workplace+home tuples. Source: <https://github.com/raodj/cityscape/tree/Schedule-generator>.

### Coverage diagnostic
The audit emitted by `evaluation/analyze_benchmark.py` that flags three classes of silent gap: *low-sample cells*, *asymmetric coverage*, and silently-failed cells. See `doc/RESULTS_GUIDE.md` §4.1.

---

## D

### `dest_source`
Provenance column on `demand.csv` with values `schedule` (cityscape PUMS-derived workplace) or `gravity` (gravity-model fallback with commute-time distance decay). Logged for downstream split analysis. See `canonical/schema/demand_v0.md`.

### Determinism (byte-identical)
Property tested by `tests/test_adapter_determinism.py`: two adapter runs with the same input bundle and the same seed produce byte-identical output files. Distinct from *seed stability* (the R-score), which measures how an engine's mean travel time varies over its own seeds.

### DTALite
A C++ open-source traffic assignment engine bundled inside the [`path4gmns`](https://github.com/jdlph/Path4GMNS) Python package (Apache 2.0). Serves as SimForge's third primary engine after LPSim was abandoned (see *LPSim* below). SimForge runs it through `DTALiteClassic` in its static path-based user-equilibrium assignment mode over one demand period, with a fixed budget of five column-generation and five column-updating iterations; it computes its own paths rather than driving the shared routes. The adapter at `adapters/dtalite/` translates the canonical bundle into the GMNS open standard (`node.csv` / `link.csv` / `demand.csv` + `settings.{csv,yml}`). Runs on Mac (arm64/x86_64), Linux x86_64, and Windows; on Mac the bundled binary needs `brew install libomp`. Selected for its (1) bounded integration cost (pre-built binary, working CMake), (2) a different modeling approach from SUMO's and MATSim's queue simulations (path-based user-equilibrium assignment), and (3) GMNS open-standard input format reinforcing SimForge's reproducibility framing. Pin: `lib/dtalite/manifest.json`. Selection rationale: [`doc/engines/THIRD_ENGINE_OPTIONS.md`](engines/THIRD_ENGINE_OPTIONS.md).

---

## F

### Feasibility report
A `feasibility_report.json` sidecar written next to every adapter's output. Records the *SCC*-derived feasible-trip set and any drops the adapter applied. The audit uses it to check that every engine in a *RunSpec* received the same trip set.

### Fidelity (module name)
Historical name of `evaluation/metrics/fidelity.py`, which computes *RMSE*, *GEH*, and the *KS statistic*. SimForge uses them to measure consistency between engines, not accuracy: no engine here is compared with observed traffic.

---

## G

### Gaussian departures (deprecated)
An earlier departure-time model: `departure ∼ N(horizon_midpoint, σ = (end-start)/6)`. Replaced by per-person empirical departures from PUMS `JWMNP`. See `HBW_AM` for the current formula.

### GEH (Geoffrey E. Havers statistic)
A traffic-engineering goodness-of-fit metric, $\text{GEH} = \sqrt{\frac{2(M - C)^2}{M + C}}$, where $M$ is the modelled volume and $C$ is the observed count. Acceptance criterion: ≥ 85 % of links with $\text{GEH} < 5.0$. SimForge applies it between two engines' link counts, derived from the shared routes of completed trips, so it shows agreement in which trips complete, not in observed flows. Implementation: `evaluation/metrics/fidelity.py:compute_geh`.

### Geofabrik
A long-running provider of *OSM* data extracts at continent, country, and state/region granularity (<https://download.geofabrik.de/>). SimForge pins specific Geofabrik state-level `.osm.pbf` snapshots in `osm_data/manifest.json` and verifies them by SHA-256 + MD5 on download. Anyone fetching the published URL and matching the manifest hash is working with bit-identical network input.

---

## H

### HB (Home-Based)
Standard 4-step transportation-planning prefix indicating one end of a trip is the traveler's home. SimForge uses the HB taxonomy on the `purpose` column: HBW (work), HBSchool (school), and chain-leg variants. See *NHB* for the contrast.

### `has_signal`
Boolean attribute on `<node>` in `network.xml`. `"true"` when OSM tagged the node as `highway=traffic_signals`. Drives OSM-grounded signal placement: `signals.xml` signalizes only nodes with `has_signal="true"`. See `canonical/schema/network_v0.md`.

### HBSchool_AM / HBSchool_PM
Purpose labels for the first leg of a parent-with-kid school chain. `HBSchool_AM` is home → school (drop-off), `HBSchool_PM` is school → home (pickup). Chain partner is `HBW_AM_chained` / `HBW_PM_chained` respectively. Gating: parent has commute schedule + household member with `0 ≤ AGEP < 18` + nearest school within `_SCHOOL_MAX_KM = 5.0` km.

### HBW_AM / HBW_PM
Purpose labels for the standard Home-Based Work commute. `HBW_AM` is home → work (~8 AM arrival from cityscape `schedule[0]`), `HBW_PM` is work → home (~17:00 arrival from cityscape `schedule[1]`). Departure formula: `departure_s = arrival_time_s − commute_min × 60`.

### HBW_AM_chained / HBW_PM_chained
Purpose labels for the *continuation leg* of an HBSchool chain. `HBW_AM_chained` is school → work (parent dropping kid off then going to work); `HBW_PM_chained` is work → school (parent leaving work to pick up). SimForge-specific suffix layered on top of the standard HBW label, the standard 4-step taxonomy doesn't enumerate chained legs.

---

## J

### JWMNP
US Census variable for "Travel time to work, in minutes". Used directly as the per-person commute duration: `departure_s = arrival_time_s − commute_min × 60`.

### JWTRNS
US Census variable for "Means of transportation to work". Drives mode assignment in census-based demand generation. The SimForge mapping matches cityscape's Schedule-generator branch enum (`model_gen/ScheduleGenerator.h:211-233`): codes 1, 7, 8, 12 → `car`; 2-6 → `transit`; 9 → `bike`; 10 → `walk`; 11 (WFH) → `home` (excluded).

---

## K

### Krauss model
The default car-following model used by SUMO microscopic. A modified Gipps formulation with a stochastic sigma parameter that produces small run-to-run variance (visible as the SUMO micro R-score being slightly below 1.0 in the thesis study's Table 5.2).

### KS statistic (Kolmogorov–Smirnov)
A non-parametric statistic measuring the largest gap between two empirical distributions: $D = \sup_x |F_1(x) - F_2(x)|$. SimForge applies it to travel-time distributions across simulators. Implementation: `evaluation/metrics/fidelity.py:compute_ks_statistic`.

---

## L

### LandScan
Oak Ridge National Laboratory's satellite-derived ambient population density raster (~1 km grid resolution). Consumed by *cityscape* ModelGen as the population-density prior over OSM building polygons for synthetic-household allocation. Source: <https://landscan.ornl.gov/>. Cited via `landscan` in the bibliography.

### Low-sample cell
A *coverage diagnostic* class flagged when an `(engine, mode)` cell has fewer than 3 successful runs. R-scores in low-sample cells are statistically weak and the diagnostic prints a warning so they are not over-interpreted. The shipped runspecs run N = 5 seeds for every engine (deterministic engines like MATSim and DTALite simply show near-zero spread), so a low-sample flag normally means some repeats failed.

### LPSim
A GPU-accelerated mesoscopic traffic simulator ([Xuan-1998/LPSim](https://github.com/Xuan-1998/LPSim), MIT). Evaluated as a candidate third primary engine but **abandoned** after exhaustive Pitzer debugging. The bundled `LivingCity` binary had a GPU kernel OOB on networks > a few-K nodes; an in-container source rebuild (sm_70, Boost 1.59 sed-patches) succeeded but the rebuilt binary still SIGSEGV'd at first kernel launch. Replaced by *DTALite* (see above). Full retrospective: [`doc/engines/LPSIM_EVALUATION.md`](engines/LPSIM_EVALUATION.md).

---

## M

### Manifest
`manifest.xml` inside a canonical scenario bundle. Lists every artefact in the bundle along with its SHA-256 hash, used by `pipeline/validation/validate_bundle.py` to detect tampered or partially-generated bundles.

### MATSim
Multi-Agent Transport Simulation; an activity-based, event-driven, queue-mobsim simulator written in Java. SimForge bundles MATSim 15.0 and by default runs one pass of its mobility simulation (`lastIteration = 0`), so SUMO and MATSim drive the same routes; the replanning options run it iterated instead.

### Mesoscopic (meso)
A simulation paradigm that aggregates per-vehicle behaviour into per-link queue dynamics. Faster than *microscopic* but does not capture intersection-level delays. SUMO meso and MATSim's QSim are both queue-based traffic-flow models, and SimForge's SUMO-versus-MATSim comparisons run SUMO in meso. DTALite, as SimForge runs it, is a static assignment rather than a within-day simulation, so its travel times answer a different question. Full treatment: [`doc/SIMULATION_PARADIGMS.md`](SIMULATION_PARADIGMS.md).

### Microscopic (micro)
A simulation paradigm that models each vehicle individually with car-following and lane-changing dynamics. Higher fidelity at the cost of order-of-magnitude longer runtime. SUMO micro is the only microscopic engine in the canonical *RunSpec*; runs as a within-engine resolution comparison on smaller bundles (chicago_1k_car, nyc_10k_car) since MATSim and DTALite are meso-only. Full treatment: [`doc/SIMULATION_PARADIGMS.md`](SIMULATION_PARADIGMS.md).

### ModelGen
Cityscape's PUMS-based population synthesizer. Produces flat-text `<city>_model.txt` files (in `modelgen/`) containing buildings, households, and persons with full demographics + per-person workplace+home schedules. Parsed by `pipeline/demand/parse_model_file.py`. See *Cityscape* for branch and source pointers.

### `movement.csv`
GMNS-conformant turn-restriction file emitted by the DTALite adapter alongside `node.csv` / `link.csv` / `demand.csv`. Each row records a forbidden movement at a node (capacity = 0, penalty = 99999). path4gmns 0.10.0 does not natively ingest movement.csv, included as a *documentary* artefact for downstream tooling. See the cross-engine asymmetry note in `pipeline/network/turn_restrictions.py`.

---

## N

### NHB (Non-Home-Based)
Standard 4-step transportation-planning prefix for trips with neither end at home (e.g. work → lunch → work, shop → bank). SimForge currently emits **no** NHB trips, cityscape's modelgen schedule has only home-anchored activities (workplace at 8 AM, home return at 17:00). See *HB* for the contrast and `doc/MODELGEN_AND_MODES.md` §"Realism gaps" for the data-source rationale.

---

## O

### OSM (OpenStreetMap)
The crowdsourced geographic data source SimForge uses for road network topology. The primary ingest path reads hash-pinned *PBF* snapshots from *Geofabrik* stored under `osm_data/`; the legacy live *Overpass* path is retained as a fallback for cities without a committed PBF.

### Overpass
The OSM query API (`https://overpass-api.de`). SimForge uses it **only as a fallback** when no local *PBF* covers the target bbox. Responses are HTTP-cached under `cache/` so re-runs do not re-hit the upstream server. Pre-warm with `python -m pipeline.network.warmup`.

---

## P

### PCE (Passenger Car Equivalent)
A multiplicative factor that expresses how much road space a vehicle occupies relative to a passenger car. PCE = 1.0 for a typical sedan, 1.5-2.0 for a heavy truck, 0.4-0.5 for a motorcycle. Used by mesoscopic and DTA simulators (DTALite especially) to compute link capacity from vehicle counts. SimForge pins all car-bucket trips at PCE 1.0 across SUMO, MATSim, and DTALite via `adapters/common/vehicle_types.CAR_PCE`.

### P95 travel time
The 95th percentile of trip durations within a single run. Used as a tail-latency indicator in Fig 5.7 and complements the mean travel time reported in Table 5.2.

### PBF (Protocolbuffer Binary Format)
The OSM project's binary serialization of map data (file extension `.osm.pbf`). Roughly an order of magnitude smaller than the equivalent XML and much faster to parse. SimForge stores *Geofabrik* state-level PBFs in `osm_data/` and slices them to a scenario bounding box with *pyosmium* before handing the slice to osmnx.

### PUMA (Public Use Microdata Area)
A US Census Bureau geographic unit of ~100,000 residents (2,378 in the contiguous US). PUMAs are the spatial granularity at which *PUMS* records are released, every PUMS person record carries a PUMA code that identifies their general area without revealing exact address. *Cityscape* ModelGen uses the IPUMS-distributed PUMA shapefiles to spatially join PUMS records to OSM regions. Source: <https://usa.ipums.org/usa/volii/2010pumas.shtml>. Cited via `ipums_puma` in the bibliography.

### PUMS (Public Use Microdata Sample)
The US Census Bureau dataset of de-identified individual-level census records (American Community Survey 5-year file). SimForge uses PUMS columns *JWMNP* (commute time) and *JWTRNS* (commute mode) to build census-based demand, the framework default; pass `--synthetic` to fall back to the gravity model. The demand is synthetic and not calibrated to observed travel. Cited via `uscensus_pums` in the bibliography.

### pyosmium
Python bindings for `libosmium` (PyPI package `osmium`, `>=4.0` in `requirements.txt`). SimForge uses `pyosmium.FileProcessor().with_locations()` + `BackReferenceWriter` in `pipeline/network/load_network_from_pbf.py` to extract a bbox-clipped `.osm.xml` slice from a state-level *PBF* without materialising the whole file in memory.

---

## Q

### QarSUMO
A GPU-accelerated SUMO variant. Originally considered as one of five candidate engines, but **dropped from scope**, no usable public source as of the 2026-04-26 audit (LLNL/QarSUMO returns 404, QarSUMO/QarSUMO is an empty placeholder, and the Boulmakoul 2023 IEEE HPCS paper has not materialised into runnable code).

---

## R

### R-score (seed stability)
The seed-stability metric (the code calls it the reproducibility index), $R = 1 - \sigma/\mu$, where $\sigma$ is the standard deviation and $\mu$ is the mean of mean-travel-time across repeats with different seeds. Rated Excellent (≥ 0.95), Good (0.90-0.95), Moderate (0.80-0.90), or Poor (< 0.80). R = 1 means the same mean, not identical trips; byte-level reproducibility is checked separately (see *Determinism*). Implementation: `evaluation/metrics/reproducibility.py:compute_reproducibility_index`.

### RMSE (Root Mean Square Error)
$\text{RMSE} = \sqrt{\frac{1}{n}\sum (y_i - \hat{y}_i)^2}$. Used to compare a simulator's trip-level output against another simulator (cross-engine); SimForge has no ground-truth observations in scope. Implementation: `evaluation/metrics/fidelity.py:compute_rmse`.

### RunSpec
The YAML configuration consumed by `execution/run_benchmark.py`. Declares the matrix of `(scenario × engine × mode)` cells, the seed list, and the repeat count. Canonical example: `runspecs/benchmark_small.yaml`.

---

## S

### SCC (Strongly Connected Component)
A maximal subgraph in which every node is reachable from every other node. SimForge computes the largest SCC of each scenario network with iterative Kosaraju (`pipeline/network/scc.py`) and rejects any trip whose origin or destination falls outside it. This guarantees every engine in a *RunSpec* receives the same routable trip set, recorded in `feasibility_report.json`.

### Signals
Traffic signal plans, written to `signals.xml` in a scenario bundle by `pipeline/signals/`: one placeholder fixed-time 2-phase 90 s controller at each node OSM tags as `highway=traffic_signals`. The bundle validates them, but the current adapters do not simulate signals (every junction runs unsignalized).

### SimForge
The framework documented by this repository, the cross-simulator benchmarking harness, the *canonical schema*, the adapters, and the evaluation tooling.

### SRT (Simulated time : Real time)
The ratio `simulated_time / wall_clock_time`. SRT > 1 means the simulator runs faster than real time. Reported by `evaluation/metrics/scalability.py`.

### SUMO (Simulation of Urban MObility)
The Eclipse open-source traffic simulator. SimForge bundles `eclipse-sumo==1.26.0` (installed automatically by `requirements.lock`) and uses it in both *microscopic* and *mesoscopic* modes via the same `adapters/sumo/` adapter.

---

## T

### Throughput
`trip_count / runtime`, expressed in trips/sec. A scaling metric derived from Table 5.1 runtime numbers and the per-engine `trip_count` column from `analyze_benchmark`'s output (reported as a table column rather than a dedicated figure).

### Trip chain
A sequence of related trips by the same person (e.g. home → school → work). SimForge emits two-leg HBSchool chains (home → school → work in the morning; work → school → home in the evening). Engines simulate each leg as a separate vehicle, chain *demand* is preserved but chain *agency* (one person, multiple stops) is not. To preserve agency at simulation time would require SUMO `<person>` activity sequences or MATSim `<plan>` chains, neither wired today.

### Trip purpose
Categorical label on each `demand.csv` row indicating the role of the trip in a traveler's day. The census generator emits one of six labels: `HBW_AM`, `HBW_PM`, `HBSchool_AM`, `HBSchool_PM`, `HBW_AM_chained`, `HBW_PM_chained`. Adapters ignore the column; `evaluation/audit_fairness.py` Q5 and `evaluation/analyze_benchmark.py` use it for breakdown reporting. See `canonical/schema/demand_v0.md` and the *HB* / *NHB* entries.

### Turn restriction
An OSM `type=restriction via=node` relation extracted to the `<turn_restrictions>` block in `network.xml`. Each entry records `from_link`, `via_node`, `to_link`, and the restriction kind (`no_left_turn`, `no_u_turn`, `only_straight_on`, …). SUMO and MATSim drive shared routes that respect them, computed by a turn-restriction-aware fastest-path search (`pipeline/network/routing.fastest_path_with_restrictions`; the earlier breadth-first `turn_restrictions.shortest_path_with_restrictions` remains available as the `bfs` option). DTALite emits a sibling GMNS-conformant `movement.csv` but path4gmns 0.10.0 does not natively ingest it, documented cross-engine asymmetry. See `canonical/schema/network_v0.md` and `doc/MODELGEN_AND_MODES.md` §"Cross-engine asymmetry".

### TIGER/Line PRISECROADS
US Census Bureau Topologically Integrated Geographic Encoding and Referencing roads dataset, *PRImary and SECondary ROADS*. Public-domain shapefiles at `tl_2024_<state_fips>_prisecroads.{shp,shx,dbf}`, cached under `cache/tiger/<fips>/` by `python -m tools.download_tiger_roads`. Used by the *visualization* component as the roads basemap underneath the `od_*` and `travel_time` choropleths (renders cleaner than the canonical SimForge network for cartographic context).

### TraCI
SUMO's Traffic Control Interface, a TCP socket protocol for runtime interaction with a running SUMO instance. SimForge does **not** use TraCI; all SUMO adapter interaction is file-based (input XMLs in, `tripinfo.xml` and `statistics.xml` out) for byte-deterministic execution.

### tripinfo.xml
SUMO's per-trip output XML, parsed by `evaluation/metrics/travel_time.py:parse_sumo_tripinfo` to extract mean travel time, P95, and trip count. In the *visualization* component, `visualization/data/results.py:load_sumo_links` also reads this file to derive per-link volumes for `link_load` / `travel_time` rendering.

---

## V

### Validation
The pre-flight checks run by `pipeline/validation/validate_bundle.py` before any simulation: schema conformance, manifest hash match, referential integrity (every demand entry references a valid network node), and SCC reachability.

### Vehicle type (canonical)
The canonical SimForge car parameters published in `adapters/common/vehicle_types.py` and consumed by all three adapters. Splits across engines as: SUMO `<vType id="simforge_car" length="5.0" minGap="2.5" width="1.8" maxSpeed="40.0" .../>`; MATSim `<vehicleType id="car"><length meter="7.5"/><width meter="1.8"/></vehicleType>` (length is *effective* spacing in MATSim's idiom = SUMO's physical length + minGap); DTALite `[agent_type] PCE=1.0`. The parameters are centralised here as a single source of truth and pinned across engines via `tests/test_vehicle_types.py`.

### Visualization component
Standalone, opt-in module under `visualization/`. Renders seven map types from canonical bundles and benchmark results: `od_origins`, `od_destinations`, `link_load`, `congestion`, `travel_time`, `route_diversity`, `animated_flow`. CLI: `python -m visualization.generate_maps --scenario <id> --maps <list>`. Reads canonical bundle + per-cell engine output, writes PNG / MP4 / GIF / APNG to `visualization/output/<scenario>/`. Never imported by main SimForge code paths; the locked benchmark numbers are independent of any rendered plot. See [`visualization/README.md`](../visualization/README.md). Tests: `tests/test_visualization.py` (13 tests).

---

*Cross-reference: see `doc/RESULTS_GUIDE.md` for how each term shows up in the analysis output, `doc/SCENARIO_GENERATION.md` for canonical-schema details.*
