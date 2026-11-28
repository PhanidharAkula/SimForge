"""E1 step 4, part 2 (T-ITS revision, 2026-10-22): per-trip tables from the rev2 runs.

Runs inside the published container with the SimForge code mounted (for SimForge's own
parse_sumo_teleports and parse_sumo_statistics). SUMO and MATSim can come from different run sets:
since 2026-11-04 SUMO from the rev3 runs and MATSim from the rev2 runs. Usage:
    python extract.py <SUMO runs root> <MATSim runs root> <out dir> <workers>

Writes to <out dir>:
  static/<scenario>.csv.gz   one row per trip: trip, sched_dep (s), n_links, ff_exact (s, sum of
                             length / freespeed over the route), ff_matsim (s, MATSim's exact
                             free-flow time, part 1 formula), route_len (m)
  runs/<config>__<scenario>__s<seed>.csv.gz
                             one row per trip of the scenario:
                             SUMO:   trip, status (1 arrived, 2 teleported past its arrival edge,
                                     0 no tripinfo record), tt (duration + departDelay, s, from the
                                     scheduled departure), depart_delay, teleports, speed_factor
                             MATSim: trip, status (1 arrived, 0 not in output_trips), tt (trav_time,
                                     s, from the scheduled departure), wait (wait_time, s)
  summary.csv                one row per (config, scenario, seed): engine, run status and runtime
                             from the results JSON, trips, arrived, teleported past arrival,
                             teleport starts (log) and SUMO stats.xml counts
  checks.txt                 input identity and consistency checks (see check_* below)
"""
import csv, gzip, hashlib, json, math, os, sys
import xml.etree.ElementTree as ET
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, "/workspace/SimForge")
from adapters.sumo.sumo_adapter import parse_sumo_statistics, parse_sumo_teleports  # noqa: E402

SCENARIOS = ["chicago_1k_car", "nyc_10k_car", "la_50k_car", "chicago_200k_car", "nyc_500k_car"]
# E1_ONLY=chicago_1k_car,... restricts the scenarios (used for a quick test run).
if os.environ.get("E1_ONLY"):
    SCENARIOS = [s for s in SCENARIOS if s in os.environ["E1_ONLY"].split(",")]
SEEDS = [42, 43, 44, 45, 46]


def hms(x):
    h, m, s = x.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def build_static(args):
    sumo_root, matsim_root, out, scen = args
    mdir = matsim_root / "ladder_B0_matsim" / scen / "matsim/meso/seed_42"
    sdir = sumo_root / "ladder_B0_sumo" / scen / "sumo/meso/seed_42"
    length, fft = {}, {}
    for ev, el in ET.iterparse(mdir / "network.xml"):
        if el.tag == "link":
            length[el.get("id")] = float(el.get("length"))
            fft[el.get("id")] = float(el.get("length")) / float(el.get("freespeed"))
            el.clear()
    sumo = {}
    for ev, el in ET.iterparse(sdir / "routes.rou.xml"):
        if el.tag == "vehicle":
            sumo[el.get("id")[len("veh_"):]] = (float(el.get("depart")), el.find("route").get("edges").split())
            el.clear()
    rows, same, differ, dep_mismatch = [], 0, 0, 0
    for ev, el in ET.iterparse(mdir / "plans.xml"):
        if el.tag == "person":
            trip = el.get("id")[len("person_"):]
            act = el.find("plan/activity")
            route = el.find("plan/leg/route").text.split()
            driven = route[1:]
            sdep, sedges = sumo[trip]
            if driven == sedges:
                same += 1
            else:
                differ += 1
            dep = hms(act.get("end_time"))
            if dep != sdep:
                dep_mismatch += 1
            n = len(sedges)
            ff_exact = sum(fft[e] for e in sedges)
            ff_matsim = 1 + sum(math.floor(fft[e]) + 1 for e in sedges[:-1]) + math.floor(fft[sedges[-1]])
            rows.append((trip, int(sdep), n, round(ff_exact, 3), ff_matsim, round(sum(length[e] for e in sedges), 2)))
            el.clear()
    with gzip.open(out / "static" / f"{scen}.csv.gz", "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(["trip", "sched_dep", "n_links", "ff_exact", "ff_matsim", "route_len"])
        w.writerows(sorted(rows))
    return (f"{scen}: {len(rows)} trips; MATSim driven links == SUMO route edges {same}, differ {differ}; "
            f"MATSim plan departure != SUMO route depart {dep_mismatch}; SUMO vehicles without a MATSim plan "
            f"{len(sumo) - len(rows)}")


def extract_run(args):
    root, out, config, scen, seed, engine, trips = args
    d = root / config / scen / engine / "meso" / f"seed_{seed}"
    res_json = root / config / scen / f"benchmark_results_{config}.json"
    status, runtime = "missing", ""
    if res_json.exists():
        for r in json.loads(res_json.read_text()).get("results", []):
            if r.get("seed") == seed:
                status, runtime = r.get("status"), r.get("runtime_s")
    summ = {"config": config, "scenario": scen, "seed": seed, "engine": engine, "status": status,
            "runtime_s": runtime, "trips": len(trips)}
    if status != "success":
        return summ, []
    notes = []
    rec = {}
    if engine == "sumo":
        with open(d / "tripinfo.xml", encoding="utf-8") as f:
            for line in f:
                if "<tripinfo " not in line:
                    continue
                s = line.strip()
                # Records are one line each; one with child elements opens with ">" instead of
                # "/>", so close it to parse the attributes alone.
                el = ET.fromstring(s if s.endswith("/>") else s[:-1] + "/>")
                trip = el.get("id")[len("veh_"):]
                arrival = float(el.get("arrival"))
                tt = float(el.get("duration")) + float(el.get("departDelay"))
                rec[trip] = (2 if arrival < 0 else 1, round(tt, 2), float(el.get("departDelay")), el.get("speedFactor"))
        tele = parse_sumo_teleports(d / "sumo_warnings.log")
        stats = parse_sumo_statistics(d / "stats.xml")
        tele_starts = sum(tele.values())
        summ.update({"arrived": sum(1 for v in rec.values() if v[0] == 1),
                     "teleported_past_arrival": sum(1 for v in rec.values() if v[0] == 2),
                     "teleport_starts_log": tele_starts,
                     "stats_teleports_total": stats.get("teleports", {}).get("total"),
                     "stats_loaded": stats.get("vehicles", {}).get("loaded"),
                     "stats_inserted": stats.get("vehicles", {}).get("inserted"),
                     "stats_running": stats.get("vehicles", {}).get("running"),
                     "stats_waiting": stats.get("vehicles", {}).get("waiting")})
        if summ["stats_teleports_total"] is not None and int(summ["stats_teleports_total"]) != tele_starts:
            notes.append(f"{config} {scen} s{seed}: teleport starts in log {tele_starts} != stats.xml "
                         f"{summ['stats_teleports_total']}")
        unknown = [v for v in rec if v not in trips]
        if unknown:
            notes.append(f"{config} {scen} s{seed}: {len(unknown)} tripinfo ids not in the static table")
        header = ["trip", "status", "tt", "depart_delay", "teleports", "speed_factor"]
        rows = []
        for t in trips:
            r = rec.get(t)
            k = tele.get("veh_" + t, 0)
            rows.append((t, r[0], r[1], r[2], k, r[3]) if r else (t, 0, "", "", k, ""))
    else:
        dep_bad = 0
        with gzip.open(d / "output/output_trips.csv.gz", "rt") as f:
            for row in csv.DictReader(f, delimiter=";"):
                trip = row["person"][len("person_"):]
                rec[trip] = (1, hms(row["trav_time"]), hms(row["wait_time"]))
                if int(hms(row["dep_time"])) != trips.get(trip, -1):
                    dep_bad += 1
        summ.update({"arrived": len(rec), "teleported_past_arrival": 0})
        if dep_bad:
            notes.append(f"{config} {scen} s{seed}: {dep_bad} MATSim dep_time != scheduled departure")
        unknown = [v for v in rec if v not in trips]
        if unknown:
            notes.append(f"{config} {scen} s{seed}: {len(unknown)} MATSim trips not in the static table")
        header = ["trip", "status", "tt", "wait"]
        rows = [(t, 1, rec[t][1], rec[t][2]) if t in rec else (t, 0, "", "") for t in trips]
    with gzip.open(out / "runs" / f"{config}__{scen}__s{seed}.csv.gz", "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    return summ, notes


def main():
    sumo_root, matsim_root = Path(sys.argv[1]), Path(sys.argv[2])
    out, workers = Path(sys.argv[3]), int(sys.argv[4])
    (out / "static").mkdir(parents=True, exist_ok=True)
    (out / "runs").mkdir(parents=True, exist_ok=True)
    checks = []
    with Pool(min(workers, len(SCENARIOS))) as p:
        for line in p.map(build_static, [(sumo_root, matsim_root, out, s) for s in SCENARIOS]):
            checks.append(line)
            print(line, flush=True)

    # The shared inputs must be the same in every configuration: SUMO routes.rou.xml and MATSim
    # plans.xml (seed_42 of each config; seeds within a config are hardlinks of one prepared cache).
    roots = {"sumo": sumo_root, "matsim": matsim_root}
    configs = {e: sorted(p.name for p in roots[e].iterdir() if p.is_dir() and p.name.endswith("_" + e)) for e in roots}
    for scen in SCENARIOS:
        for engine, fname in (("sumo", "routes.rou.xml"), ("matsim", "plans.xml")):
            sums = {}
            for c in configs[engine]:
                f = roots[engine] / c / scen / engine / "meso" / "seed_42" / fname
                if f.exists():
                    sums.setdefault(md5(f), []).append(c)
            line = f"{scen} {engine} {fname}: {len(sums)} distinct across {sum(len(v) for v in sums.values())} configs"
            checks.append(line)
            print(line, flush=True)

    trips_by_scen = {}
    for scen in SCENARIOS:
        with gzip.open(out / "static" / f"{scen}.csv.gz", "rt") as f:
            trips_by_scen[scen] = {r["trip"]: int(r["sched_dep"]) for r in csv.DictReader(f)}
    jobs = []
    for engine, cs in configs.items():
        for c in cs:
            for scen in SCENARIOS:
                if (roots[engine] / c / scen).exists():
                    for seed in SEEDS:
                        jobs.append((roots[engine], out, c, scen, seed, engine, trips_by_scen[scen]))
    # Largest scenarios first so the long ones start early.
    jobs.sort(key=lambda j: -len(j[6]))
    summaries = []
    with Pool(workers) as p:
        for summ, notes in p.imap_unordered(extract_run, jobs):
            summaries.append(summ)
            checks.extend(notes)
            print(f"{summ['config']} {summ['scenario']} s{summ['seed']}: {summ['status']}, arrived "
                  f"{summ.get('arrived', '-')}", flush=True)
    keys = ["config", "scenario", "seed", "engine", "status", "runtime_s", "trips", "arrived",
            "teleported_past_arrival", "teleport_starts_log", "stats_teleports_total", "stats_loaded",
            "stats_inserted", "stats_running", "stats_waiting"]
    summaries.sort(key=lambda s: (s["config"], SCENARIOS.index(s["scenario"]), s["seed"]))
    with open(out / "summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for s in summaries:
            w.writerow({k: s.get(k, "") for k in keys})
    checks.append(f"runs extracted: {len(summaries)}; by status: "
                  + str({st: sum(1 for s in summaries if s['status'] == st) for st in {s['status'] for s in summaries}}))
    (out / "checks.txt").write_text("\n".join(checks) + "\n")
    print("\n".join(checks[-3:]), flush=True)


if __name__ == "__main__":
    main()
