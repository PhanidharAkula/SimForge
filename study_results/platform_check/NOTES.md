# Platform check

Behind Section V-B's cross-platform statements other than the two CPU generations (those are in `../demand_draws/xplat_compare_2026-11-28.txt`). Both checks use the code of commit `aaeaa13` and compare a rerun's per-trip output with the published run's, with `compare.py`.

**Operating systems** (`host_run.sbatch`, `host_output_2026-11-29.txt`, Cardinal job 17345701). `la_50k` at the baseline, seed 42, all three engines, run directly on Cardinal's Red Hat Enterprise Linux 9.6 host (the project's virtual environment: eclipse-sumo 1.26.0 and path4gmns 0.10.0; the MATSim 15.0 jar with the image's md5; OpenJDK 17.0.8 from the cluster's module) against the published runs made in the Debian 12 container (OpenJDK 17.0.19). SUMO's tripinfo, MATSim's output_trips and DTALite's agent.csv are byte-identical: 50,000, 50,000 and 51,841 records, none different.

**Architectures** (`mac_run.sh`, `mac_output_2026-11-29.txt`). `chicago_1k` at the baseline, seed 42, MATSim and DTALite, run on macOS 27.2.1 on Apple Silicon (arm64; Homebrew's OpenJDK 23.0.2, the same MATSim jar, path4gmns 0.10.0) against the published runs made on Cardinal (x86_64) in the container. MATSim's output_trips and DTALite's agent.csv are byte-identical: 1,000 and 905 records, none different. SUMO is not compared: its network compiler does not build `chicago_1k` on Apple Silicon.

The runspecs `pc_*.yaml` repeat the published runspecs' engine options, with one seed.
