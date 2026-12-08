# SimForge System Architecture

## 1. Overview

SimForge is a cross-simulator benchmarking framework for urban traffic simulation. It decouples scenario authoring from simulator execution through a canonical intermediate representation, so that any simulator that can be adapted runs on the same, verified inputs. Identical inputs do not make the engines equivalent: their settings still differ and are aligned separately (see the runspecs in `study_results/runspecs/`).

**Core design principle**: _Write once, simulate anywhere._ A single canonical scenario bundle feeds into any simulator adapter without modification.

```
┌─────────────────────────────────────────────────────────────────┐
│                         SimForge                                │
│                                                                 │
│  ┌──────────────┐   ┌───────────────┐   ┌──────────────────┐   │
│  │  Data Sources │──▶│ Generation    │──▶│ Canonical Bundle │   │
│  │  (OSM, Census,│   │ Pipeline      │   │ (5 XML/CSV files)│   │
│  │   ModelGen)   │   │               │   │                  │   │
│  └──────────────┘   └───────────────┘   └───────┬──────────┘   │
│                                                  │              │
│                           ┌──────────────────────┼─────────┐    │
│                           ▼                      ▼         ▼    │
│                    ┌───────────┐         ┌────────────┐ ┌──────┐ │
│                    │SUMO       │         │MATSim      │ │DTAlite│ │
│                    │Adapter    │         │Adapter     │ │Adpt.  │ │
│                    └─────┬─────┘         └─────┬──────┘ └──┬──┘ │
│                          ▼                     ▼           ▼    │
│                    ┌───────────────────────────────────────┐    │
│                    │         Execution Harness             │    │
│                    │  (RunSpec → benchmark → results.json) │    │
│                    └──────────────────┬────────────────────┘    │
│                                       ▼                        │
│                    ┌───────────────────────────────────────┐    │
│                    │         Evaluation Metrics            │    │
│                    │  (consistency, scale, seed stability) │    │
│                    └──────────────────────────────────────┘     │
└─────────────────────────────────────────────────────────────────┘
```

---

## 2. Subsystem Architecture

### 2.1 Canonical Data Schema

The canonical schema is the lingua franca of SimForge. Every scenario is expressed as a five-file bundle:

| File           | Schema        | Role                                                            | Key Design Decision                                        |
| -------------- | ------------- | --------------------------------------------------------------- | ---------------------------------------------------------- |
| `network.xml`  | `network_v0`  | Directed graph (nodes + links + `<turn_restrictions>`)      | IDs are `node_<osm_id>` / `link_<osm_id>` for traceability. Includes `has_signal` per node and a `<turn_restrictions>` block. |
| `demand.csv`   | `demand_v0`   | Trip table (origin, dest, depart, mode + `purpose`/`dest_source`) | CSV for ease of analysis; departure in seconds. Provenance columns are informational (adapters ignore). |
| `signals.xml`  | `signals_v0`  | Fixed-time 2-phase controllers at OSM-tagged nodes        | Simplified to common denominator across all simulators. Signal placement is OSM-grounded (`has_signal="true"` only). Validated, but not simulated: the current adapters run every junction unsignalized. |
| `config.xml`   | `config_v0`   | Scenario metadata + parameters                                  | Engine-agnostic parameters only                            |
| `manifest.xml` | `manifest_v0` | SHA-256 hashes for all canonical files (v0.2)                   | Hash-based integrity verification                          |

**Why this design:**

- XML for structured, hierarchical data (networks, signals), well-supported by all simulators
- CSV for tabular data (demand), enables pandas analysis, spreadsheet inspection
- SHA-256 manifest prevents accidental corruption and enables cache-based deduplication

### 2.2 Generation Pipeline

Five-stage pipeline from raw data to validated bundle:

```
Stage 1: Network        pipeline/network/build_network_from_osm.py
                        pipeline/network/load_network_from_pbf.py
                        pipeline/network/turn_restrictions.py
         OSM PBF (hash-pinned) → single-pass pyosmium scan extracts
         (a) ways for the road graph,
         (b) `highway=traffic_signals` node tags for signal placement,
         (c) `type=restriction via=node` relations for turn restrictions.
         → canonical network.xml (with `has_signal` + `<turn_restrictions>`)
         (Overpass API retained as fallback for cities without a committed PBF)

Stage 2: Signals        pipeline/signals/build_signals_default.py
         OSM-grounded placement: reads canonical
         `<node has_signal="true">` set → emits a fixed-time 2-phase 90 s
         controller per OSM-tagged node → signals.xml. Bundles without the
         attribute fall back to the legacy `degree ≥ 4` heuristic with a
         runtime WARNING.

Stage 3: Demand         pipeline/demand/generate_census_demand.py
         ModelGen data → cityscape JWTRNS mapping → peak-aware AM/PM split
         → schedule path (real PUMS workplace + parent-with-kid HBSchool
         chains) + gravity fallback → per-person empirical departures →
         demand.csv with `purpose` and `dest_source` provenance columns
         (fallback)     pipeline/demand/generate_synthetic_demand.py
         No ModelGen → uniform random sampling → demand.csv

Stage 4: Config         generate.py::_write_config_xml
         Parameters + metadata → config.xml
         (generate.py actually writes config.xml before the demand stage;
          shown here with the metadata files for readability)

Stage 5: Manifest       generate.py::_write_manifest_xml
         Bundle file inventory → manifest.xml, written LAST so every
         canonical file (network, signals, config, demand) carries a
         sha256 attribute (manifest v0.2, self-verifying)
         (validation lives separately in pipeline/validation/validate_bundle.py)
```

**Data flow (census path):**

```
modelgen/{city}_model.txt
    │
    ▼
parse_model_file.py ──▶ ModelData(buildings, households, persons)
    │                         │
    │                         ▼
    │                  map_buildings_to_nodes()
    │                  (grid spatial index, snap to nearest network node)
    │                         │
    │                         ▼
    │                  Census worker pool (PUMS: JWMNP, JWTRNS)
    │                         │
    │                         ▼
    │                  Schedule path: real PUMS workplace from
    │                  cityscape `schedule[0]` + HBSchool chains for
    │                  parent-with-kid pairs; fallback to gravity for
    │                  the remaining budget.
    │                         │
    │                         ▼
    │                  Gravity fallback: P(dest) ∝ degree × Gaussian(distance|target_km)
    │                         │
    │                         ▼
    │                  Per-person departure:
    │                    arrival_s − commute_min × 60
    │                  AM/PM peak split when horizon spans both
    │                         │
    ▼                         ▼
network.xml ◀──────── demand.csv (with `purpose` + `dest_source`)
```

### 2.3 Adapter Layer

Each adapter translates the canonical bundle into simulator-specific input format:

```
                  canonical bundle
                        │
            ┌───────────┼───────────┐
            ▼           ▼           ▼
     ┌──────────┐ ┌──────────┐ ┌──────────┐
     │ SUMO     │ │ MATSim   │ │ DTALite  │
     │ Adapter  │ │ Adapter  │ │ Adapter  │
     └────┬─────┘ └────┬─────┘ └────┬─────┘
          ▼            ▼            ▼
     .nod.xml     network.xml  node.csv
     .edg.xml     plans.xml    link.csv
     .rou.xml     config.xml   demand.csv
     .con.xml                  settings.csv + settings.yml
     .sumocfg
     .net.xml
     (netconvert)
```

**SUMO adapter internals** (most complex):

1. Parse `network.xml` → build adjacency graph
2. Take each trip's shared route: the fastest at free flow, honouring turn restrictions, computed once per scenario by `adapters/common/canonical_routes.py` and reused by the MATSim adapter (at conversion time, not simulation time)
3. Generate `.nod.xml` (every node typed `priority`; no signal programs, since no engine here simulates signals), `.edg.xml`, and `.con.xml` declaring every move the routes use
4. Run `netconvert` to produce `.net.xml`, and check that it has a connection for every route move
5. Generate `.rou.xml` with full routes (not OD pairs)
6. Write `.sumocfg` referencing all files

**MATSim adapter** translates demand trips into activity-based plans (home → work) carrying the shared routes. By default it runs `lastIteration=0`, one pass of the mobility simulation, so SUMO and MATSim drive the same routes; the replanning options (`iterations`, `strategies`, `max_plan_memory`, `innovation_off_fraction`) run it iterated instead.

**DTALite adapter** translates the canonical bundle into the GMNS open standard (`node.csv`, `link.csv`, `demand.csv`) plus `settings.csv` (sections format read by the C++ binary) and `settings.yml` (YAML mirror read by the path4gmns Python wrapper). DTALite runs via the `path4gmns.DTALiteClassic` Python entry point, which dlopens the bundled platform-specific binary (`DTALiteMM_arm.dylib` / `_x86.dylib` / `.so` / `.dll`) and invokes mode 1 (static path-based user-equilibrium assignment over one demand period, with a fixed iteration budget). When path4gmns is not installed the adapter raises a clean failure with the install command (`uv pip install path4gmns`). See [`doc/engines/`](engines/) for the full retrospective on LPSim (the GPU comparator that previously occupied this slot, abandoned).

### 2.4 Execution Harness

The execution harness provides reproducible, instrumented simulation runs:

```
RunSpec (YAML)
    │
    ▼
BenchmarkHarness
    │
    ├── for each scenario × engine × mode × seed:
    │       │
    │       ├── Validate scenario (hash check)
    │       ├── Convert via adapter (if needed)
    │       ├── Start SimulationTimer
    │       ├── Launch simulator subprocess
    │       ├── Collect stdout/stderr
    │       ├── Stop timer → RunResult
    │       └── Extract metrics (travel time, throughput)
    │
    ▼
BenchmarkResult (JSON)
    ├── individual RunResult objects
    ├── aggregated metrics
    └── hardware info (CPU, cores, memory, GPU)
```

**RunSpec example** (`runspecs/benchmark_small.yaml`):

```yaml
name: benchmark_small
description: Canonical small-tier benchmark across all engines and modes.
output_dir: runs/benchmark_small

runs:
  - scenario_id: chicago_1k_car
    scenario_path: scenarios/chicago_1k_car
    engine: sumo
    mode: mesoscopic
    repeats: 5
    seed: 42
    timeout_s: 300
  # ... 11 cells total: {chicago_1k, nyc_10k, la_50k} × the engine/mode
  # pairs each tier runs (see the file), N=5 seeds per cell
```

The harness expands each `runs[]` entry into `repeats` individual runs, monotonically incrementing seeds when `seed_increment` is enabled. After execution, `analyze_benchmark.py` and `generate_plots.py` consume the resulting `runs/<name>/benchmark_results_<name>.json`.

An optional `engine_options` map per entry tunes the engine; any other key fails the cell rather than being ignored. SUMO takes `end_time_s` (overrides the scenario end) and `sumo_args` (extra command-line arguments). MATSim takes `heap_gb`, `iterations`, `end_time_s` (default 30:00), `qsim_params`, `link_capacity_tau_s`, `end_link_mode`, and the replanning options `strategies`, `max_plan_memory`, `innovation_off_fraction` and `write_interval`. DTALite takes `iterations`, `column_updating_iterations` and `simulation_output`. The adapter `MAPPING.md` files describe each option.

### 2.5 Evaluation Metrics

Three metric families, each in a dedicated module:

| Family          | Module                       | Metrics                               | Purpose             |
| --------------- | ---------------------------- | ------------------------------------- | ------------------- |
| Consistency     | `metrics/fidelity.py`        | RMSE, GEH (batch), KS statistic       | Agreement between engines (not accuracy) |
| Scalability     | `metrics/scalability.py`     | Wall-clock, throughput, SRT, hardware | Performance         |
| Seed stability  | `metrics/reproducibility.py` | R-index, CV, multi-KPI                | Variation over engine seeds |
| Travel Time     | `metrics/travel_time.py`     | Mean, P95, completion rate            | Per-run extraction  |

### 2.6 Visualization Component (opt-in)

Standalone, opt-in module under `visualization/`. Generates geographic
maps from canonical bundles and benchmark results. It is not imported
by any main SimForge code path, `generate.py`, `run_benchmark.py`, `analyze_benchmark`,
`audit_fairness`, and `generate_plots` are agnostic to it.

```
canonical bundle ──┐
                   ├──► visualization/coverage.py ──► coverage matrix
runs/<runspec>/ ───┘                                      │
                                                          ▼
                                          dispatch by map_type
                                                          │
        ┌─────────────────────────────────────────────────┼─────────────────────────────────────┐
        ▼                                                 ▼                                     ▼
   Bundle-only maps                                Per-engine-cell maps                  Cross-engine / event maps
        │                                                 │                                     │
        ▼                                                 ▼                                     ▼
  od_choropleth.py                               link_load.py                           route_diversity.py
  (od_origins,                                   travel_time.py                         animated_flow.py
   od_destinations)                              (link_load,                            (route_diversity,
                                                  congestion,                            animated_flow)
                                                  travel_time)
```

Seven map types are shipped:

| Map | Family | Inputs | Engine specificity |
|---|---|---|---|
| `od_origins` / `od_destinations` | bundle-only | Bundle (`network.xml` + `demand.csv`) + cached US Census tracts + TIGER roads |, (cross-engine) |
| `link_load` | per-cell | Per-cell engine output | per `(engine, mode)` |
| `congestion` | per-cell | DTALite `link_performance.csv` | DTALite only (needs link mean speed) |
| `travel_time` | per-cell | Per-cell engine output + bundle | per `(engine, mode)` |
| `route_diversity` | cross-engine | Cell output from ≥ 2 engines | cross-engine |
| `animated_flow` | cross-engine | MATSim `output_events.xml.gz` | MATSim only |

**Data flow per map type:**

```
visualization/data/bundle.py      ─► Network, Demand dataclasses
visualization/data/census.py      ─► TractPolygon list (cb_2024_<fips>_tract_500k.shp)
visualization/data/tiger_roads.py ─► road polylines (tl_2024_<fips>_prisecroads.shp)
visualization/data/osm_ways.py    ─► curved link polylines (sliced from the bundle's PBF)
visualization/data/results.py     ─► LinkPerformance + Trip loaders for SUMO/MATSim/DTALite
visualization/data/events.py      ─► MATSim per-vehicle traversals (for animated_flow particles)
        │
        ▼
visualization/render/<map_type>.py  (matplotlib-only)
        │
        ▼
visualization/output/<scenario>/<map_type>[_<engine>_<mode>].{png,mp4,gif,apng}
```

All `data/` loaders are pure (no matplotlib import); render modules
lazy-import matplotlib + shapely + pyshp. The entire visualization
layer is invisible to anyone who never runs
`python -m visualization.generate_maps`.

**Cross-engine interpretation surfaces.** Three properties visible from
the maps and documented in `visualization/README.md`:

- **SUMO ≈ MATSim, DTALite differs in `link_load`**, the same shared
  routes produce the same planned link loads; DTALite's assignment picks
  its own paths.
- **`animated_flow` shows departure bursts**, PUMS JWMNP integer-
  minute discretization means 1000 trips share ~20 departure
  timestamps; the bursts are faithful to the data, not a SimForge
  artefact.
- **`chicago_200k_car od_origins ≈ od_destinations`**, only the
  full-day scenario emits both AM + PM HBW pairs; origins and
  destinations are then the same set of nodes ({homes} ∪ {workplaces})
  visited at different times.

The component is documented in detail in
[`visualization/README.md`](../visualization/README.md) and consumed by
the post-run pipeline section of
[`doc/RESULTS_GUIDE.md`](RESULTS_GUIDE.md) §4.5.

---

## 3. Module Dependency Graph

```
pipeline/demand/parse_model_file.py     (no deps, pure parser)
    │
    ▼
pipeline/demand/generate_census_demand.py
    │ uses: parse_model_file, xml.etree (network parsing)
    │
    ▼
pipeline/network/build_network_from_osm.py
    │ uses: osmnx, lxml
    │
    ▼
pipeline/signals/build_signals_default.py
    │ uses: lxml (reads network.xml)
    │
    ▼
pipeline/validation/validate_bundle.py
    │ uses: hashlib, xml.etree, csv
    │
    ▼
adapters/sumo/sumo_adapter.py
    │ uses: xml.etree, csv, subprocess (netconvert), pipeline.network.routing (Dijkstra)
    │
adapters/matsim/matsim_adapter.py
    │ uses: xml.etree, csv
    │
adapters/dtalite/dtalite_adapter.py
    │ uses: csv, subprocess (path4gmns DTALiteClassic), re, statistics, yaml
    │
    ▼
execution/runspec.py               (YAML loading, dataclasses)
execution/run_benchmark.py         (uses: runspec, adapters, subprocess, time)
    │
    ▼
evaluation/metrics/fidelity.py      (numpy, scipy.stats)
evaluation/metrics/scalability.py   (time, platform, psutil)
evaluation/metrics/reproducibility.py (statistics)
evaluation/metrics/travel_time.py   (xml.etree, SUMO tripinfo parser)
    │
    ▼  (separate, opt-in)
visualization/data/{bundle,census,events,osm_ways,results,tiger_roads}.py
    │ uses: lxml, csv, pyshp, shapely, pyosmium, gzip
visualization/render/{basemap,od_choropleth,link_load,travel_time,route_diversity,animated_flow}.py
    │ uses: matplotlib (lazy-imported), numpy, shapely
visualization/generate_maps.py + visualization/coverage.py
    └ CLI entrypoint; reads canonical bundle + per-cell engine output
```

**External dependencies** (from `requirements.txt`):

- `osmium` (pyosmium), bbox-slicing of local PBF snapshots
- `osmnx`, parses the sliced XML into a `MultiDiGraph`; also drives the Overpass fallback
- `networkx`, graph operations (pulled in by osmnx)
- `lxml`, XML processing
- `pandas`, demand CSV handling
- `numpy`, numerical computations (metrics)
- `scipy`, KS statistic
- `pyyaml`, RunSpec loading
- `psutil`, hardware detection

---

## 4. Data Flow End-to-End

### 4.1 Scenario Generation Flow

```
User: python generate.py --city chicago --trips 1000 --seed 42
        │
        ▼
[1] Load OSM network (hash-pinned PBF from osm_data/<state>-<date>.osm.pbf;
    bbox computed from city center + radius; pyosmium slices the PBF to a
    reference-complete temp .osm XML via BackReferenceWriter)
        │ → bbox-clipped OSM XML (temp file, not persisted)
        ▼
[2] Parse + simplify (osmnx.graph_from_xml → simplified directed graph,
    then truncate_graph_bbox to clip stub extensions)
        │ → network.xml (1,248 nodes, 2,768 links for chicago_1k_car)
        ▼
[3] Compute largest SCC (pipeline/network/scc.py, iterative Kosaraju)
        │ → SCC (1,162 of 1,248 nodes, 2,656 links for chicago_1k_car)
        ▼
[4] Detect signals (OSM highway=traffic_signals nodes)
        │ → signals.xml (2-phase fixed-time controllers)
        ▼
[5] Parse ModelGen (chicago_model.txt → buildings/households/persons)
        │ → buildings restricted to SCC; non-SCC residential dropped
        ▼
[6] Generate demand (schedule path + gravity fallback on SCC subgraph;
    cityscape JWTRNS mapping; per-person empirical departures from JWMNP;
    AM/PM peak split + HBSchool chains where horizon and demographics fit)
        │ → demand.csv (1,000 trips, `purpose` + `dest_source`)
        ▼
[7] Write manifest (SHA-256 hashes of all four canonical files;
    config.xml was already written before the demand step)
        │ → manifest.xml
        ▼
[8] Validate bundle (referential integrity + hash check)
        │ → scenarios/chicago_1k_car/ (complete, validated)
```

### 4.2 Simulation Flow

```
User: python run.py --scenario chicago_1k_car --engine sumo --mode meso --seed 42
        │
        ▼
[1] Load manifest → verify file hashes
        │
        ▼
[2] adapters/common/feasibility.py: compute SCC, write feasibility_report.json
        │ → on a correctly-generated bundle the filter is a no-op (defence in depth)
        ▼
[3] Shared routing (adapters/common/canonical_routes.py, cached): fastest free-flow route for each trip
    (turn-restriction routing: avoids forbidden movements per
    `<turn_restrictions>`, falls back to unrestricted routing when no
    restriction-respecting path exists)
    → write SUMO files
        │ → runs/<name>/chicago_1k_car/sumo/seed_42/{.net.xml, .rou.xml, .sumocfg}
        ▼
[4] Launch: sumo -c scenario.sumocfg --seed 42 --mesosim
        │ → tripinfo.xml, summary.xml
        ▼
[5] Parse outputs → TripTimeStats(mean, p95, completion)
        │
        ▼
[6] Compute metrics → RunResult(runtime, throughput, travel_times)
```

---

## 5. Design Decisions & Rationale

### 5.1 Why a Canonical Schema?

**Problem**: Each simulator uses a proprietary input format. Direct conversion between N simulators requires N² adapters.

**Solution**: Canonical intermediate representation reduces this to N adapters (one per simulator).

| Approach        | Adapters Needed | Maintenance |
| --------------- | --------------- | ----------- |
| Direct N↔N      | N(N-1) = 6      | Quadratic   |
| Canonical (hub) | N = 3           | Linear      |

(SimForge ships 3 adapters: SUMO, MATSim, DTALite.)

### 5.2 Why route at conversion time?

**Problem**: SUMO requires explicit vehicle routes (sequence of edges), not OD pairs, and a fair comparison needs both engines to drive the same routes.

**Alternative A**: Use SUMO's `duarouter`, adds external dependency, slower, non-reproducible across SUMO versions, and MATSim would still route on its own.

**Alternative B**: Route once in SimForge, deterministic, no external tool, the same routes for SUMO and MATSim regardless of engine version (DTALite assigns its own paths).

**Chosen**: Alternative B. Each trip gets its fastest route at free flow (least sum of link length / speed limit, the default cost of SUMO's router), by a Dijkstra that honours turn restrictions and breaks equal-cost ties by network link order, so routes are byte-identical given the same network. Until 2026-10 (the v1 runs) this step used breadth-first search, which minimises the number of links rather than travel time; it took 1.28-1.59x the free-flow time of the fastest route on the small tiers, so it was replaced (`algorithm="bfs"` keeps it for reproducing v1).

### 5.3 Why MATSim lastIteration=0 by default?

MATSim is usually iterated: agents change routes, departure times or modes until their scores settle. That would mix route choice into a comparison with SUMO's single pass. With `lastIteration=0` both engines drive the same trips on the same routes and differ in how they move traffic and in their settings. It is a design choice, not the way MATSim is normally used, so the replanning options can run MATSim iterated to measure what route choice changes (the 2026 paper does this in its Section VI-B).

### 5.4 Why CSV for Demand?

| Format  | Pros                          | Cons                       |
| ------- | ----------------------------- | -------------------------- |
| XML     | Consistent with other files   | Verbose for tabular data   |
| CSV     | Simple, pandas-friendly, fast | No schema enforcement      |
| Parquet | Compact, typed                | Requires pyarrow, overkill |

CSV chosen for simplicity, tool compatibility, and human readability.

### 5.5 Why Census-Based Demand?

| Strategy          | Structure                                   | Data Required              |
| ----------------- | ------------------------------------------- | -------------------------- |
| Uniform random    | None                                        | None                       |
| Gravity model     | Distance decay only                         | Node locations             |
| Census-based      | Person schedules: home-to-work commutes, school stops, reported commute durations | ModelGen files (free) |
| Real OD data      | Observed travel                             | StreetLight/Replica ($$$$) |

Census-based demand gives structured commuting demand from open data at no cost. It is synthetic and not calibrated to observed travel.

---

## 6. Testing Architecture

### 6.1 Test Suite Organization

A representative subset (the full 37-file table with per-file counts lives
in `TESTING.md` and `CONTRIBUTING.md`):

| Test File                         | Tests   | Scope                             |
| --------------------------------- | ------- | --------------------------------- |
| `test_adapter_determinism.py`     | 8       | Byte-identical output across runs |
| `test_sumo_adapter.py`            | 4       | SUMO conversion pipeline          |
| `test_matsim_adapter.py`          | 26      | MATSim adapter unit + integration |
| `test_dtalite_adapter.py`         | 46      | DTALite writers, settings, parsing |
| `test_fidelity_metrics.py`        | 21      | RMSE, GEH, KS computation         |
| `test_metrics_travel_time.py`     | 2       | SUMO tripinfo parsing             |
| `test_reproducibility_metrics.py` | 15      | R-index, multi-KPI analysis       |
| `test_scalability_metrics.py`     | 8       | Timer, throughput, hardware info  |
| `test_validator.py`               | 2       | Bundle validation checks          |
| `test_scenario_data_integrity.py` | 36 × N  | 36 checks per bundle present (180 with all 5) |
| `test_pipeline_e2e.py`            | 20      | Bad data, routing, robustness     |
| **Total (all 37 files)**          | **755** | Fast tier 607 by default; full gate via `--runslow` |

### 6.2 Determinism Guarantees

The `test_adapter_determinism.py` module runs each adapter twice with the same inputs and asserts byte-identical outputs, verifying:

- No timestamp injection
- No non-deterministic iteration ordering
- No floating-point rounding differences
- No random seed leakage

---

## 7. Deployment Topology

```
┌─────────────────────────────────────────────────┐
│  Development (Local)                              │
│  macOS / Apple Silicon / 16 GB                    │
│  → 1K scenarios (< 60 s generation)               │
│  → Full unit suite                                │
│  → MATSim, DTALite; SUMO on small bundles (its    │
│    netconvert can fail on Apple Silicon)          │
└───────────────────┬──────────────────────────────┘
                    │ git push
                    ▼
┌─────────────────────────────────────────────────┐
│  GitHub                                           │
│  Branch: release (single public branch)           │
│  + GitHub Actions auto-build → GHCR                │
└───────────────────┬──────────────────────────────┘
                    │ git clone           │ apptainer pull
                    ▼                     ▼
┌─────────────────────────────────────────────────┐
│  HPC (OSC Pitzer + Cardinal Clusters), optional  │
│  48-core Intel Xeon / 192 GB (Pitzer)             │
│  256-core Xeon Max 9470 / 503 GB (Cardinal)       │
│  → OSM PBFs + ModelGen files rsynced from dev box │
│  → 50K – 500K scenarios (SLURM batch)             │
│  → Full benchmark matrix at scale                 │
│  → All three engines (SUMO, MATSim, DTALite) on cpu partition │
│  → Optional: SIMFORGE_USE_CONTAINER=1 pulls pinned │
│    digest image (same engines and toolchain)      │
└──────────────────────────────────────────────────┘
```

The HPC box uses the same code path and the same `osm_data/manifest.json` hashes as local development, only the job-submission wrapping is cluster-specific. See [doc/PITZER.md](PITZER.md) for the full Pitzer workflow (accounts, modules, rsync, sbatch templates, job monitoring) and [doc/CONTAINER_USAGE.md](CONTAINER_USAGE.md) for the container-mode opt-in.
