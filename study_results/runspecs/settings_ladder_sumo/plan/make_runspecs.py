"""Write the E1 rerun runspecs (T-ITS revision, protocol of 2026-09-28).

One runspec per (engine, configuration), each covering the scenarios that
configuration runs on, seeds 42-46. Output goes to runspecs/ next to this
file. Re-run after editing CONFIGS; the files are fully regenerated.

Rev3 (2026-11-04): SUMO only. SUMO's compiled network now carries every route
move (commit cbf1744), so every SUMO configuration of the rev2 plan runs again;
the rev2 MATSim runs stay valid because MATSim does not use that network. The
SUMO runspecs are identical to rev2's; only the code changed.
"""
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "runspecs"

END = 108000  # 30:00:00, decision D1
SCENARIOS = ["chicago_1k_car", "nyc_10k_car", "la_50k_car", "chicago_200k_car", "nyc_500k_car"]
SENS_SCENARIOS = ["nyc_10k_car", "nyc_500k_car"]  # light + heavily congested, same city
MATSIM_HEAP = {"chicago_200k_car": 32, "nyc_500k_car": 64}  # as published; others default 4
TIMEOUT = {"chicago_1k_car": 3600, "nyc_10k_car": 3600, "la_50k_car": 7200,
           "chicago_200k_car": 14400, "nyc_500k_car": 14400}

SPEED_OFF = ["--default.speeddev", "0"]
SAME_CAP_SUMO = ["--meso-tauff", "1.73", "--meso-taufj", "1.73"]  # taujf is already 1.73
TELEPORT_OFF = ["--time-to-teleport", "-1"]
CAP_TAU = 1.73
STUCK_OFF = {"stuckTime": "108000"}  # never within a 30:00 run
STUCK_300 = {"stuckTime": "300"}

# (name, engine, extra engine_options, scenarios, what it is)
CONFIGS = [
    # Baseline: engine defaults + Group A fixes (same end time; MATSim ends on the shared route,
    # which is now the code default; travel-time definition and MATSim rounding are handled after
    # the run).
    ("ladder_B0_sumo", "sumo", {}, SCENARIOS, "baseline"),
    ("ladder_B0_matsim", "matsim", {}, SCENARIOS, "baseline"),
    # Cumulative ladder. C1 changes SUMO only (MATSim C1 = B0); C3b's SUMO side is C2, because
    # 300 s is already SUMO's default.
    ("ladder_C1_sumo", "sumo", {"sumo_args": SPEED_OFF}, SCENARIOS, "speed variation off"),
    ("ladder_C2_sumo", "sumo", {"sumo_args": SPEED_OFF + SAME_CAP_SUMO}, SCENARIOS, "+ same capacity"),
    ("ladder_C2_matsim", "matsim", {"link_capacity_tau_s": CAP_TAU}, SCENARIOS, "+ same capacity"),
    ("ladder_C3a_sumo", "sumo", {"sumo_args": SPEED_OFF + SAME_CAP_SUMO + TELEPORT_OFF}, SCENARIOS, "+ stuck rule off in both"),
    ("ladder_C3a_matsim", "matsim", {"link_capacity_tau_s": CAP_TAU, "qsim_params": STUCK_OFF}, SCENARIOS, "+ stuck rule off in both"),
    ("ladder_C3b_matsim", "matsim", {"link_capacity_tau_s": CAP_TAU, "qsim_params": STUCK_300}, SCENARIOS, "+ stuck rule 300 s in both"),
    # Each step alone from the baseline. A1 = C1; MATSim A2 = C2; SUMO A3b = B0.
    ("ladder_A2_sumo", "sumo", {"sumo_args": SAME_CAP_SUMO}, SCENARIOS, "same capacity alone"),
    ("ladder_A3a_sumo", "sumo", {"sumo_args": TELEPORT_OFF}, SCENARIOS, "stuck rule off alone"),
    ("ladder_A3a_matsim", "matsim", {"qsim_params": STUCK_OFF}, SCENARIOS, "stuck rule off alone"),
    ("ladder_A3b_matsim", "matsim", {"qsim_params": STUCK_300}, SCENARIOS, "stuck rule 300 s alone"),
    # Group C sensitivity for R2.2(b), one setting at a time from the baseline.
    ("sens_junction_sumo", "sumo", {"sumo_args": ["--meso-junction-control"]}, SENS_SCENARIOS, "SUMO meso junction control on"),
    ("sens_tele60_sumo", "sumo", {"sumo_args": ["--time-to-teleport", "60"]}, SENS_SCENARIOS, "SUMO teleport after 60 s"),
    ("sens_tele900_sumo", "sumo", {"sumo_args": ["--time-to-teleport", "900"]}, SENS_SCENARIOS, "SUMO teleport after 900 s"),
    ("sens_eager_sumo", "sumo", {"sumo_args": ["--eager-insert"]}, SENS_SCENARIOS, "SUMO eager insertion"),
    ("sens_stuck60_matsim", "matsim", {"qsim_params": {"stuckTime": "60"}}, SENS_SCENARIOS, "MATSim stuck time 60 s"),
    ("sens_stuck900_matsim", "matsim", {"qsim_params": {"stuckTime": "900"}}, SENS_SCENARIOS, "MATSim stuck time 900 s"),
    ("sens_insertorder_matsim", "matsim", {"qsim_params": {"insertingWaitingVehiclesBeforeDrivingVehicles": "false"}}, SENS_SCENARIOS, "MATSim waiting vehicles no longer go first"),
]


def yaml_value(v):
    if isinstance(v, list):
        return "[" + ", ".join(f'"{x}"' for x in v) + "]"
    if isinstance(v, dict):
        return "{" + ", ".join(f'{k}: "{x}"' for k, x in v.items()) + "}"
    return str(v)


def main():
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.yaml"):
        old.unlink()
    for name, engine, extra, scenarios, what in CONFIGS:
        if engine != "sumo":
            continue
        lines = [
            f"name: {name}",
            f"description: T-ITS revision E1 rerun, {engine}, {what}; end 30:00; seeds 42-46.",
            f"output_dir: runs/{name}",
            "runs:",
        ]
        for s in scenarios:
            opts = {"end_time_s": END}
            if engine == "matsim" and s in MATSIM_HEAP:
                opts["heap_gb"] = MATSIM_HEAP[s]
            opts.update(extra)
            opt_text = ", ".join(f"{k}: {yaml_value(v)}" for k, v in opts.items())
            lines.append(
                f"  - {{scenario_id: {s}, scenario_path: scenarios/{s},\n"
                f"     engine: {engine}, mode: mesoscopic, repeats: 5, seed: 42, seed_increment: true, "
                f"timeout_s: {TIMEOUT[s]},\n"
                f"     engine_options: {{{opt_text}}}}}"
            )
        (OUT / f"{name}.yaml").write_text("\n".join(lines) + "\n")
    print(f"wrote {len(list(OUT.glob('*.yaml')))} runspecs to {OUT}")


if __name__ == "__main__":
    main()
