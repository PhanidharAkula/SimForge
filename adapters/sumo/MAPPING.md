# SUMO Adapter Mapping Documentation

This document describes how SimForge canonical schema files are translated into SUMO-specific input files.

## Overview

The SUMO adapter performs a deterministic, one-to-one mapping from the canonical scenario bundle to SUMO's native XML formats.

```
CANONICAL                          SUMO
─────────────────────────────────────────────────────
network.xml  ───┬──►  nodes.nod.xml
                │     edges.edg.xml
                └──►  net.net.xml (via netconvert)

demand.csv   ──────►  routes.rou.xml ──►  connections.con.xml (route moves, into netconvert)

signals.xml  ──────►  (not used: every node is typed priority, no signal programs)

config.xml   ──────►  toy.sumocfg
```

---

## Network Mapping

### Nodes: `network.xml` → `nodes.nod.xml`

| Canonical Attribute | SUMO Attribute | Transformation                 |
| ------------------- | -------------- | ------------------------------ |
| `node/@id`          | `node/@id`     | Direct copy                    |
| `node/@x`           | `node/@x`      | Direct copy                    |
| `node/@y`           | `node/@y`      | Direct copy                    |
| `node/@type`        | `node/@type`   | Maps to `"priority"` (default) |

**Example:**

Canonical:

```xml
<node id="n1" x="0.0" y="0.0" type="intersection" />
```

SUMO:

```xml
<node id="n1" x="0.0" y="0.0" type="priority"/>
```

### Links: `network.xml` → `edges.edg.xml`

| Canonical Attribute | SUMO Attribute           | Transformation      |
| ------------------- | ------------------------ | ------------------- |
| `link/@id`          | `edge/@id`               | Direct copy         |
| `link/@from`        | `edge/@from`             | Direct copy         |
| `link/@to`          | `edge/@to`               | Direct copy         |
| `link/@lanes`       | `edge/@numLanes`         | Direct copy         |
| `link/@speed_limit` | `edge/@speed`            | Direct copy (m/s)   |
| `link/@length`      | `edge/@length`           | Direct copy (m); keeps canonical lengths instead of netconvert's geometric recomputation |

**Example:**

Canonical:

```xml
<link id="l1" from="n1" to="n2" length="100.0" lanes="1" speed_limit="13.9" />
```

SUMO:

```xml
<edge id="l1" from="n1" to="n2" numLanes="1" speed="13.9" length="100.0"/>
```

### Network Generation: `netconvert`

The adapter uses SUMO's `netconvert` tool to build the final network
(`--proj.plain-geo` keeps the WGS84 lon/lat inputs from being read as
meters, which used to produce sub-meter lane lengths):

```bash
netconvert --node-files nodes.nod.xml \
           --edge-files edges.edg.xml \
           --connection-files connections.con.xml \
           --output-file net.net.xml \
           --proj.plain-geo
```

`connections.con.xml` declares every edge-to-edge move the routes make (`<connection from="a" to="b"/>`, lanes left to netconvert), so the routes are built first and netconvert runs after them. Left to itself, netconvert guesses each junction's connections and drops some moves the shared routes use: every U-turn under `--no-turnarounds` (passed until 2026-10) and a few ordinary turns at junctions whose geometry it reads as ambiguous. MATSim drives any move the routes make, and SUMO loads such a route too (`--ignore-route-errors`) but strands the vehicle at the missing move until a jam teleport carries it on. In the v1 bundles 0.3% to 9.3% of trips per scenario hit one. After netconvert the adapter checks that `net.net.xml` has a connection for every route move and fails the prep if one is missing.

This generates:

- Junction geometry and connections
- Lane-level detail
- Internal edges for turning movements

---

## Demand Mapping

### Trips: `demand.csv` → `routes.rou.xml`

| Canonical Column      | SUMO Element/Attribute | Transformation            |
| --------------------- | ---------------------- | ------------------------- |
| `trip_id`             | `vehicle/@id`          | Prefixed with `veh_`      |
| `origin_node_id`      | (route computation)    | Route start               |
| `destination_node_id` | (route computation)    | Route end                 |
| `departure_time_s`    | `vehicle/@depart`      | Direct copy (seconds)     |
| `mode`                | `vehicle/@type`        | `car` → `simforge_car` (V11+ canonical vType, see below) |

### Route Computation

Each trip gets its **fastest route at free flow**: the path with the least sum of link length / speed limit, the default cost of SUMO's own router. The search is a Dijkstra over `(node, last_link)` states, so it respects the V5+ `<turn_restrictions>` block in `network.xml` (`pipeline/network/routing.py`). Normally the harness computes these routes once per scenario in `adapters/common/canonical_routes.py` and hands them to both the SUMO and the MATSim adapter; the standalone CLI routes here with the same search and costs, and the two produce byte-identical routes.

1. Build adjacency list and per-link free-flow time from the canonical links (length and speed floored at 0.1)
2. Build forbidden-move set from `<turn_restrictions>` via `pipeline/network/turn_restrictions.build_forbidden_moves`
3. For each trip, run `fastest_path_with_restrictions` from origin to destination, never traversing a `(from_link, via_node, to_link)` triple present in the forbidden set
4. **Fallback:** if no restriction-respecting path exists, retry without restrictions (`fastest_path`; the bundle-validation contract guarantees the trip is feasible at the SCC level, so this always succeeds)
5. Convert node path to edge IDs
6. Embed route directly in vehicle element

Ties between equal-cost routes go to the link listed first in `network.xml`, so routes are deterministic. Until 2026-10 (the v1 runs) routes were the path with the fewest links, by breadth-first search; `compute_canonical_routes(..., algorithm="bfs")` still produces them.
The `purpose` and `dest_source` columns on `demand.csv` (V5+ Phase 9)
are read-by-name and ignored, they don't affect route computation.

**Example:**

Canonical (`demand.csv`):

```csv
trip_id,origin_node_id,destination_node_id,departure_time_s,mode
t1,n1,n4,0,car
```

Route computation:

```
fastest(n1 → n4) = [n1, n2, n4]
Edge path = [l1, l7]  (n1→n2, n2→n4)
```

SUMO (`routes.rou.xml`):

```xml
<routes>
  <vType id="simforge_car" vClass="passenger" guiShape="passenger"
         length="5.0" minGap="2.5" width="1.8"
         maxSpeed="40.0" accel="2.6" decel="4.5" sigma="0.5"/>

  <vehicle id="veh_t1" type="simforge_car" depart="0">
    <route edges="l1 l7"/>
  </vehicle>
</routes>
```

### Vehicle type (V11+)

Pre-V11 the adapter emitted ``<vehicle>`` elements without a ``type=``
attribute, which fell back to SUMO's built-in ``DEFAULT_VEHTYPE``. That
was implicit (any SUMO version change could silently shift the
parameters) and inconsistent with the MATSim adapter's hardcoded values.

V11+ emits an explicit ``<vType id="simforge_car" .../>`` block at the
top of ``routes.rou.xml`` and references it on every ``<vehicle>``. The
parameters are pulled from ``adapters/common/vehicle_types.py``, a
single source of truth shared across SUMO, MATSim, and DTALite. See
that module's docstring for the cross-engine alignment rationale and
``CHANGELOG.md`` Phase 11 for the full history.

Canonical values (SUMO idiom, physical length + safety gap separate):

| Attribute   | Value | Meaning |
|---|---|---|
| `vClass`    | `passenger` | Standard private car class |
| `length`    | 5.0 m | Physical body length |
| `minGap`    | 2.5 m | Comfort gap to next vehicle |
| `width`     | 1.8 m | Cosmetic in mobsim, used for animations |
| `maxSpeed`  | 40 m/s | Free-flow ceiling, edge `speed` clamps |
| `accel`     | 2.6 m/s² | Comfortable acceleration |
| `decel`     | 4.5 m/s² | Comfortable deceleration |
| `sigma`     | 0.5 | Krauss model driver imperfection |

SUMO's effective queue spacing per vehicle = ``length + minGap = 7.5 m``,
which equals MATSim's ``length`` attribute (MATSim folds the gap into a
single value). Both adapters thus pack vehicles identically into queues.

---

## Signals Mapping

### Traffic Lights: `signals.xml` → SUMO TLS

| Canonical Attribute        | SUMO Attribute    | Transformation                |
| -------------------------- | ----------------- | ----------------------------- |
| `junction/@id`             | `tlLogic/@id`     | Direct copy                   |
| `junction/@cycle_length_s` | (sum of phases)   | Implicit                      |
| `phase/@duration_s`        | `phase/@duration` | Direct copy                   |
| `phase/@state`             | `phase/@state`    | Direct copy (SUMO convention) |

**Note:** The table above is the planned mapping; it is not implemented. The adapter reads `signals.xml` only to report whether a bundle has signals, writes every node as `type="priority"`, and generates no traffic-light programs, so SUMO runs every junction unsignalized (as MATSim does).

**State encoding (SUMO convention):**

- `G` = Green (protected)
- `g` = Green (permissive)
- `y` = Yellow
- `r` = Red

---

## Configuration Mapping

### Simulation Config: `config.xml` → `toy.sumocfg`

| Canonical Element    | SUMO Element        | Transformation |
| -------------------- | ------------------- | -------------- |
| `time/@start_time_s` | `time/begin/@value` | Direct copy    |
| `time/@end_time_s`   | `time/end/@value`   | Direct copy    |
| `random/@seed`       | (not yet mapped)    | Planned        |

**Generated SUMO config:**

```xml
<configuration>
  <input>
    <net-file value="net.net.xml" />
    <route-files value="routes.rou.xml" />
  </input>
  <time>
    <begin value="0" />
    <end value="3600" />
  </time>
  <output>
    <tripinfo-output value="tripinfo.xml" />
  </output>
</configuration>
```

### Run-time options

`run_sumo` always runs the generated `toy.sumocfg` with `--seed <N>` and `--ignore-route-errors` (plus `--mesosim` for mesoscopic cells), and writes SUMO's overall statistics to `stats.xml` (`--statistic-output stats.xml --duration-log.statistics`) and its warnings to `sumo_warnings.log` (`--error-log`), which names every teleported vehicle (`parse_sumo_teleports`). Both are output only and leave the simulation unchanged. Runspec `engine_options` add:

| Option | Effect |
| ------ | ------ |
| `end_time_s` | `--end <N>`, overriding the scenario end time in `toy.sumocfg` (the command line wins over the config file) |
| `sumo_args` | a list appended to the command as given, e.g. `["--default.speeddev", "0", "--time-to-teleport", "-1"]` |

The eclipse-sumo wheel's `sumo` and `netconvert` are Python wrappers that start the real binary as a child process, so the adapter launches them through `run_engine_process` (`adapters/common/engine_binaries.py`): each gets its own process group, and a timeout kills the whole group, real binary included.

Everything else runs on SUMO 1.26.0 defaults, for example `--time-to-teleport 300`, `--max-depart-delay -1` and, in meso, `--meso-junction-control false` with `--meso-tauff 1.13`, `--meso-taufj 1.13`, `--meso-taujf 1.73`, `--meso-taujj 1.4`.

---

## Units

| Quantity    | Canonical Unit | SUMO Unit     | Conversion |
| ----------- | -------------- | ------------- | ---------- |
| Length      | meters         | meters        | None       |
| Speed       | m/s            | m/s           | None       |
| Time        | seconds        | seconds       | None       |
| Coordinates | CRS-dependent  | CRS-dependent | None       |

---

## Output Files

The adapter generates the following files in the output directory:

| File             | Description                       | Source      |
| ---------------- | --------------------------------- | ----------- |
| `nodes.nod.xml`  | SUMO node definitions             | network.xml |
| `edges.edg.xml`  | SUMO edge definitions             | network.xml |
| `net.net.xml`    | Complete SUMO network             | netconvert  |
| `routes.rou.xml` | Vehicle routes                    | demand.csv  |
| `connections.con.xml` | Every move the routes make, input to netconvert | routes.rou.xml |
| `toy.sumocfg`    | Simulation configuration          | config.xml  |
| `tripinfo.xml`   | **(Output)** Trip completion data | SUMO run    |
| `stats.xml`      | **(Output)** Vehicle and teleport counts (`<vehicles>`, `<teleports>`), read into `metrics.sumo_statistics` | SUMO run |
| `sumo_warnings.log` | **(Output)** SUMO warnings, one line per teleport start ("Teleporting vehicle ...") and per jump past the route end ("teleports beyond arrival edge"); `parse_sumo_teleports` turns it into per-vehicle teleport counts | SUMO run |

---

## Determinism Guarantees

The adapter ensures deterministic output through:

1. **Sorted iteration:** Nodes and edges are processed in sorted order by ID
2. **Deterministic routing:** equal-cost ties are broken by network link order
3. **Fixed netconvert flags:** Same flags produce same network structure
4. **No random sampling:** All mappings are one-to-one

To verify determinism:

```bash
# Run adapter twice
python -m adapters.sumo.cli scenarios/chicago_1k_car out/run1
python -m adapters.sumo.cli scenarios/chicago_1k_car out/run2

# Compare outputs (should be identical except for netconvert timestamp)
diff out/run1/routes.rou.xml out/run2/routes.rou.xml
```

---

## Limitations (v0)

1. **Signals:** Not simulated. Placement in `signals.xml` is OSM-grounded (V5+ Phase 6) with a fixed-time 2-phase 90 s placeholder timing, but the adapter generates no traffic-light programs.
2. **Vehicle types:** All vehicles use the canonical `simforge_car` vType (V11+; pre-V11 used SUMO's implicit `DEFAULT_VEHTYPE`). Within-bucket heterogeneity (taxis, motorcycles, trucks, carpools, all collapsed into the `car` JWTRNS bucket) is not modeled, every car-bucket trip simulates as the same sedan. See `doc/SCENARIO_GENERATION.md` §"Vehicle-type realism" for the V12 improvement path.
3. **Turn restrictions:** Enforced via the shared turn-restriction-aware pre-routing (V5+ Phase 7; fastest path since 2026-10), see "Route Computation" above. Restrictions that fully wall off an SCC-feasible trip cause a fall-back to unrestricted routing (rare).
4. **Trip chains:** V5+ Phase 9b/9c emits HBSchool chains as two separate `<vehicle>` rows; SUMO models them as independent vehicles, so chain agency is not preserved at simulation time.
5. **Multi-modal:** Only `car` mode supported (transit/bike/walk rows are filtered out by `feasibility.py` before reaching the SUMO writer).
6. **Large networks:** pre-routing in Python takes hours at the 200K and 500K tiers; the routes are cached per scenario.

---

## Future Enhancements

- [ ] Full traffic light integration via `--tls-file`
- [ ] Custom vehicle types from demand.csv
- [x] Dijkstra routing for weighted shortest paths (fastest free-flow routes, 2026-10)
- [x] `--seed` support (every run path passes `--seed <N>` to the binary)
- [ ] Edge-level capacity constraints
