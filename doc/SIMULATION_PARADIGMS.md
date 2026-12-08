# Simulation Paradigms: Macro / Meso / Micro

Reference for how the three traffic-simulation resolutions differ, which
SimForge engines support which, why SimForge compares SUMO and MATSim
at mesoscopic resolution, and what the within-SUMO meso-vs-micro
comparison can and cannot show.

This doc is the canonical home for the meso/micro/macro question. The
short glossary entries in `doc/GLOSSARY.md` point here for the full
story.

---

## 1. The three resolutions

Traffic simulators operate at one of three levels of abstraction,
distinguished by *the unit being simulated*:

| Resolution | Unit | What's tracked per unit | Throw away |
|---|---|---|---|
| **Macro** | aggregate flow density per link | flow rate, mean speed, density | individual vehicles entirely |
| **Meso** | vehicle packet / queue on a link | per-link queue length, throughput rate, link travel time | lane choice, car-following, gap acceptance |
| **Micro** | individual vehicle | position, speed, acceleration, lane, headway, car-following decisions, lane-change intents | nothing at the vehicle level |

The trade-off curve is steep:

| | macro | meso | micro |
|---|---|---|---|
| Behavioural realism | low | medium | high |
| Compute cost per simulated hour | tiny | small | large |
| Vehicle identity preserved | no | yes (as packet) | yes (full state) |
| Typical use | regional planning forecasts | network-level operations, DTA equilibrium | intersection-level analysis, ITS evaluation |

SimForge ships **meso** and **micro**. It does not ship a macro mode,
all three engines (SUMO, MATSim, DTALite) operate at meso or micro
resolution; the engines that *do* macro (e.g., legacy four-step models)
are outside SimForge's scope.

---

## 2. What each resolution captures and misses

### Micro, "every vehicle is an agent with full physics"

A microscopic simulator models each vehicle individually with
car-following + lane-changing + intersection-conflict logic. SUMO
micro updates each vehicle's state every `--step-length` seconds
(default 1.0 s, often 0.1 s for high-fidelity studies) using the
Krauss car-following model (see `doc/GLOSSARY.md::Krauss`).

**Captures:**

- Lane changes, lane drops, lane merges (per-car decisions)
- Car-following dynamics (a Toyota braking causes the Honda behind it to brake)
- Gap acceptance at unsignalized intersections ("does this turning car find a gap?")
- Per-vehicle queue position (front-of-queue vehicles depart first when signal turns green)
- Signal-timing effects on individual cars (did this car make the green?)
- Driver heterogeneity (different reaction times, desired speeds)
- Headway distributions

**Misses:**

- Nothing at the vehicle level. (Edge cases: pedestrian interactions,
  weather, mechanical failures, typically modeled by extensions.)

**Cost shape:** Roughly **O(N_vehicles × simulated_seconds /
step_length)**. Doubling vehicles doubles cost; halving step length
doubles cost.

### Meso, "vehicles are packets queueing on links"

A mesoscopic simulator treats each link as a queue with a service rate.
Vehicles enter, wait in queue, get served, and exit. There's no notion
of *which lane* a vehicle is in, the link is one fat aggregated
service unit.

**Captures:**

- Link travel time as a function of queue length
- Queue spillback (when a downstream link's queue overflows back into the upstream link)
- Aggregate signal-controlled throughput (cycle-length, green-split effects)
- Network-level congestion patterns
- OD flow allocation under equilibrium (in DTA variants like DTALite)

**Misses:**

- Lane-level behavior (lane changes are smoothed away)
- Car-following effects (no headway dynamics; throughput is a fixed rate)
- Gap acceptance (intersections are modeled as queue-service points)
- Lane drops and merges (no representation of which lane a vehicle is in)
- Driver heterogeneity (every vehicle is "average")

**Cost shape:** Roughly **O(N_links × simulated_seconds / event_step)**.
Near-constant in vehicle count, adding vehicles only adds to a queue
counter, not new physics calculations. This is why meso is 10–100× faster
than micro on the same scenario.

### Macro, "flow as fluid density"

Not used by SimForge. A macroscopic simulator treats traffic as a
continuous fluid: each link has a density (veh/km), a flow (veh/h),
and a velocity (km/h) related by the fundamental traffic-flow equation
*flow = density × velocity*. Individual vehicles do not exist as
distinct entities.

Mentioned here only for taxonomy completeness, SimForge's `mode`
column (`car`, `transit`, `bike`, `walk` in `demand.csv`) operates
on individual trip records, so macro is out of scope by construction.

---

## 3. Per-engine support matrix

| Engine | Meso | Micro | Macro |
|---|---|---|---|
| **SUMO** | ✓ (`mesosim`) | ✓ (default) | ✗ |
| **MATSim** | ✓ (only mode) | ✗ | ✗ |
| **DTALite** | static path-based UE assignment, as SimForge runs it (not a within-day simulation) | ✗ | ✗ |

**Key implication for SimForge:** SUMO and MATSim are compared with SUMO
in **meso**, where both are queue-based traffic-flow models, so the
comparison is between two queue implementations rather than two
paradigms. DTALite, as SimForge runs it, is a static assignment; it is
compared on run time and, where its one-hour period fits the demand, on
travel time, but its outputs answer a route-assignment question and are
not pooled with SUMO's or MATSim's. A cross-engine comparison at micro
would be SUMO alone.

This drives the runspec design:

- `runspecs/benchmark_small.yaml` runs **meso** for SUMO, MATSim and
  DTALite, and `benchmark_large.yaml` for SUMO and MATSim, with the Q1-Q3
  input audit before any comparison.
- SUMO **micro** is included separately as a *within-engine* comparison
  on smaller bundles (chicago_1k_car, nyc_10k_car) to show how much the
  two SUMO resolutions differ on the same scenario.

The `ENGINE_SUPPORTED_MODES` constant in `run.py` enforces this:
asking for `--engine matsim --mode micro` raises a validation error
before any cell starts.

---

## 4. Why SimForge compares engines at meso

The input audit (`doc/ARCHITECTURE.md` §1) checks that every adapter
receives the same canonical input. Comparing MATSim to SUMO micro would
add a resolution difference on top of the engine difference, so:

- **Cross-engine comparisons**: SUMO meso against MATSim's QSim. Identical
  inputs do not make the two engines equivalent; their default settings
  still differ and are aligned one at a time in the 2026 paper's settings
  ladder (`study_results/`). With one implementation per paradigm, what
  remains is an engine effect that cannot be split into paradigm and
  implementation.
- **Within-engine resolution comparison**: SUMO meso vs SUMO micro on the
  same bundle, showing how much vehicle-level detail changes SUMO's
  result and at what cost. With no observed traffic in scope, the
  meso-micro gap is a difference between two models, not a measure of
  either one's accuracy.

---

## 5. Measured cost and seed stability (thesis study, v1.0 code)

From the thesis study's small-tier matrix (`runspecs/benchmark_small.yaml`,
five seeds, Pitzer; see `doc/REPRODUCING.md` for why the current code
gives different numbers):

| Scenario | Trips | SUMO meso engine time | SUMO micro engine time | Micro / Meso |
|---|---:|---:|---:|---:|
| `chicago_1k_car` | 1,000 | 9.5 s | 15.7 s | **1.7×** |
| `nyc_10k_car` | 10,000 | 19.9 s | 179.4 s | **9.0×** |

The ratio grows with trip count as micro's per-vehicle interactions
dominate. Seed stability (R over five seeds) in the same runs:

| Scenario | SUMO meso R | SUMO micro R |
|---|---:|---:|
| `chicago_1k_car` | 0.998 | 0.995 |
| `nyc_10k_car` | 0.956 | 0.973 |

R below 1 reflects seed-dependent randomness in SUMO (random speed
factors in both modes, plus the Krauss sigma in micro). MATSim at
`lastIteration=0` stays close to 1 (R ≥ 0.998 in the 2026 paper's runs),
and DTALite takes no seed. Each run is still byte-identical when rerun
with the same seed.

SUMO micro has not been run at the 200K and 500K tiers.

---

## 9. Where this lives in the code

- `run.py`, `--mode meso|micro` CLI flag; `ENGINE_SUPPORTED_MODES`
  enforces per-engine compatibility.
- `runspecs/*.yaml` `mode:` field per cell; `benchmark_large.yaml`
  declares the full meso + SUMO-micro matrix.
- `adapters/sumo/sumo_adapter.py`, passes `--mesosim` to SUMO when
  `mode=meso`; default is micro.
- `adapters/matsim/`, `adapters/dtalite/`, mode is informational:
  they always run their native paradigm; `run.py`'s
  `ENGINE_SUPPORTED_MODES` rejects `mode=micro` for them.
- `evaluation/audit_fairness.py::_discover_modes`, walks each
  scenario directory listing modes present on disk per cell.
- `tests/test_adapter_determinism.py`, covers both meso and micro
  byte-identity (where the engine supports both).

---

## References

- `doc/GLOSSARY.md`, short Mesoscopic / Microscopic / Krauss /
  PCE / DTA entries link back to this doc for the long form.
- `doc/ARCHITECTURE.md`, fairness contract, engine compatibility
  matrix.
- `doc/MODELGEN_AND_MODES.md`, the *other* meaning of "mode" in
  SimForge: travel mode (car/transit/bike/walk), not simulation
  resolution. Easy source of confusion.
- `doc/RESULTS_GUIDE.md` §2, `run.py` vs `run_benchmark.py`
  side-by-side, including the `--mode` flag and runspec `mode:` field.
