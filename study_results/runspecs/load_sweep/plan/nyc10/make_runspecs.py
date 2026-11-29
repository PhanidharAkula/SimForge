"""Write the runspecs for NYC at 10 km (T-ITS revision, E2), with the sweep's options, limits, seeds and config names.

runspecs_main/: MATSim at all four levels, and SUMO at 50k on its own compiled network, which becomes NYC 10 km's network (as LA 100k and Chicago 300k did). runspecs_onenet/: SUMO at 5k-25k with --net-file on that network (as ../one_net/make_runspecs.py). Re-run after editing; the files are fully regenerated.
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
import make_runspecs as main_specs  # noqa: E402  (the sweep's, for its options and helpers)

LEVELS = [5, 10, 25, 50]  # 75k and 100k need gravity trips on this network, so they are dropped
REF = 50
NET = ["--net-file", "/workspace/nets/nyc10.net.xml"]


def scenario(k):
    return f"sweep_nyc_r10_{k:03d}k_car"


def write(out, name, description, entries):
    out.mkdir(exist_ok=True)
    lines = [f"name: {name}", f"description: {description}", f"output_dir: runs/{name}", "runs:"] + entries
    (out / f"{name}.yaml").write_text("\n".join(lines) + "\n")


def main():
    for d in ("runspecs_main", "runspecs_onenet"):
        for old in (HERE / d).glob("*.yaml"):
            old.unlink()
    for name, engine, extra, what in main_specs.CONFIGS:
        one_seed = name == "ladder_C3a_sumo"
        main_entries, onenet_entries = [], []
        for k in LEVELS:
            opts = {"end_time_s": main_specs.END}
            if engine == "matsim" and main_specs.heap_gb(k):
                opts["heap_gb"] = main_specs.heap_gb(k)
            opts.update(extra)
            timeout = 43200 if one_seed else 7200 if k <= 100 else 14400
            repeats = 1 if one_seed else 5
            if engine == "matsim" or k == REF:
                main_entries.append(main_specs.run_entry(scenario(k), engine, opts, repeats, timeout))
            else:
                onenet_entries.append(main_specs.run_entry(scenario(k), engine, {**opts, "sumo_args": opts["sumo_args"] + NET}, repeats, timeout))
        seeds = "seed 42" if one_seed else "seeds 42-46"
        write(HERE / "runspecs_main", name, f"T-ITS revision fixed-network sweep, NYC at 10 km, {engine}, {what}; end 30:00; {seeds}.", main_entries)
        if onenet_entries:
            write(HERE / "runspecs_onenet", name, f"T-ITS revision fixed-network sweep, NYC at 10 km, sumo on the 50k level's compiled network, {what}; end 30:00; {seeds}.", onenet_entries)
    print(f"wrote {len(list((HERE / 'runspecs_main').glob('*.yaml')))} main and {len(list((HERE / 'runspecs_onenet').glob('*.yaml')))} one-network runspecs")


if __name__ == "__main__":
    main()
