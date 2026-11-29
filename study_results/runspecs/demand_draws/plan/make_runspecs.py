"""Write the runspecs of the demand-robustness runs (T-ITS revision, E8).

One runspec per configuration, covering the 44 new bundles (generator seeds 43-46 at the E8 levels), engine seed 42 only. Options,
limits and config names are the sweep's (../rerun_plan_sweep/make_runspecs.py), so the sweep's analysis scripts read the results
unchanged. SUMO runs on one compiled net per city: since the route checks of 2026-11-28 found moves of every new bundle missing from
the sweep's nets, these are the design's fallback nets (build_nets.py, in /workspace/nets_e8), and SUMO also reruns draw 42's 11
levels on them (B0, C1 and C2, seed 42), so that all five draws share one net. MATSim's draw-42 runs are the sweep's. Two anchor
runspecs rerun draw 42 at LA 10k, B0 seed 42, one per engine, on the sweep's own nets: their outputs must equal the sweep's byte for
byte. Output goes to runspecs/ next to this file; re-run after editing, the files are fully regenerated.
"""
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "runspecs"

END = 108000  # 30:00:00
NETWORKS = {"la": (10, [10, 50, 100]), "chicago": (15, [10, 50, 100, 300]), "nyc": (20, [10, 50, 100, 300])}
SEEDS = [43, 44, 45, 46]
BUNDLES = [(f"sweep_{city}_r{radius}_{k:03d}k_g{seed}_car", city, k)
           for seed in SEEDS for city, (radius, levels) in NETWORKS.items() for k in levels]
DRAW42 = [("la_50k_car" if (city, k) == ("la", 50) else f"sweep_{city}_r{radius}_{k:03d}k_car", city, k)
          for city, (radius, levels) in NETWORKS.items() for k in levels]

SUMMARY = ["--summary-output", "summary.xml", "--summary-output.period", "300"]
SPEED_OFF = ["--default.speeddev", "0"]
SAME_CAP_SUMO = ["--meso-tauff", "1.73", "--meso-taufj", "1.73"]  # taujf is already 1.73
CAP_TAU = 1.73

# (name, engine, row options, what it is). C1 changes SUMO only (MATSim C1 = B0).
CONFIGS = [
    ("ladder_B0_sumo", "sumo", [], "baseline"),
    ("ladder_C1_sumo", "sumo", SPEED_OFF, "speed variation off"),
    ("ladder_C2_sumo", "sumo", SPEED_OFF + SAME_CAP_SUMO, "+ same capacity"),
    ("ladder_B0_matsim", "matsim", {}, "baseline"),
    ("ladder_C2_matsim", "matsim", {"link_capacity_tau_s": CAP_TAU}, "+ same capacity"),
]


def yaml_value(v):
    if isinstance(v, list):
        return "[" + ", ".join(f'"{x}"' for x in v) + "]"
    if isinstance(v, dict):
        return "{" + ", ".join(f'{k}: "{x}"' for k, x in v.items()) + "}"
    return str(v)


def heap_gb(k):
    return None if k <= 50 else 8 if k <= 100 else 32 if k <= 300 else 64


def options(engine, row, city, k, nets="nets_e8"):
    if engine == "sumo":
        return {"end_time_s": END, "sumo_args": row + SUMMARY + ["--net-file", f"/workspace/{nets}/{city}.net.xml"]}
    opts = {"end_time_s": END}
    if heap_gb(k):
        opts["heap_gb"] = heap_gb(k)
    opts.update(row)
    return opts


def run_entry(scenario, engine, opts, timeout):
    opt_text = ", ".join(f"{a}: {yaml_value(b)}" for a, b in opts.items())
    return (f"  - {{scenario_id: {scenario}, scenario_path: scenarios/{scenario},\n"
            f"     engine: {engine}, mode: mesoscopic, repeats: 1, seed: 42, seed_increment: true, timeout_s: {timeout},\n"
            f"     engine_options: {{{opt_text}}}}}")


def write(name, description, entries):
    lines = [f"name: {name}", f"description: {description}", f"output_dir: runs/{name}", "runs:"] + entries
    (OUT / f"{name}.yaml").write_text("\n".join(lines) + "\n")


def main():
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.yaml"):
        old.unlink()
    for name, engine, row, what in CONFIGS:
        bundles = BUNDLES + (DRAW42 if engine == "sumo" else [])
        entries = [run_entry(s, engine, options(engine, row, city, k), 7200 if k <= 100 else 14400) for s, city, k in bundles]
        if engine == "sumo":
            text = f"sumo on one compiled net per city from all five draws, {what}; end 30:00; generator seeds 42-46, engine seed 42."
        else:
            text = f"matsim, {what}; end 30:00; generator seeds 43-46 (draw 42 is the sweep's), engine seed 42."
        write(name, "T-ITS revision demand robustness (E8), " + text, entries)
    write("anchor_B0_sumo", "T-ITS revision E8, check run, LA 10k draw 42 SUMO B0 seed 42 on the sweep's LA net must match the sweep's one-network run.",
          [run_entry("sweep_la_r10_010k_car", "sumo", options("sumo", [], "la", 10, nets="nets"), 7200)])
    write("anchor_B0_matsim", "T-ITS revision E8, check run, LA 10k draw 42 MATSim B0 seed 42 must match the sweep's main run.",
          [run_entry("sweep_la_r10_010k_car", "matsim", options("matsim", {}, "la", 10), 7200)])
    print(f"wrote {len(list(OUT.glob('*.yaml')))} runspecs to {OUT}")


if __name__ == "__main__":
    main()
