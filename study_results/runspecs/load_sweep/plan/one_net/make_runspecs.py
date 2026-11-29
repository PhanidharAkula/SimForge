"""Write the runspecs for SUMO's sweep runs on one compiled net per network (T-ITS revision, E2).

The options, limits, seeds and config names are the main stage's (../make_runspecs.py), so the E1 analysis scripts read the results unchanged, plus --net-file: each level runs on the net of its network's largest level. LA 100k and Chicago 300k are left out because they already ran on these nets, and la_50k_car is added as LA's 50,000-trip level. Two anchor runspecs repeat runs of the compiled-network test. Output goes to runspecs/ next to this file; re-run after editing, the files are fully regenerated.
"""
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "runspecs"

END = 108000  # 30:00:00, decision D1
LEVELS = {"la": (10, [5, 10, 25, 75]),
          "chicago": (15, [5, 10, 25, 50, 75, 100, 200]),
          "nyc": (20, [5, 10, 25, 50, 75, 100, 200, 300, 400])}
BUNDLES = [(f"sweep_{city}_r{radius}_{k:03d}k_car", city, k) for city, (radius, levels) in LEVELS.items() for k in levels] + [("la_50k_car", "la", 50)]

SUMMARY = ["--summary-output", "summary.xml", "--summary-output.period", "300"]
SPEED_OFF = ["--default.speeddev", "0"]
SAME_CAP_SUMO = ["--meso-tauff", "1.73", "--meso-taufj", "1.73"]  # taujf is already 1.73
TELEPORT_OFF = ["--time-to-teleport", "-1"]

# (name, row options, what it is). C3b's SUMO side is C2.
CONFIGS = [
    ("ladder_B0_sumo", [], "baseline"),
    ("ladder_C1_sumo", SPEED_OFF, "speed variation off"),
    ("ladder_C2_sumo", SPEED_OFF + SAME_CAP_SUMO, "+ same capacity"),
    ("ladder_C3a_sumo", SPEED_OFF + SAME_CAP_SUMO + TELEPORT_OFF, "+ stuck rule off in both"),
]


def net_args(city):
    return ["--net-file", f"/workspace/nets/{city}.net.xml"]


def yaml_list(items):
    return "[" + ", ".join(f'"{x}"' for x in items) + "]"


def run_entry(scenario, args, repeats, timeout):
    return (f"  - {{scenario_id: {scenario}, scenario_path: scenarios/{scenario},\n"
            f"     engine: sumo, mode: mesoscopic, repeats: {repeats}, seed: 42, seed_increment: true, timeout_s: {timeout},\n"
            f"     engine_options: {{end_time_s: {END}, sumo_args: {yaml_list(args)}}}}}")


def write(name, description, entries):
    lines = [f"name: {name}", f"description: {description}", f"output_dir: runs/{name}", "runs:"] + entries
    (OUT / f"{name}.yaml").write_text("\n".join(lines) + "\n")


def main():
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.yaml"):
        old.unlink()
    for name, row, what in CONFIGS:
        one_seed = name == "ladder_C3a_sumo"
        entries = []
        for scenario, city, k in BUNDLES:
            timeout = 43200 if one_seed else 7200 if k <= 100 else 14400
            entries.append(run_entry(scenario, row + SUMMARY + net_args(city), 1 if one_seed else 5, timeout))
        seeds = "seed 42" if one_seed else "seeds 42-46"
        write(name, f"T-ITS revision fixed-network sweep, sumo on one compiled net per network, {what}; end 30:00; {seeds}.", entries)
    write("anchor_B0_sumo", "T-ITS revision fixed-network sweep, check run, NYC 5k SUMO B0 seed 42 on NYC's net must match the compiled-network test.",
          [run_entry("sweep_nyc_r20_005k_car", SUMMARY + net_args("nyc"), 1, 7200)])
    write("anchor_C3a_sumo", "T-ITS revision fixed-network sweep, check run, la_50k SUMO C3a seed 42 on LA's net must match the compiled-network test.",
          [run_entry("la_50k_car", SPEED_OFF + SAME_CAP_SUMO + TELEPORT_OFF + SUMMARY + net_args("la"), 1, 7200)])
    print(f"wrote {len(list(OUT.glob('*.yaml')))} runspecs to {OUT}")


if __name__ == "__main__":
    main()
