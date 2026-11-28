"""E6 and E7 (T-ITS revision): characteristics of the trips both engines complete, and run time per engine.

E6: for each tier at B0, by 30:00 (and by 10:00 at nyc_500k), the trips SUMO and MATSim both complete, per seed, against
all trips: share, mean exact free-flow time of the shared route, mean route length, mean scheduled departure, share of trips in
school chains and share with gravity destinations. Means over seeds 42-46. Inputs: E1's per-trip tables (e1_step4/runs, static)
and the bundles' demand.csv.

E7: per tier and engine, engine-only time (mean and range over seeds), the input preparation of the first seed of the cell
(cell time minus engine time, cold cache), the shared routing pass for SUMO and MATSim (one prewarm job, 23 workers, Cardinal job
15731746), end-to-end time (routing + preparation + engine for SUMO and MATSim; DTALite computes its own paths inside its engine
time), threads used (SUMO 1, MATSim 4, DTALite 4), completed trips per second of engine time, and the same per thread.
Standard library only. Usage: python3 e6_e7.py <out file>
"""
import csv, gzip, json, sys
from pathlib import Path

H = Path.home()
E1 = H / "simforge_rev3_runs/e1_step4"
BUNDLES = H / "SimForge_rev3/scenarios"
SUMO = H / "simforge_rev3_runs/runs/ladder_B0_sumo"
MATSIM = H / "simforge_rev2_runs/runs/ladder_B0_matsim"
DTALITE = H / "simforge_dtalite_runs/runs"
TIERS = ["chicago_1k_car", "nyc_10k_car", "la_50k_car", "chicago_200k_car", "nyc_500k_car"]
SEEDS = [42, 43, 44, 45, 46]
ROUTING_S = {"chicago_1k_car": 0.9, "nyc_10k_car": 3.9, "la_50k_car": 214.5, "chicago_200k_car": 1286.5, "nyc_500k_car": 5774.0}
THREADS = {"sumo": 1, "matsim": 4, "dtalite": 4}
out = open(sys.argv[1], "w")


def say(text=""):
    print(text, flush=True)
    out.write(text + "\n")


def table(cfg, scen, seed):
    with gzip.open(E1 / "runs" / f"{cfg}__{scen}__s{seed}.csv.gz", "rt", newline="") as f:
        return {r["trip"]: r for r in csv.DictReader(f)}


def completed(rows, static, end):
    return {t for t, r in rows.items() if r["status"] == "1" and r["tt"] not in ("", "nan")
            and static[t][0] + float(r["tt"]) <= end}


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else float("nan")


say("== E6: trips both SUMO and MATSim complete at B0, against all trips; means over seeds 42-46")
say("tier, window: share both | free-flow s both/all | route km both/all | departure h both/all | school chains % both/all | gravity % both/all")
for scen in TIERS:
    static = {}
    with gzip.open(E1 / "static" / f"{scen}.csv.gz", "rt", newline="") as f:
        for r in csv.DictReader(f):
            static[r["trip"]] = (float(r["sched_dep"]), float(r["ff_exact"]), float(r["route_len"]))
    demand = {}
    with open(BUNDLES / scen / "demand.csv", newline="") as f:
        for r in csv.DictReader(f):
            demand[r["trip_id"]] = ("School" in r["purpose"] or "chained" in r["purpose"], r["dest_source"] == "gravity")
    allt = list(static)
    windows = [("30:00", 108000)] + ([("10:00", 36000)] if scen == "nyc_500k_car" else [])
    for label, end in windows:
        acc = []
        for seed in SEEDS:
            s = completed(table("ladder_B0_sumo", scen, seed), static, end)
            m = completed(table("ladder_B0_matsim", scen, seed), static, end)
            both = s & m
            acc.append((len(both) / len(allt), mean(static[t][1] for t in both), mean(static[t][2] / 1000 for t in both),
                        mean(static[t][0] / 3600 for t in both), 100 * mean(demand[t][0] for t in both),
                        100 * mean(demand[t][1] for t in both)))
        a = [mean(x[i] for x in acc) for i in range(6)]
        say(f"{scen}, {label}: {100 * a[0]:.1f}% | {a[1]:.0f}/{mean(static[t][1] for t in allt):.0f} | "
            f"{a[2]:.2f}/{mean(static[t][2] / 1000 for t in allt):.2f} | {a[3]:.2f}/{mean(static[t][0] / 3600 for t in allt):.2f} | "
            f"{a[4]:.1f}/{100 * mean(demand[t][0] for t in allt):.1f} | {a[5]:.1f}/{100 * mean(demand[t][1] for t in allt):.1f}")

say()
say("== E7: run time per tier and engine on Cardinal (Xeon CPU Max 9470)")
say("tier, engine: threads | engine s mean (range) | preparation s (seed 42) | shared routing s | end-to-end s | completed trips | trips/s | trips/s per thread")


def results(path):
    d = json.load(open(path))
    return {r["seed"]: r for r in d["results"] if r["status"] == "success"}


for scen in TIERS:
    tier = scen[:-4]
    static = {}
    with gzip.open(E1 / "static" / f"{scen}.csv.gz", "rt", newline="") as f:
        for r in csv.DictReader(f):
            static[r["trip"]] = (float(r["sched_dep"]),)
    dspec = "dtalite_fix_nyc_10k" if tier == "nyc_10k" else f"dtalite_{tier}"
    for engine, path in (("sumo", SUMO / scen / "benchmark_results_ladder_B0_sumo.json"),
                         ("matsim", MATSIM / scen / "benchmark_results_ladder_B0_matsim.json"),
                         ("dtalite", DTALITE / dspec / scen / f"benchmark_results_{dspec}.json")):
        res = results(path)
        eng = [res[s]["engine_wall_s"] for s in sorted(res)]
        first = res[min(res)]
        prep = first["cell_wall_s"] - first["engine_wall_s"]
        if engine == "dtalite":
            done = len(static)  # DTALite assigns every trip
            routing = 0.0
        else:
            cfg = "ladder_B0_sumo" if engine == "sumo" else "ladder_B0_matsim"
            done = mean(len(completed(table(cfg, scen, s), {t: (v[0], 0, 0) for t, v in static.items()}, 108000)) for s in SEEDS)
            routing = ROUTING_S[scen]
        e = mean(eng)
        say(f"{scen}, {engine}: {THREADS[engine]} | {e:.1f} ({min(eng):.1f}-{max(eng):.1f}), seeds {sorted(res)} | {prep:.1f} | "
            f"{routing:.1f} | {routing + prep + e:.1f} | {done:.0f} | {done / e:.0f} | {done / e / THREADS[engine]:.0f}")
out.close()
