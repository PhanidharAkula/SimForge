"""Write the runspecs of the MATSim replanning runs (T-ITS revision, E3).

One runspec per (row, seed), each covering nyc_10k and la_50k, so every run is its own job and the eight run in parallel. Rows are
E1's MATSim B0 and C2 options plus replanning: 100 iterations, ChangeExpBeta 0.9 and ReRoute 0.1, plan memory 5, innovation off
after 80% of iterations, events and plans written every 100 iterations (so at 0 and 100). Design:
../analysis/matsim_replanning_design_2026-11-28.md. Output goes to runspecs/ next to this file; re-run after editing.
"""
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "runspecs"
END = 108000
REPLAN = {"iterations": 100, "strategies": [["ChangeExpBeta", 0.9], ["ReRoute", 0.1]], "max_plan_memory": 5,
          "innovation_off_fraction": 0.8, "write_interval": 100}
ROWS = {"B0": {}, "C2": {"link_capacity_tau_s": 1.73}}
TIERS = ["nyc_10k_car", "la_50k_car"]


def value(v):
    if isinstance(v, list):
        return "[" + ", ".join(value(x) for x in v) + "]"
    if isinstance(v, str):
        return f'"{v}"'
    return str(v)


def main():
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.yaml"):
        old.unlink()
    for row, extra in ROWS.items():
        for seed in (42, 43):
            name = f"e3_{row}_matsim_s{seed}"
            opts = {"end_time_s": END, "heap_gb": 8, **extra, **REPLAN}
            text = ", ".join(f"{k}: {value(v)}" for k, v in opts.items())
            lines = [f"name: {name}",
                     f"description: T-ITS revision E3, MATSim {row} with replanning (route choice), 100 iterations, seed {seed}.",
                     f"output_dir: runs/{name}", "runs:"]
            for scen in TIERS:
                lines.append(f"  - {{scenario_id: {scen}, scenario_path: scenarios/{scen},\n"
                             f"     engine: matsim, mode: mesoscopic, repeats: 1, seed: {seed}, seed_increment: true, timeout_s: 21600,\n"
                             f"     engine_options: {{{text}}}}}")
            (OUT / f"{name}.yaml").write_text("\n".join(lines) + "\n")
    print(f"wrote {len(list(OUT.glob('*.yaml')))} runspecs to {OUT}")


if __name__ == "__main__":
    main()
