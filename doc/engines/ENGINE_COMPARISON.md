# Engine Comparison

A reference for the engines SimForge ships and the ones it ruled out: how each is run, what it produces, what question it answers as SimForge runs it, and why the others were dropped. The measured comparisons are in the 2026 paper and its result files ([`study_results/README.md`](../../study_results/README.md)); this page describes the engines, not the results.

**Companion docs:**
- `LPSIM_EVALUATION.md`, full LPSim integration narrative + rationale for ruling it out
- `THIRD_ENGINE_OPTIONS.md`, the research behind choosing DTALite over CityFlow and POLARIS
- `../SIMULATION_PARADIGMS.md`, meso / micro / macro and why SUMO and MATSim are compared at meso

---

## 1. The engines at a glance

| Engine | Status | How SimForge runs it | Implementation | License |
|---|---|---|---|---|
| **SUMO meso** | Shipping | SUMO 1.26.0 mesoscopic (`--mesosim`), queue-based per-segment dynamics, on the shared routes | C++, one thread | EPL 2.0 |
| **SUMO micro** | Shipping | SUMO 1.26.0 microscopic, Krauss car-following, on the shared routes; within-SUMO resolution comparison on small bundles | C++, one thread | EPL 2.0 |
| **MATSim** | Shipping | MATSim 15.0 QSim, one pass by default (`lastIteration=0`) on the shared routes; optional replanning iterations | Java, four QSim threads in the paper's runs | GPL-2.0 |
| **DTALite** | Shipping | Path4GMNS 0.10.0 `DTALiteClassic`, static path-based user-equilibrium assignment over one demand period, fixed budget of five column-generation and five column-updating iterations, on its own paths | C++, OpenMP (four threads in the paper's runs) | Apache 2.0 |
| **LPSim** | Ruled out | (GPU-accelerated B18 traffic flow) | C++/CUDA on V100 | MIT |
| **QarSUMO** | Ruled out | (GPU-accelerated parallel SUMO) | (no usable source) | (N/A) |

## 2. Modeling approaches

| Approach | What it models | SimForge engines |
|---|---|---|
| **Microscopic** | Per-vehicle car-following (IDM, Krauss) + lane-change models, time-stepped at sub-second resolution | SUMO micro |
| **Mesoscopic queue-based** | Per-link or per-segment queue dynamics | SUMO meso, MATSim QSim |
| **Iterative agent replanning** | Agents with plans change routes (or departure times, modes) toward a settled state over many iterations | MATSim with replanning on (off by default) |
| **Static traffic assignment** | Path-based user-equilibrium assignment of an OD matrix over one period, with BPR link costs | DTALite as SimForge runs it |
| **GPU-accelerated mesoscopic** | Parallel B18 traffic flow on CUDA | LPSim (ruled out) |
| **Macroscopic LWR/CTM** | Cell-transmission model, fluid-flow PDEs | Not in SimForge |

With replanning off and routes shared, SUMO meso and MATSim's QSim are both queue-based traffic-flow models, so a SUMO-versus-MATSim comparison is between two queue implementations. Each paradigm has one implementation here, so what remains after settings are aligned is an engine effect that cannot be split into paradigm and implementation.

## 3. Determinism and seed stability

| Engine | Rerun with the same seed | Across engine seeds on the same demand |
|---|---|---|
| SUMO meso | Byte-identical per-trip output | Varies with SUMO's random speed factors (seed-stability R from 0.979 to 0.997 at the paper's baseline); identical across seeds once they are off |
| SUMO micro | Deterministic for a fixed seed (not separately byte-checked) | Varies with speed factors and the Krauss sigma |
| MATSim | Byte-identical | R ≥ 0.998 in the paper's runs |
| DTALite | Byte-identical | Takes no seed |
| LPSim (ruled out) | Not deterministic: `atomicAdd` GPU reductions vary across runs even with the same seed (documented LPSim behavior) | n/a |

R = 1 − σ/μ of the mean travel time measures seed stability, not reproducibility: R = 1 means the same mean, not identical trips. Byte-level reproducibility across platforms is reported in [`study_results/platform_check/`](../../study_results/platform_check/).

## 4. What each engine produces

| Engine | Per-vehicle output | Per-link output | Format |
|---|---|---|---|
| SUMO meso / micro | `tripinfo.xml` (+ teleport counts from the error log and `--statistic-output`) | edge data | XML |
| MATSim | `output_trips.csv.gz`, events | link statistics | CSV / XML |
| DTALite | `agent.csv`, one row per OD path with a fractional volume (not one record per trip) | `link_performance.csv` | CSV |

DTALite's results are those of its fixed iteration budget: its log reports no convergence gap, so they are not a demonstrated equilibrium. Its means and distributions are weighted by path volume.

## 5. The question each engine answers, as SimForge runs it

| Engine | The question it answers |
|---|---|
| **SUMO meso** and **MATSim** (one pass) | How do two queue models move the same demand on the same routes? Differences come from their settings and from the engines themselves. |
| **MATSim with replanning** | How do travel times change when agents choose their routes? (The 2026 paper's Section VI-B: at la_50k, route choice is a large configuration effect, while the gap between the two mobility models holds on the replanned routes.) |
| **SUMO micro** | How much does vehicle-level detail change SUMO's result on the same scenario? |
| **DTALite** | What are the static user-equilibrium path flows and travel times over one period? A route-assignment question rather than a within-day congestion one, so its outputs are not pooled with SUMO's or MATSim's. |

No engine here is calibrated to observed traffic, so comparisons show how the engines differ from one another, not which one is accurate.

## 6. Engines ruled out

**LPSim** was evaluated as a GPU-accelerated mesoscopic comparator. After in-container source rebuilds, CUDA toolchain reconciliation, Boost compatibility patches and CUDA architecture changes, the rebuilt binary still crashed with SIGSEGV at first kernel launch on networks of 20,000 nodes or larger. The pinned upstream commit dates from 2024, the repository is missing source files its own build script references, and there is no continuous integration. Its GPU reductions are also not deterministic across runs. Full record: [`LPSIM_EVALUATION.md`](LPSIM_EVALUATION.md).

**QarSUMO** was ruled out after a source-availability audit found no usable public distribution: `LLNL/QarSUMO` returns HTTP 404, `QarSUMO/QarSUMO` is an empty placeholder, and the cited Boulmakoul 2023 IEEE HPCS paper has not produced runnable code. The only path that ran was a CPU fallback identical to standard SUMO mesoscopic, which would have added no new comparison.

POLARIS (license-gated source), CityFlow (unmaintained, fails beyond a few intersections) and SimMobility (integration cost several times the others) were also considered; see [`THIRD_ENGINE_OPTIONS.md`](THIRD_ENGINE_OPTIONS.md). The selection criterion was a reproducibly buildable, openly licensed engine, not how well an engine represents its paradigm.

## 7. Adding an engine

Every engine follows the same three-function contract: `prepare_<engine>_inputs`, `run_<engine>`, `parse_<engine>_output` (checked by `tests/test_adapter_contract.py`). A new engine implements those functions, takes its trips from the shared feasibility filter (and the shared routes, if it accepts routes), documents its schema mapping in a `MAPPING.md`, pins its version in `lib/<engine>/manifest.json`, and adds a unit test suite; see `CONTRIBUTING.md`.

## 8. Cross-references

- **Fairness audit:** `evaluation/audit_fairness.py`, invoke as `python -m evaluation.audit_fairness <run_dir>`; Q1-Q3 check that every engine received the same admissible trips on the same network.
- **Glossary:** `doc/GLOSSARY.md`, DTALite, LPSim and QarSUMO entries.
- **Experiment log:** `doc/EXPERIMENT_LOG.md`, the chronological journal of the build-out and the thesis study's measurements.
