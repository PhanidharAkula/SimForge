#!/bin/bash
# Pack the per-trip tables of E1, E2 and E8 into one uncompressed tar (the tables are already gzipped), with the
# README next to this script and a SHA256SUMS file. Regular files are hard-linked into a staging folder (no copy);
# the symbolic links in sweep/levelnet/ point to sweep/tables/ and are listed in sweep/levelnet/links.txt instead.
# Submit on Cardinal from the folder holding README.md: sbatch pack.sbatch
#SBATCH --account=PMIU0110
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --time=01:00:00
#SBATCH --job-name=pack_per_trip
#SBATCH --output=%x_%j.out
set -euo pipefail
OUT=$HOME/simforge_per_trip_archive
NAME=simforge_per_trip_tables_2026-11-29
STAGE=$OUT/$NAME
rm -rf "$STAGE"; mkdir -p "$STAGE"
copy_tree() {  # copy_tree <source folder> <target folder>: hard-link every regular file
    (cd "$1" && find . -type f \( -path "./runs/*" -o -path "./static/*" -o -path "./routes/*" -o -name summary.csv -o -name checks.txt \) -print0) |
        while IFS= read -r -d "" f; do mkdir -p "$2/$(dirname "$f")"; ln "$1/$f" "$2/$f"; done
}
copy_tree "$HOME/simforge_rev3_runs/e1_step4" "$STAGE/e1_step4"
for d in tables levelnet long partial; do copy_tree "$HOME/simforge_sweep_runs/analysis/$d" "$STAGE/sweep/$d"; done
copy_tree "$HOME/simforge_e8_runs/analysis/tables" "$STAGE/e8/tables"
L=$HOME/simforge_sweep_runs/analysis/levelnet
(cd "$L" && find . -type l | sort | while read -r f; do
    t=$(readlink -f "$f"); echo "${f#./} -> sweep/tables/${t#$HOME/simforge_sweep_runs/analysis/tables/}"; done) > "$STAGE/sweep/levelnet/links.txt"
cp "$(dirname "$0")/README.md" "$STAGE/README.md" 2>/dev/null || cp README.md "$STAGE/README.md"
(cd "$STAGE" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
tar -cf "$OUT/$NAME.tar" -C "$OUT" "$NAME"
echo "files $(find "$STAGE" -type f | wc -l); links listed $(wc -l < "$STAGE/sweep/levelnet/links.txt")"
ls -l "$OUT/$NAME.tar"
sha256sum "$OUT/$NAME.tar" | tee "$OUT/$NAME.tar.sha256"
