---
title: 'SimForge: A reproducible, cross-simulator benchmarking framework for urban traffic simulation'
tags:
  - Python
  - traffic simulation
  - urban mobility
  - reproducibility
  - benchmarking
  - SUMO
  - MATSim
  - DTALite
authors:
  - name: Phanidhar Akula
    orcid: 0009-0002-1414-2934
    corresponding: true
    affiliation: 1
affiliations:
  - name: Department of Computer Science and Software Engineering, Miami University, Oxford, OH, USA
    index: 1
date: 1 December 2026
bibliography: paper.bib
---

# Summary

SimForge is a Python framework for reproducible, cross-simulator benchmarking of urban traffic simulators. From a single canonical description of a city, a five-file bundle (road network, travel demand, traffic signals, run configuration, and a SHA-256 hash manifest) generated from open data such as OpenStreetMap, the U.S. Census, and LandScan population grids, SimForge drives three structurally different simulators, SUMO [@krajzewicz2012sumo], MATSim [@horni2016matsim], and DTALite [@zhou2014dtalite] (via Path4GMNS [@path4gmns2024]), from one shared, validated input. The fairness-critical machinery lives in a shared layer rather than in the engines: a strongly-connected-component and feasibility filter produces a single admissible trip set that every engine must run, and routes are computed once by a turn-restriction-aware fastest-path search and shared by SUMO and MATSim, while DTALite assigns its own paths. Before any comparison is reported, a machine-checked audit (questions Q1 through Q5) verifies that the engines receive the same admissible trips on the same network: byte-identical feasibility verdicts, equal network node and link counts, and equal simulated trip counts. Each benchmark cell runs inside a content-addressed container, and SimForge reports cross-engine consistency using the root-mean-square error, the GEH statistic [@dowling2004geh], and the Kolmogorov-Smirnov distance [@smirnov1948ks], alongside scalability, throughput, and a seed-stability index over repeated engine seeds, all collected into an automatically emitted scorecard.

# Statement of need

Traffic simulators each encode decades of modeling expertise, yet they disagree, and a reported difference between two of them is hard to interpret. When two engines report travel times that differ by, for example, 10% on the same scenario, that difference may come from the engines' traffic models, but it may equally come from how each engine read the inputs, from different default settings, from floating-point or thread-scheduling non-determinism, or from undocumented version differences. Existing cross-simulator studies, including single-engine calibration efforts, small two-engine comparisons, and feature surveys [@bazzan2014review], generally do not verify programmatically that the engines received identical inputs, so a measured difference cannot be traced to its source.

SimForge removes the input-side confounds with four mechanisms: a canonical input schema with field-level validators, deterministic fixed-seed adapters, a machine-checked Q1 to Q5 audit executed before every comparison, and a content-addressed container that pins the engines and toolchain by digest, with the code fixed by its commit. Identical inputs do not make two engines equivalent, since their default settings still differ, so SimForge's runspecs also support aligning settings such as speed variation, capacity, and the stuck-vehicle rule one at a time; what remains after alignment is an engine effect, which with one implementation per modeling paradigm cannot be split into paradigm and implementation. The design follows community benchmarks such as MLPerf [@mattson2020mlperf] and the FAIR principles for reproducible research [@wilkinson2016fair; @pineau2021reproducibility]. SimForge also generates structured travel demand from open population and land-use data using a CITYSCAPE-style model [@rao2023cityscape]: car commutes from person schedules, some split at a school stop, rather than uniformly random trips; the demand is synthetic and not calibrated to observed travel. The framework targets transportation researchers who need defensible cross-engine comparisons and practitioners who must choose a simulator for a specific planning decision.

# State of the field

The engines SimForge orchestrates are mature, widely used systems: SUMO [@krajzewicz2012sumo] for microscopic and mesoscopic simulation, MATSim [@horni2016matsim] for agent-based queue simulation, and DTALite [@zhou2014dtalite] for path-based user-equilibrium assignment, run through Path4GMNS [@path4gmns2024]. Around them sits a rich open-source ecosystem in which each tool addresses one layer of the workflow: dyntapy [@ortmann2022dyntapy] provides static and dynamic traffic assignment in Python, ActivitySim [@activitysim] generates activity-based travel demand for planning agencies, and CityFlow [@zhang2019cityflow] offers a fast simulator aimed at reinforcement-learning research. Each of these is an engine or a modeling layer; none is a neutral harness for comparing engines against one another.

Cross-simulator evidence in the literature therefore comes largely from ad hoc pairwise comparisons and qualitative feature surveys [@bazzan2014review], which rarely verify programmatically that every engine consumed identical inputs, leaving engine differences confounded with input-translation artifacts, configuration defaults, and version drift. Adjacent fields solved the analogous problem with community benchmark harnesses such as MLPerf [@mattson2020mlperf], which made claims comparable by standardizing inputs, rules, and audits. Urban traffic simulation has lacked an equivalent. SimForge fills that role: it is not another simulator but the benchmarking layer that runs existing simulators under a machine-checked input contract.

# Software design

SimForge is organized as three layers with one deliberate rule: everything fairness-critical lives in shared code, never in per-engine code. The generation pipeline builds the canonical five-file bundle from open data; thin adapters translate that bundle into each engine's native format under a three-function contract (prepare, run, parse); and the evaluation layer runs the audit and computes all metrics. Adding an engine means implementing the three functions, while the audit and metrics apply unchanged.

Four trade-offs shaped the design. First, the canonical schema is deliberately a common denominator: it carries validated, hash-pinned data that every engine can consume symmetrically. For example, traffic-signal phase tables are validated and hash-pinned in the bundle but not yet wired into engine dynamics, so all engines simulate the same unsignalized network rather than asymmetrically signalized ones. Second, feasibility and routing are computed once, upstream of every engine: a shared strongly-connected-component filter fixes the admissible trip set, and a turn-restriction-aware fastest-path search on free-flow time produces one route set that SUMO and MATSim both drive, so differences between them come from how they move traffic and from their settings rather than from routing; DTALite retains its own assignment, a documented asymmetry rather than a hidden one. Third, comparability wins over engine-optimal tuning: fixed seeds and deterministic single-pass configurations are the defaults, the same seed and horizon propagate to every engine from one configuration file, and settings that differ between engines are aligned explicitly in runspecs rather than assumed equal. Fourth, reproducibility is anchored to content digests rather than version numbers: a run is identified by the digest of its container image together with the code commit, a choice motivated by the observation that identical version pins can still admit output drift when the surrounding code or data changes.

# Research impact statement

SimForge grew out of the author's master's thesis (Miami University, 2026). A companion research manuscript (under review) reports a corrected and extended cross-simulator study built on it, across Chicago, New York City, and Los Angeles at demand tiers from 1,000 to 500,000 trips and a demand sweep on fixed networks; its result files, analysis and figure scripts, run configurations, and checks are in the repository's `study_results/` folder, and its per-trip tables are archived as a separate dataset. The repository also ships pinned canonical scenario bundles, runspecs for the canonical benchmark matrix, a test suite of 755 tests, versioned releases archived on Zenodo, and a container image built by continuous integration and pinned by digest, so the benchmark reproduces end-to-end from a single command per scenario. The near-term significance is practical: researchers comparing engines gain a harness in which any reported difference is backed by a passing input audit, practitioners selecting a simulator for a planning decision gain audit-backed evidence in place of anecdote, and engine developers gain a controlled rig in which a difference between engines can be traced to a setting or to the engine itself.

# AI usage disclosure

The author used Anthropic's Claude, a large language model, as an assistant during development, helping draft code, tests, and documentation, and helping edit this manuscript. The framework's design, the experimental methodology, and all reported results are the author's own; the author reviewed, tested, and validated all AI-assisted output and takes full responsibility for the software and this paper.

# Acknowledgements

The author thanks Dhananjai M. Rao for advising this work, and the maintainers of SUMO, MATSim, and Path4GMNS, whose open-source simulators make it possible.

# References
