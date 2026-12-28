"""Check axis aligned access corridors on rectangular boards. See references/ports.md."""
import argparse
import json
import math
from pathlib import Path
from itertools import combinations


def num(x):
    if type(x) not in (int, float) or not math.isfinite(x):
        raise ValueError(f"invalid dimension {x!r}")
    return x


def overlaps(a, b):
    return all(min(a[i+2], b[i+2]) > max(a[i], b[i]) + 1e-7 for i in (0, 1))


def audit(data):
    w, h = map(num, data["board"])
    if min(w, h) <= 0 or not data["ports"]:
        raise ValueError("expected positive board dimensions and at least one port")
    bodies, checks, issues = {}, {}, []
    for ref, rect in data["bodies"].items():
        l, b, r, t = map(num, rect)
        if not ref or l >= r or b >= t:
            raise ValueError(f"invalid body {ref}")
        bodies[ref] = l, b, r, t
    for p in data["ports"]:
        ref, edge, face = (p[k] for k in ("ref", "edge", "face"))
        if ref not in bodies or ref in checks or edge not in ("N", "S", "E", "W") or face not in ("N", "S", "E", "W", "Z"):
            raise ValueError(f"invalid or duplicate port {ref}")
        x, y = map(num, p["mouth"])
        lo, hi = map(num, p["inset"])
        half, reach, out = num(p["span"])/2, num(p["reach"]), num(p["out"])
        if lo > hi or half <= 0 or min(out, reach) < 0:
            raise ValueError(f"invalid envelope {ref}")
        inset = dict(N=h-y, S=y, E=w-x, W=x)[edge]
        if edge in ("N", "S"):
            center, limit = x, w
            z = (x-half, y-reach, x+half, max(y, h)+out) if edge == "N" else (x-half, min(y, 0)-out, x+half, y+reach)
        else:
            center, limit = y, h
            z = (x-reach, y-half, max(w, x)+out, y+half) if edge == "E" else (min(x, 0)-out, y-half, x+reach, y+half)
        hit = [k for k, box in bodies.items() if k != ref and overlaps(z, box)]
        checks[ref] = dict(edge=edge, face=face, inset_mm=round(inset, 5), zone_mm=[round(v, 5) for v in z], blocked_by=hit)
        for kind, bad in (("wrong_face", face not in (edge, "Z")),
                          ("inset", not lo-1e-6 <= inset <= hi+1e-6),
                          ("corner", center < half or center+half > limit),
                          ("detached_zone", not overlaps(z, bodies[ref])),
                          ("blocked", bool(hit))):
            if bad:
                issues.append(dict(ref=ref, type=kind))
    for a, b in combinations(checks, 2):
        if overlaps(checks[a]["zone_mm"], checks[b]["zone_mm"]):
            issues.append(dict(refs=[a, b], type="shared_access"))
    return dict(ports=checks, issues=issues, scope="2D rectangular envelopes only")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = audit(json.loads(args.input.read_text(encoding="utf-8-sig")))
    report = json.dumps(result, indent=2, ensure_ascii=False)
    if args.out:
        args.out.write_text(report + "\n", encoding="utf-8")
    else:
        print(report)
    raise SystemExit(int(bool(result["issues"])))
