"""Write the runspecs of the fixed-network demand sweep (T-ITS revision, E2).

One runspec per (engine, configuration), each covering the 22 sweep bundles, seeds 42-46, plus two anchor runspecs (la_50k B0,
seed 42). The options are the E1 ladder's (../rerun_plan_rev3/make_runspecs.py), and the config names are the same so the E1
analysis scripts read the results unchanged. Differences from E1: SUMO also writes summary.xml every 5 minutes, SUMO C3a runs one
seed with a 12-hour limit, and MATSim's heap follows the trip count. Output goes to runspecs/ next to this file; re-run after
editing, the files are fully regenerated.
"""
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "runspecs"

END = 108000  # 30:00:00, decision D1
LEVELS = {"la": (10, [5, 10, 25, 75, 100]),  # la_50k_car is LA at 50,000 trips
          "chicago": (15, [5, 10, 25, 50, 75, 100, 200, 300]),
          "nyc": (20, [5, 10, 25, 50, 75, 100, 200, 300, 400])}  # nyc_500k_car is NYC at 500,000 trips
BUNDLES = [(f"sweep_{city}_r{radius}_{k:03d}k_car", k) for city, (radius, levels) in LEVELS.items() for k in levels]

SUMMARY = ["--summary-output", "summary.xml", "--summary-output.period", "300"]
SPEED_OFF = ["--default.speeddev", "0"]
SAME_CAP_SUMO = ["--meso-tauff", "1.73", "--meso-taufj", "1.73"]  # taujf is already 1.73
TELEPORT_OFF = ["--time-to-teleport", "-1"]
CAP_TAU = 1.73
STUCK_OFF = {"stuckTime": "108000"}  # never within a 30:00 run
STUCK_300 = {"stuckTime": "300"}

# (name, engine, extra engine_options, what it is). C1 changes SUMO only (MATSim C1 = B0); C3b's SUMO side is C2.
CONFIGS = [
    ("ladder_B0_sumo", "sumo", {"sumo_args": SUMMARY}, "baseline"),
    ("ladder_B0_matsim", "matsim", {}, "baseline"),
    ("ladder_C1_sumo", "sumo", {"sumo_args": SPEED_OFF + SUMMARY}, "speed variation off"),
    ("ladder_C2_sumo", "sumo", {"sumo_args": SPEED_OFF + SAME_CAP_SUMO + SUMMARY}, "+ same capacity"),
    ("ladder_C2_matsim", "matsim", {"link_capacity_tau_s": CAP_TAU}, "+ same capacity"),
    ("ladder_C3a_sumo", "sumo", {"sumo_args": SPEED_OFF + SAME_CAP_SUMO + TELEPORT_OFF + SUMMARY}, "+ stuck rule off in both"),
    ("ladder_C3a_matsim", "matsim", {"link_capacity_tau_s": CAP_TAU, "qsim_params": STUCK_OFF}, "+ stuck rule off in both"),
    ("ladder_C3b_matsim", "matsim", {"link_capacity_tau_s": CAP_TAU, "qsim_params": STUCK_300}, "+ stuck rule 300 s in both"),
]


def yaml_value(v):
    if isinstance(v, list):
        return "[" + ", ".join(f'"{x}"' for x in v) + "]"
    if isinstance(v, dict):
        return "{" + ", ".join(f'{k}: "{x}"' for k, x in v.items()) + "}"
    return str(v)


def heap_gb(k):
    return None if k <= 50 else 8 if k <= 100 else 32 if k <= 300 else 64


def run_entry(scenario, engine, opts, repeats, timeout):
    opt_text = ", ".join(f"{a}: {yaml_value(b)}" for a, b in opts.items())
    return (f"  - {{scenario_id: {scenario}, scenario_path: scenarios/{scenario},\n"
            f"     engine: {engine}, mode: mesoscopic, repeats: {repeats}, seed: 42, seed_increment: true, timeout_s: {timeout},\n"
            f"     engine_options: {{{opt_text}}}}}")


def write(name, description, entries):
    lines = [f"name: {name}", f"description: {description}", f"output_dir: runs/{name}", "runs:"] + entries
    (OUT / f"{name}.yaml").write_text("\n".join(lines) + "\n")


def main():
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.yaml"):
        old.unlink()
    for name, engine, extra, what in CONFIGS:
        entries = []
        for scenario, k in BUNDLES:
            opts = {"end_time_s": END}
            if engine == "matsim" and heap_gb(k):
                opts["heap_gb"] = heap_gb(k)
            opts.update(extra)
            one_seed = name == "ladder_C3a_sumo"
            timeout = 43200 if one_seed else 7200 if k <= 100 else 14400
            entries.append(run_entry(scenario, engine, opts, 1 if one_seed else 5, timeout))
        seeds = "seed 42" if name == "ladder_C3a_sumo" else "seeds 42-46"
        write(name, f"T-ITS revision fixed-network sweep, {engine}, {what}; end 30:00; {seeds}.", entries)
    write("anchor_B0_sumo", "T-ITS revision fixed-network sweep, check run, la_50k SUMO B0 seed 42 must match the rev3 run.",
          [run_entry("la_50k_car", "sumo", {"end_time_s": END, "sumo_args": SUMMARY}, 1, 7200)])
    write("anchor_B0_matsim", "T-ITS revision fixed-network sweep, check run, la_50k MATSim B0 seed 42 must match the rev2 run.",
          [run_entry("la_50k_car", "matsim", {"end_time_s": END}, 1, 7200)])
    print(f"wrote {len(list(OUT.glob('*.yaml')))} runspecs to {OUT}")


if __name__ == "__main__":
    main()
