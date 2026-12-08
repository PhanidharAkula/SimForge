# MATSim Adapter Mapping

## Overview

MATSim (Multi-Agent Transport Simulation) is an activity-based, mesoscopic traffic simulator that models individual agents and their daily activity plans. Unlike SUMO which simulates vehicles on links, MATSim simulates agents making activity-travel decisions.

**Key Reference**: MATSim: The Multi-Agent Transport Simulation (Horni et al., 2016)

## Fundamental Differences from SUMO

| Aspect             | SUMO                     | MATSim                          |
| ------------------ | ------------------------ | ------------------------------- |
| Unit of simulation | Vehicle                  | Agent (person)                  |
| Modeling approach  | Network-based            | Activity-based                  |
| Traffic flow       | Microscopic/Mesoscopic   | Queue-based mesoscopic          |
| Typical use        | Traffic engineering      | Urban planning, policy          |
| Input format       | XML (.net.xml, .rou.xml) | XML (network.xml, plans.xml)    |
| Iteration          | Single run               | Multi-iteration with replanning |

## Canonical → MATSim Mapping

### 1. Network Mapping

**Canonical network.xml → MATSim network.xml**

```xml
<!-- Canonical format -->
<network>
  <nodes>
    <node id="n1" x="0" y="0"/>
  </nodes>
  <links>
    <link id="l1" from="n1" to="n2" length="100" speed_limit="13.9" lanes="2"/>
  </links>
</network>

<!-- MATSim format -->
<network>
  <nodes>
    <node id="n1" x="0.0" y="0.0"/>
  </nodes>
  <links>
    <link id="l1" from="n1" to="n2"
          length="100.0"
          freespeed="13.9"
          capacity="1800"
          permlanes="2.0"
          modes="car"/>
  </links>
</network>
```

**Mapping Rules:**
| Canonical | MATSim | Notes |
|-----------|--------|-------|
| `node.id` | `node.id` | Direct mapping |
| `node.x`, `node.y` | `node.x`, `node.y` | Direct mapping (assumes same CRS) |
| `link.id` | `link.id` | Direct mapping |
| `link.from`, `link.to` | `link.from`, `link.to` | Direct mapping |
| `link.length` | `link.length` | In meters |
| `link.speed_limit` | `link.freespeed` | m/s |
| `link.lanes` | `link.permlanes` | Float in MATSim |
| (computed) | `link.capacity` | `lanes * 1800` veh/hour default; with `link_capacity_tau_s` set, SUMO meso's per-lane rate `lanes * 3600 / (tau + 7.5 / speed)` (see below) |
| (default) | `link.modes` | "car" for now |

### 2. Demand Mapping

**Canonical demand.csv → MATSim plans.xml**

MATSim uses "plans" which are activity chains for agents, not simple OD trips.

```csv
# Canonical demand.csv
trip_id,origin_node_id,destination_node_id,departure_time_s,mode
trip_1,n1,n4,28800,car
```

```xml
<!-- MATSim plans.xml -->
<population>
  <person id="person_trip_1">
    <plan>
      <activity type="h" link="l_near_n1" end_time="08:00:00"/>
      <leg mode="car"/>
      <activity type="w" link="l_near_n4"/>
    </plan>
  </person>
</population>
```

**Mapping Rules:**

- Each trip becomes a person with a 2-activity plan (home → work)
- `origin_node_id` → the first link (in network order) that ends at the origin node, with fallbacks when none fits (`find_link_for_origin`) → `home` activity location. The agent departs from the end of this link, so the link itself is not driven.
- `destination_node_id` → for a routed trip, the last link of the shared route (default `end_link_mode: route`), so MATSim drives exactly the route links SUMO drives; MATSim drives that link in full before arriving. With `end_link_mode: legacy` (the behaviour of the published v1 runs) it is instead the first link that starts at the destination node, which MATSim then also drives in full, often as a U-turn back along the last route link. Unrouted trips keep the legacy lookup.
- `departure_time_s` → `end_time` of first activity (seconds → HH:MM:SS)
- `mode` → `leg.mode`
- V5+ `purpose` and `dest_source` columns: read by name and ignored.
  Chain semantics from `HBSchool_AM` + `HBW_AM_chained` rows are not
  preserved, each row produces an independent `<person>` with its
  own 2-activity plan, even though both legs were emitted by the same
  parent's chain.

### Turn restrictions (V5+)

V5+ Phase 7 wires turn-restriction enforcement into the MATSim adapter.
For each trip the adapter uses the shared fastest free-flow route (`adapters/common/canonical_routes.py`, the same route SUMO gets; standalone, it routes with the same `pipeline/network/routing.fastest_path_with_restrictions` search), then writes a `<route type="links" start_link="..." end_link="...">interior</route>` per the MATSim 15 **population_v6** DTD. The engine drives the prescribed route verbatim and never crosses a forbidden movement. Routing falls back to an unrestricted search when no restriction-respecting path exists (rare; SCC-feasible by construction). The v1 runs used fewest-link BFS routes instead (see the SUMO MAPPING notes).

> Note: pre-V11.2 used the plans_v4 DTD, V11.2 corrected it to
> population_v6 because plans_v4's `<route>` element only accepts
> cost-optimisation `type` values (`dist|trav-time|num-nodes|num-intersects`)
> and treats text content as a *node* sequence, breaking V5 Phase 7's
> intent. population_v6 accepts arbitrary `type` (CDATA), explicit
> `start_link` / `end_link` attributes, and link-sequence interior
> content. Both DTDs ship in the same MATSim 15 JAR.

### Vehicle type (V11+)

`build_matsim_vehicles_xml` emits a single `<vehicleType id="car">`
sourced from `adapters/common/vehicle_types.py`, the same module SUMO
and DTALite read for their canonical values. MATSim's `<length>`
attribute is the *effective* spacing (physical + safety gap, per
MATSim convention), so it equals SUMO's `length + minGap` and the two
engines pack vehicles identically into queues:

```xml
<vehicleType id="car">
    <capacity seats="5" standingRoomInPersons="0"/>
    <length meter="7.5"/>     <!-- = SUMO length 5.0 + minGap 2.5 -->
    <width meter="1.8"/>      <!-- V11+ fix from 1.0 (motorcycle width) -->
    <maximumVelocity meterPerSecond="40.0"/>
    <passengerCarEquivalents pce="1.0"/>
    <networkMode networkMode="car"/>
    <flowEfficiencyFactor factor="1.0"/>
</vehicleType>
```

Pre-V11 the values were hardcoded inline in `matsim_adapter.py` with no
documentation of their cross-engine relationship; the `width=1.0`
value was implausible (cars are 1.7-2.0 m wide) but cosmetic in
MATSim's queue mobsim. V11+ centralises and corrects both. See
`CHANGELOG.md` Phase 11 for the full history.

**Within-bucket heterogeneity** (taxis JWTRNS=7, motorcycles JWTRNS=8,
trucks/vans within JWTRNS=1, carpool occupancy) is *not* modeled, every
car-bucket trip uses the same `<vehicleType id="car">`. See
`doc/SCENARIO_GENERATION.md` §"Vehicle-type realism" for the V12
improvement path.

### 3. Signals Mapping

MATSim has a separate signals extension. For v0, we can:

1. **Skip signals** - MATSim's queue model handles capacity constraints
2. **Future**: Map to MATSim's `signalSystems.xml`, `signalGroups.xml`, `signalControl.xml`

V5+ note: signal *placement* in the canonical `signals.xml` is now
OSM-grounded (`has_signal="true"` only, Phase 6), so when the future
mapping lands it will signalize the same set of intersections that
SUMO's TLS does.

### 4. Config Mapping

**Canonical config.xml → MATSim config.xml**

```xml
<!-- MATSim config.xml -->
<config>
  <module name="global">
    <param name="randomSeed" value="42"/>
    <param name="coordinateSystem" value="EPSG:4326"/>
  </module>

  <module name="network">
    <param name="inputNetworkFile" value="network.xml"/>
  </module>

  <module name="plans">
    <param name="inputPlansFile" value="plans.xml"/>
  </module>

  <module name="qsim">
    <param name="startTime" value="00:00:00"/>
    <param name="endTime" value="30:00:00"/>
    <param name="flowCapacityFactor" value="1.0"/>
    <param name="storageCapacityFactor" value="1.0"/>
  </module>

  <module name="controler">
    <param name="outputDirectory" value="./output"/>
    <param name="firstIteration" value="0"/>
    <param name="lastIteration" value="0"/>  <!-- default: one pass on the shared routes -->
  </module>

  <module name="planCalcScore">
    <!-- Scoring parameters -->
  </module>
</config>
```

**Key Differences:**

- MATSim typically runs multiple iterations with replanning
- By default SimForge runs **one pass** (`lastIteration=0`), so SUMO and MATSim drive the same routes and differ in how they move traffic and in their settings
- The replanning options below (`iterations`, `strategies`, `max_plan_memory`, `innovation_off_fraction`) run MATSim iterated instead, as the 2026 paper's Section VI-B does

**Per-run options** (runspec `engine_options`, see `MATSimConfig`):

| Option | Effect |
| ------ | ------ |
| `end_time_s` | qsim `endTime` (default 108000, i.e. 30:00:00) |
| `qsim_params` | qsim params overridden in place or appended, e.g. `{stuckTime: "300"}`; empty keeps the config above byte for byte |
| `link_capacity_tau_s` | link capacity = `lanes * 3600 / (tau + 7.5 / speed)`, SUMO 1.26.0 meso's per-lane rate for that speed limit (`MESegment.h`, `tauWithVehLength`; 7.5 m is the car's length plus gap); unset keeps `lanes * 1800` |
| `end_link_mode` | `route` (default) or `legacy`, see Demand Mapping above |

## Output Format

MATSim produces:

- `output_events.xml.gz` - Timestamped events (vehicle enters/leaves link, activity starts/ends)
- `output_legs.csv.gz` - Per-leg travel information
- `output_trips.csv.gz` - Per-trip summary

**Extracting Travel Times:**

```python
# From output_trips.csv
# Columns: person, trip_number, trip_id, dep_time, trav_time, wait_time, ...
# trav_time is in HH:MM:SS format
```

## Execution

```bash
# Run MATSim (requires Java; MATSim 15 uses RunMatsim, not Controler)
java -Xmx4g -cp matsim.jar org.matsim.run.RunMatsim config.xml

# Or using MATSim's built-in runner
matsim run config.xml
```

## Environment Requirements

| Component | Requirement              |
| --------- | ------------------------ |
| Java      | JDK 11+ (17 recommended) |
| MATSim    | 15.0                     |
| Memory    | 4GB+ for 50K agents      |

## Installation

```bash
# Download the pinned MATSim 15.0 JAR (see SETUP.md for the exact asset
# URL; upstream renamed the 15.0 release asset).

# Or via Maven for custom builds
```

## Expected Performance

| Scenario Size | SUMO (meso) | MATSim (1 iter) | Notes                    |
| ------------- | ----------- | --------------- | ------------------------ |
| 50K trips     | ~5 sec      | ~30 sec         | MATSim has more overhead |
| 500K trips    | ~1 min      | ~5 min          | Scales linearly          |
| 5M trips      | ~10 min     | ~1 hour         | Memory becomes factor    |

## Validation Strategy

1. Run both SUMO (mesoscopic) and MATSim on same scenario
2. Extract travel times from both outputs
3. Compute consistency metrics between the two engines (not accuracy, as neither is compared with observed traffic):
   - RMSE of travel times
   - Distribution comparison (KS test)
   - Correlation coefficient
