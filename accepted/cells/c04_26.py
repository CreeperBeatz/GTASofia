"""Central alley of the park (c04_26): more benches and bins along the main
footway so the long walk has places to rest, placed on the grass beside the
path, facing it, skipping spots where a mapped bench already stands."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as RO

SEAT = ("grass", "wood", "bare", "yard")          # a bench belongs on soil, not on the path
DZ = .05


def _cls(sf, x, y):
    for k, g in sf.items():
        if shapely.contains(g, Point(x, y)): return k
    return None


def _line_geoms(cell):
    """The park footways of this cell as (LineString, width), longest first."""
    out = []
    for r in D.in_cell("roads", cell) or []:
        if r["kind"] in ("footway", "path") and len(r["pts"]) > 1:
            out.append((LineString(r["pts"]), r.get("width") or 1.8))
    out.sort(key=lambda t: -t[0].length)
    return out


def _benches(cell, sf, hard, mapped, lines, step, off, seed):
    """Benches every `step` m along each long footway, alternating sides, on the
    grass beside the path, facing it; a bin by every second one."""
    r = rng(cell, "benches")
    for ls, w in lines:
        if ls.length < 60: continue
        side = 1
        s = r.uniform(12, 22)
        while s < ls.length - 10:
            p = ls.interpolate(s)
            d = ls.interpolate(min(s + .5, ls.length)) - ls.interpolate(max(s - .5, 0))
            d = np.array([d.x - p.x, d.y - p.y]); nrm = np.array([-d[1], d[0]])
            nl = float(np.hypot(*nrm)) or 1.0; nrm = nrm / nl * off * side
            x, y = p.x + nrm[0], p.y + nrm[1]
            side = -side
            ok = (not hard.contains(Point(x, y))) and _cls(sf, x, y) in SEAT \
                and not RO.in_lane(x, y, .3) and all(math.hypot(x - mx, y - my) > 16 for mx, my in mapped)
            if ok and not any(shapely.contains(Polygon(b["ring"]), Point(x, y)) for b in D.in_cell("buildings", cell) or []):
                z = ground(x, y) + DZ
                rot = math.degrees(math.atan2(p.y - y, p.x - x)) + r.uniform(-5, 5)
                nm = "furniture/bench_iron" if r.random() < .4 else "furniture/bench"
                yield nm, x, y, z, rot, r.uniform(.92, 1.08)
                if r.random() < .6:
                    bx, by = x + d[0] / (float(np.hypot(*d)) or 1) * 1.1, y + d[1] / (float(np.hypot(*d)) or 1) * 1.1
                    if not hard.contains(Point(bx, by)) and _cls(sf, bx, by) in SEAT:
                        yield "furniture/bin_steel", bx, by, ground(bx, by) + DZ, r.uniform(0, 360), 1.0
            s += step + r.uniform(-4, 6)


def build(cell, m, lod):
    pass                                     # the park needs no ground details beyond the data modules


def place(cell):
    sf = surfaces(cell)
    hard = shapely.union_all([sf[k] for k in ("building", "carriageway", "pavement", "path_paved", "water", "playground", "parking") if k in sf]) \
        if any(k in sf for k in ("building", "carriageway", "pavement", "path_paved", "water", "playground", "parking")) else Point(1e9, 1e9)
    mapped = [(p["x"], p["y"]) for p in D.points.get("bench", ()) if p["cell"] == cell]
    lines = [t for t in _line_geoms(cell) if t[0].length > 60]
    yield from _benches(cell, sf, hard, mapped, lines, 30.0, 1.35, "benches")