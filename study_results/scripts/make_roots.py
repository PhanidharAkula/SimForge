"""Fixed-network sweep (T-ITS revision, E2), analysis step 1: link the runs into the folders the extraction reads, without copying.

Writes symlinks <config>/<scenario> -> run folder under analysis/roots/sumo (one net per network), roots/matsim and roots/sumo_levelnet (each level's own net). nyc_500k is left out: its tables come from E1's extraction of the same runs. LA 100k, Chicago 300k and NYC 10 km's 50k are left out of sumo_levelnet, because their own net is their network's net, so both folders would hold the same runs; NYC 10 km's lighter levels ran on one network only. A link is made only to a folder with a results file; a missing one is listed. Re-running replaces the links with the same targets. Plain Python on the host.
Usage: python3 make_roots.py
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sweep_common import A, FROM_E1, LEVELS, MATSIM_CONFIGS, NO_LEVELNET, STAND_FROM_MAIN, SUMO_CONFIGS, matsim_run, sumo_levelnet_run, sumo_run  # noqa: E402

KINDS = [("sumo", SUMO_CONFIGS, sumo_run, [s for s in LEVELS if s != FROM_E1]),
         ("matsim", MATSIM_CONFIGS, matsim_run, [s for s in LEVELS if s != FROM_E1]),
         ("sumo_levelnet", SUMO_CONFIGS, sumo_levelnet_run, [s for s in LEVELS if s != FROM_E1 and s not in STAND_FROM_MAIN and s not in NO_LEVELNET])]

for kind, configs, source, levels in KINDS:
    made, missing = 0, []
    for cfg in configs:
        (A / "roots" / kind / cfg).mkdir(parents=True, exist_ok=True)
        for scen in levels:
            target, link = source(cfg, scen), A / "roots" / kind / cfg / scen
            if not (target / f"benchmark_results_{cfg}.json").exists():
                missing.append(f"{cfg}/{scen}")
                continue
            if link.is_symlink():
                link.unlink()
            os.symlink(target, link)
            made += 1
    print(f"{kind}: {made} links; no results file, not linked: {missing}")
