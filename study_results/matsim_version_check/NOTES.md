# MATSim 2026.0 against MATSim 15.0

The paper's MATSim runs use MATSim 15.0 in the pinned container. To check whether the current release changes the results, the seed-42 MATSim runs of `chicago_1k` and `la_50k`, at the baseline (B0) and with capacity matched (C2), were rerun with MATSim 2026.0 on the same input files (`runs_and_inputs_2026-11-29.txt` lists their md5, identical to the MATSim 15.0 runs').

- MATSim 2026.0: the official release zip (`matsim-2026.0-release.zip`, sha256 `210ce7d7f39751053229f65299d2288ac137ae7abf6f4e5dd4548ef4888063c6`; run logs report MATSim-Build `c7a75eb`, 2026-04-10). It needs Java 25: Eclipse Temurin 25.0.5.1 (`OpenJDK25U-jdk_x64_linux_hotspot_25.0.5.1_2.tar.gz`, sha256 `760f91b22c3efc9bd1b64ff950598231be82928cc807e30691a0e7a2995a62c0`).
- Command: `java -cp "matsim-2026.0.jar:libs/*" org.matsim.run.RunMatsim config.xml` on OSC Cardinal (`run_one.sbatch`). MATSim 2026.0 accepts the 15.0 config, with deprecation warnings for the old group names.
- Result (`m2026_compare_2026-11-29.txt`, from `m2026_compare.py`): every one of the 102,000 trips has the same travel time in both versions, so the corrected SUMO/MATSim ratios are unchanged (chicago_1k 1.0455 and 1.0106, la_50k 1.1432 and 1.1766 for B0 and C2, seed 42).
