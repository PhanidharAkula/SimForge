"""Fixed-network sweep (T-ITS revision, E2), analysis step 2: per-trip tables, with E1's extraction code unchanged.

Runs inside the published container with the rev3 code mounted (E1's extract.py imports SimForge's SUMO parsers), with E1's scripts at /workspace/step4 and the run links from make_roots.py. Usage: python extract_sweep.py <workers>

Writes, under ~/simforge_sweep_runs/analysis:
  tables/    static/, routes/, runs/, summary.csv, checks.txt: E1's extract.py over the 23 levels in roots/, plus E1's own tables for nyc_500k. SUMO C3a ran on seed 42 only, because its seeds gave identical results wherever E1 could compare them, so its table also stands for seeds 43-46, as E1's long C3a run did; run_status in summary.csv says so.
  partial/   10:00 tables of the SUMO C3a runs stopped at their 12-hour limit (Chicago 300k, NYC 400k), made as E1's nyc500k_partial did, plus E1's for nyc_500k, and the MATSim C3a tables they are compared with.
  long/      nyc_500k's C3a at 30:00, from E1's long run.
  levelnet/  SUMO's tables for the runs on each level's own net, with links to static/, routes/ and the MATSim tables in tables/.
  extract_checks.txt
"""
import collections, csv, gzip, hashlib, json, os, shutil, sys
import xml.etree.ElementTree as ET
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, "/workspace/step4")
from sweep_common import A, CUT, E1_LONG, E1_PARTIAL, E1_TABLES, END_10, FROM_E1, LEVELS, MATSIM_CONFIGS, SEEDS, SUMO_CONFIGS  # noqa: E402
import extract  # noqa: E402  (E1's, unchanged)
from adapters.sumo.sumo_adapter import parse_sumo_teleports  # noqa: E402

KEYS = ["config", "scenario", "seed", "engine", "status", "runtime_s", "trips", "arrived", "teleported_past_arrival", "teleport_starts_log", "stats_teleports_total",
        "stats_loaded", "stats_inserted", "stats_running", "stats_waiting", "run_status"]
STANDS = "success, seed 42 run"
checks = []


def note(text):
    checks.append(text)
    print(text, flush=True)


def content_md5(path):
    with gzip.open(path, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def read_summary(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def write_summary(path, rows, keys=KEYS):
    order = {s: i for i, s in enumerate(LEVELS)}
    rows.sort(key=lambda r: (r["config"], order[r["scenario"]], int(r["seed"])))
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in keys})


def stand_in(rows, runs_dir):
    """SUMO C3a seeds 43-46: the seed-42 table, where only seed 42 ran and it finished. Returns the levels done."""
    done = []
    by = {(r["config"], r["scenario"], int(r["seed"])): r for r in rows}
    for (cfg, scen, seed), r in by.items():
        if cfg != "ladder_C3a_sumo" or seed != 42 or r["status"] != "success":
            continue
        others = [by.get((cfg, scen, s)) for s in SEEDS[1:]]
        kinds = {o and o["status"] for o in others}
        if kinds == {"success"}:
            continue  # E1's la_50k on its own net ran all five seeds
        if kinds != {"missing"}:
            raise SystemExit(f"{cfg} {scen}: seeds 43-46 have status {kinds}, expected all missing or all success")
        for s, other in zip(SEEDS[1:], others):
            shutil.copy(runs_dir / f"{cfg}__{scen}__s42.csv.gz", runs_dir / f"{cfg}__{scen}__s{s}.csv.gz")
            other.update({k: r[k] for k in r if k not in ("seed", "run_status")})
            other["run_status"] = STANDS
        done.append(scen)
    return done


def export_routes(scen):
    """E1's routes_export.py for one level: each trip's shared route, for GEH."""
    rows = []
    for _ev, el in ET.iterparse(A / "roots/sumo/ladder_B0_sumo" / scen / "sumo/meso/seed_42/routes.rou.xml"):
        if el.tag == "vehicle":
            rows.append((el.get("id")[len("veh_"):], el.find("route").get("edges")))
            el.clear()
    rows.sort()
    with gzip.open(A / "tables/routes" / f"{scen}.csv.gz", "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(["trip", "edges"])
        w.writerows(rows)
    return f"{scen}: {len(rows)} routes exported"


def partial_table(args):
    """E1's nyc500k_partial table for one cut run: tripinfo records are written in arrival order, so the file holds every arrival up to its last complete record. Arrivals by 10:00 are kept and every later trip is status 0, so only the 10:00 window means anything."""
    scen, trips = args
    cfg, seed = "ladder_C3a_sumo", 42
    d = A / "roots/sumo" / cfg / scen / "sumo/meso" / f"seed_{seed}"
    run_status = next(r.get("status") for r in json.loads((A / "roots/sumo" / cfg / scen / f"benchmark_results_{cfg}.json").read_text())["results"] if r.get("seed") == seed)
    rec, last, backward, negative, cut, mismatch, records = {}, -1.0, 0, 0, 0, 0, 0
    with open(d / "tripinfo.xml", encoding="utf-8") as f:
        for line in f:
            if "<tripinfo " not in line:
                continue
            s = line.strip()
            if not s.endswith(">"):
                cut += 1  # the record the time limit cut off
                continue
            el = ET.fromstring(s if s.endswith("/>") else s[:-1] + "/>")
            arrival = float(el.get("arrival"))
            records += 1
            if arrival < 0:
                negative += 1
                continue
            backward += arrival < last
            last = max(last, arrival)
            if arrival <= END_10:
                trip = el.get("id")[len("veh_"):]
                tt = float(el.get("duration")) + float(el.get("departDelay"))
                mismatch += abs(trips[trip] + tt - arrival) > 1e-6
                rec[trip] = (round(tt, 2), float(el.get("departDelay")), el.get("speedFactor"))
    tele = parse_sumo_teleports(d / "sumo_warnings.log")
    rows = [(t, 1, rec[t][0], rec[t][1], tele.get("veh_" + t, 0), rec[t][2]) if t in rec else (t, 0, "", "", tele.get("veh_" + t, 0), "") for t in trips]
    out = A / "partial/runs" / f"{cfg}__{scen}__s{seed}.csv.gz"
    with gzip.open(out, "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(["trip", "status", "tt", "depart_delay", "teleports", "speed_factor"])
        w.writerows(rows)
    ok = last > END_10 and backward == 0 and negative == 0 and mismatch == 0 and run_status == "timeout"
    return (f"partial {cfg} {scen} s{seed}: run status {run_status}, complete records {records}, cut records {cut}, last arrival {last:.0f} s, arrival steps backward {backward}, "
            f"negative arrivals {negative}, teleport starts {sum(tele.values())}, finished by {END_10} s {len(rec)}, scheduled departure + travel time != arrival {mismatch}"
            + ("" if ok else " | CHECK FAILED"))


def trips_of_static(path):
    with gzip.open(path, "rt") as f:
        return {r["trip"]: int(r["sched_dep"]) for r in csv.DictReader(f)}


def main():
    workers = int(sys.argv[1])

    # tables/: E1's extraction over the 23 levels, then nyc_500k from E1's tables
    extract.SCENARIOS = [s for s in LEVELS if s != FROM_E1]
    extract.SEEDS = SEEDS
    sys.argv = ["extract.py", str(A / "roots/sumo"), str(A / "roots/matsim"), str(A / "tables"), str(workers)]
    extract.main()
    t = A / "tables"
    (t / "routes").mkdir(exist_ok=True)
    with Pool(min(workers, len(extract.SCENARIOS))) as p:
        for line in p.map(export_routes, extract.SCENARIOS):
            note(line)
    rows = read_summary(t / "summary.csv")
    for sub in ("static", "routes"):
        shutil.copy(E1_TABLES / sub / f"{FROM_E1}.csv.gz", t / sub)
    for r in read_summary(E1_TABLES / "summary.csv"):
        if r["scenario"] == FROM_E1 and r["config"] in SUMO_CONFIGS + MATSIM_CONFIGS:
            rows.append(r)
            if r["status"] == "success":
                shutil.copy(E1_TABLES / "runs" / f"{r['config']}__{FROM_E1}__s{r['seed']}.csv.gz", t / "runs")
    for r in rows:
        r["run_status"] = r["status"]
    note(f"tables: SUMO C3a seed 42 stands for seeds 43-46 at {len(stand_in(rows, t / 'runs'))} levels")
    write_summary(t / "summary.csv", rows)
    status = {(r["config"], r["scenario"], int(r["seed"])): r for r in rows}
    note(f"tables: {len(rows)} summary rows; by status {dict(sorted(collections.Counter(r['status'] for r in rows).items()))}; by run status {dict(sorted(collections.Counter(r['run_status'] for r in rows).items()))}")

    # la_50k's MATSim tables must equal E1's, read from the same runs
    same = [content_md5(t / "runs" / f"{c}__la_50k_car__s{s}.csv.gz") == content_md5(E1_TABLES / "runs" / f"{c}__la_50k_car__s{s}.csv.gz") for c in MATSIM_CONFIGS for s in SEEDS]
    note(f"la_50k MATSim tables equal to E1's: {sum(same)} of {len(same)}")

    # partial/: the cut runs at 10:00, and nyc_500k's from E1
    pdir = A / "partial"
    for sub in ("runs", "static", "routes"):
        (pdir / sub).mkdir(parents=True, exist_ok=True)
    prow = []
    for scen in CUT + [FROM_E1]:
        for sub in ("static", "routes"):
            shutil.copy(t / sub / f"{scen}.csv.gz", pdir / sub)
        for s in SEEDS:
            shutil.copy(t / "runs" / f"ladder_C3a_matsim__{scen}__s{s}.csv.gz", pdir / "runs")
            prow.append({"config": "ladder_C3a_matsim", "scenario": scen, "seed": s, "status": "success", "run_status": "success, copied from tables"})
    with Pool(len(CUT)) as p:
        for line in p.map(partial_table, [(scen, trips_of_static(t / "static" / f"{scen}.csv.gz")) for scen in CUT]):
            note(line)
    for scen in CUT:
        if status[("ladder_C3a_sumo", scen, 42)]["status"] != "timeout":
            raise SystemExit(f"{scen}: SUMO C3a expected to be cut")
        for s in SEEDS:
            if s != 42:
                shutil.copy(pdir / "runs" / f"ladder_C3a_sumo__{scen}__s42.csv.gz", pdir / "runs" / f"ladder_C3a_sumo__{scen}__s{s}.csv.gz")
            prow.append({"config": "ladder_C3a_sumo", "scenario": scen, "seed": s, "status": "success", "run_status": "timeout" if s == 42 else "timeout, seed 42 run"})
    for r in read_summary(E1_PARTIAL / "summary.csv"):
        if r["config"] == "ladder_C3a_sumo":
            shutil.copy(E1_PARTIAL / "runs" / f"ladder_C3a_sumo__{FROM_E1}__s{r['seed']}.csv.gz", pdir / "runs")
            prow.append(r)
    write_summary(pdir / "summary.csv", prow, ["config", "scenario", "seed", "status", "run_status"])
    note(f"partial: {len(prow)} summary rows for {CUT + [FROM_E1]}")

    # long/: nyc_500k's C3a at 30:00, E1's long run
    ldir = A / "long"
    for sub in ("runs", "static", "routes"):
        (ldir / sub).mkdir(parents=True, exist_ok=True)
        if sub != "runs":
            shutil.copy(t / sub / f"{FROM_E1}.csv.gz", ldir / sub)
    lrow = read_summary(E1_LONG / "summary.csv")
    for r in lrow:
        shutil.copy(E1_LONG / "runs" / f"{r['config']}__{FROM_E1}__s{r['seed']}.csv.gz", ldir / "runs")
    write_summary(ldir / "summary.csv", lrow, ["config", "scenario", "seed", "status", "run_status"])
    note(f"long: {len(lrow)} summary rows, run status {sorted({r['run_status'] for r in lrow})}")

    # levelnet/: SUMO on each level's own net, against the same MATSim tables
    v = A / "levelnet"
    (v / "runs").mkdir(parents=True, exist_ok=True)
    for sub in ("static", "routes"):
        if not (v / sub).exists():
            os.symlink(t / sub, v / sub)
    root = A / "roots/sumo_levelnet"
    levels = [s for s in LEVELS if (root / "ladder_B0_sumo" / s).exists()]
    trips = {s: trips_of_static(t / "static" / f"{s}.csv.gz") for s in levels}
    jobs = [(root, v, c, s, seed, "sumo", trips[s]) for c in SUMO_CONFIGS for s in levels if (root / c / s).exists() for seed in SEEDS]
    jobs.sort(key=lambda j: -len(j[6]))
    vrows = []
    with Pool(workers) as p:
        for summ, notes in p.imap_unordered(extract.extract_run, jobs):
            summ["run_status"] = summ["status"]
            vrows.append(summ)
            checks.extend(notes)
    for r in rows:
        if r["config"] in MATSIM_CONFIGS and r["scenario"] in levels:
            link = v / "runs" / f"{r['config']}__{r['scenario']}__s{r['seed']}.csv.gz"
            if r["status"] == "success" and not link.is_symlink():
                os.symlink(t / "runs" / link.name, link)
            vrows.append(dict(r))
    note(f"levelnet: SUMO C3a seed 42 stands for seeds 43-46 at {len(stand_in(vrows, v / 'runs'))} levels")
    write_summary(v / "summary.csv", vrows)
    note(f"levelnet: {len(levels)} levels, {len(vrows)} summary rows; by status {dict(sorted(collections.Counter(r['status'] for r in vrows).items()))}")
    (A / "extract_checks.txt").write_text("\n".join(checks) + "\n")


if __name__ == "__main__":
    main()
