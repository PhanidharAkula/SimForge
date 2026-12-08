# SimForge Data Management

This document describes how SimForge handles data sources, storage,
access control, retention, and ethics. It documents
SimForge's data-management and ethics posture.
Licensing is documented separately in [`doc/LICENSING.md`](LICENSING.md).

---

## 1. Data sources used

SimForge relies *exclusively* on publicly available datasets. No
private, proprietary, license-restricted, or institutionally-gated
data is used at any stage of the pipeline.

| Source | Role | License | Provenance recorded in |
|---|---|---|---|
| **OpenStreetMap** (hash-pinned Geofabrik state-level PBF snapshots) | Road network topology, OSM `highway=traffic_signals` for signal placement, OSM `type=restriction via=node` relations for turn restrictions | ODbL v1.0 | `osm_data/manifest.json` (SHA-256 per PBF) + per-scenario `manifest.xml` (extraction date + bbox) |
| **US Census PUMS microdata** (via cityscape's ModelGen `<city>_model.txt`) | Aggregate population synthesis: households, persons, building locations, JWMNP commute times, JWTRNS mode codes | US Federal public domain (17 U.S.C. § 105) | `doc/MODELGEN_AND_MODES.md` §1 + per-scenario `manifest.xml` |
| **US Census TIGER/Line Cartographic Boundary** (CB 2024 tracts + PRISECROADS) | Visualization-only: choropleth tract polygons + roads basemap for the opt-in `visualization/` component | US Federal public domain | `tools/download_census_tracts.py` + `tools/download_tiger_roads.py` README headers |

## 2. No personally identifiable information (PII)

SimForge never processes individual-level trip records, vehicle GPS
traces, license plates, or any other personally identifiable data.
Specifically:

- **Demand data** comes from cityscape ModelGen output built on PUMS
  *microdata*, which the US Census Bureau releases only for areas (PUMAs)
  of at least 100,000 people and after its own disclosure-avoidance
  processing. SimForge reads those records through ModelGen and never
  handles identifying information.
- **Trip generation** produces *synthetic* trip records seeded by a
  fixed RNG: each trip is a (origin_node, destination_node, departure_time,
  mode) tuple referencing canonical-network nodes, not real persons or
  vehicles. The synthetic generator is deterministic and reproducible
  (`pipeline/demand/generate_census_demand.py`).
- **Network data** comes from OSM, which is itself a non-PII geographic
  database.

SimForge applies no small-cell suppression or departure-time jitter of
its own: its trips are synthetic agents placed on network nodes, and
departure times keep PUMS's integer-minute commute durations (the
"departure bursts" visible in `visualization/README.md`).

## 3. Storage and access control

| Tier | What lives there | Access |
|---|---|---|
| **GitHub repository (public), archived on Zenodo** | Code, documentation, runspecs, SBATCH wrappers, manifest hashes, the `chicago_1k_car`, `nyc_10k_car` and `la_50k_car` bundles, the two large bundles as archives in `study_results/bundles/`, and the summary result files and scripts behind the 2026 paper (`study_results/`). No raw PBFs, no ModelGen files, no raw run outputs | Public (open-source) |
| **Local developer machine** | Full local SimForge checkout, the venv, generated bundles for development, runs under `runs/`, modelgen text files under `modelgen/` | Single user; not shared |
| **OSC HPC (Pitzer / Cardinal / Ascend shared `$HOME`)** | Full repository clone, large generated bundles (`scenarios/chicago_200k_car/`, `scenarios/nyc_500k_car/`), benchmark run outputs under `runs/benchmark_large/` | University-authenticated SSH (Duo 2FA); single user account |
| **GitHub Container Registry** | Pinned container images for reproducible re-execution | Public (read), authenticated push only |
| **Zenodo dataset** (DOI 10.5281/zenodo.24653492) | Per-trip tables of the 2026 paper's runs | Public (CC BY 4.0) |

Raw datasets (PBFs, PUMS modelgen text files) and large generated
bundles are **not** distributed via GitHub due to size; they're either
fetched at build time (`tools/download_osm.py`) from upstream public
URLs hash-verified against `osm_data/manifest.json`, or generated on
demand by `python generate.py --preset <name>` from those hash-pinned
upstream sources.

## 4. Retention

| Asset | Retention |
|---|---|
| Code, docs, runspecs | Indefinite (in git history) |
| Hash-pinned OSM PBFs in `osm_data/` | Indefinite (matched against `osm_data/manifest.json` SHA-256) |
| Modelgen text files in `modelgen/` | Per the upstream cityscape release; SimForge does not redistribute |
| Generated canonical bundles (1K/10K/50K tracked; 200K/500K archived in `study_results/bundles/`) | Indefinite (in git history and the Zenodo archive) |
| Summary results and scripts in `study_results/` | Indefinite (in git history and the Zenodo archive) |
| Per-trip tables of the paper's runs | Indefinite (Zenodo dataset) |
| Raw run outputs under `runs/` on OSC | Per OSC storage policy; not redistributed |
| Container images on GHCR | Same as code (indefinite) |

Raw run outputs (tens of gigabytes) are not held indefinitely; the
per-trip tables extracted from them, the summary results, the bundles,
the manifests and hashes, and the pinned container digest are archived,
so every reported number can be rebuilt and every run re-executed.

## 5. Ethics and oversight

- **No IRB approval required.** The work uses only publicly released
  aggregate data; no human-subjects research is conducted.
- **No animal subjects, no clinical data, no sensitive populations.**
- **Synthetic data labeling.** All generated trip records carry a
  `dest_source` provenance column marking each row as either
  `schedule` (cityscape PUMS-derived) or `gravity` (synthetic gravity
  fallback). `audit_fairness` Q5 and the demand-composition reports use it.
- **Reproducibility-as-ethic.** SimForge's whole-stack hash pinning +
  byte-deterministic adapters + the input audit + the archived result
  files and scripts make every reported number independently checkable. SimForge's
  reproducibility commitments are themselves an
  ethical posture: claims that can't be reproduced shouldn't drive
  policy.

## 6. Reproducibility chain (for citing or building on SimForge)

To reproduce a SimForge benchmark exactly:

1. Clone the repository at a specific release (archived on Zenodo, DOI
   10.5281/zenodo.21385983), or pull the pinned container image by digest.
2. Use the committed bundles, or unpack the large ones from
   `study_results/bundles/`. To regenerate a bundle instead, fetch the
   PBFs with `tools/download_osm.py` (hash-verified against
   `osm_data/manifest.json`) and obtain the cityscape ModelGen
   `<city>_model.txt` files (not distributed with SimForge; see
   `doc/MODELGEN_AND_MODES.md` §1), then run
   `python generate.py --preset <name>`.
3. `python -m execution.run_benchmark <runspec>` to run the matrix
   (the 2026 paper's runspecs are in `study_results/runspecs/`).
4. `python -m evaluation.audit_fairness <run-dir>` to check Q1-Q3 and
   report Q4-Q5.
5. For the 2026 paper, rebuild its tables and figures from the archived
   results with the scripts in `study_results/scripts/` (see
   `study_results/README.md`).

Every step is deterministic, file-based, and re-verifiable against the
hash-pinned inputs.

## 7. Contact

Data-management questions: file a GitHub issue or email the author
(see `README.md`).
