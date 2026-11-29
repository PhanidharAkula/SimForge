"""Compare a rerun's per-trip outputs with the published run's (platform check, manuscript Section V-B).

For each pair: SUMO tripinfo.xml from <tripinfos> on (the header holds paths and dates), MATSim output_trips (decompressed,
sorted by person so the order of equal lines cannot matter), DTALite agent.csv. Prints each file's md5, whether the two are
byte-identical, the number of trips that differ, the largest travel-time difference, and each side's mean travel time (for
DTALite weighted by path volume).

Usage: python compare.py <label> <engine> <rerun file> <published file> [<label> <engine> <rerun> <published> ...]
"""
import csv
import gzip
import hashlib
import io
import re
import sys


def sumo(path):
    text = open(path, encoding="utf-8").read()
    body = text[text.index("<tripinfos"):]
    trips = {m.group(1): float(m.group(2)) for m in re.finditer(r'<tripinfo id="([^"]+)"[^>]*?duration="([-0-9.]+)"', body)}
    return body.encode(), trips


def hms(x):
    h, m, s = x.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def matsim(path):
    raw = gzip.open(path, "rt").read()
    header, *lines = raw.splitlines()
    body = "\n".join([header] + sorted(lines)).encode()
    trips = {r["person"]: hms(r["trav_time"]) for r in csv.DictReader(io.StringIO(raw), delimiter=";")}
    return body, trips


def dtalite(path):
    raw = open(path, "rb").read()
    trips, weights = {}, {}
    for k, r in enumerate(csv.DictReader(io.StringIO(raw.decode()))):
        key = f"{r.get('o_zone_id')}-{r.get('d_zone_id')}-{k}"
        trips[key] = float(r["travel_time"]) * 60.0
        weights[key] = float(r["volume"])
    return raw, (trips, weights)


def mean(trips, weights=None):
    if weights is None:
        return sum(trips.values()) / len(trips)
    w = sum(weights.values())
    return sum(trips[k] * weights[k] for k in trips) / w


def main():
    args = sys.argv[1:]
    for i in range(0, len(args), 4):
        label, engine, new, ref = args[i:i + 4]
        read = {"sumo": sumo, "matsim": matsim, "dtalite": dtalite}[engine]
        bn, tn = read(new)
        br, tr = read(ref)
        if engine == "dtalite":
            (tn, wn), (tr, wr) = tn, tr
        else:
            wn = wr = None
        common = [k for k in tn if k in tr]
        diff = [abs(tn[k] - tr[k]) for k in common if tn[k] != tr[k]]
        print(f"{label} ({engine}): rerun md5 {hashlib.md5(bn).hexdigest()}, published md5 {hashlib.md5(br).hexdigest()}, "
              f"byte-identical {bn == br}; trips {len(tn)} / {len(tr)}, in both {len(common)}, differ {len(diff)}, "
              f"largest difference {max(diff) if diff else 0.0:.4f} s; mean {mean(tn, wn):.4f} s / {mean(tr, wr):.4f} s")


if __name__ == "__main__":
    main()
