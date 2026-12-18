"""North park (c04_27): a few more benches along the footways, and a rest spot
by the little kiosk at the top of the alley (bench facing the path, bin beside
it). Benches stand on the grass beside the path, facing it."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as RO

SEAT = ("grass", "wood", "bare", "yard")
DZ = .05


def _cls(sf, x, y):
    for k, g in sf.items():
        if shapely.contains(g, Point(x, y)): return k
    return None


def build(cell, m, lod):
    pass                                     # the park needs no ground details beyond the data modules


def place(cell):
    sf = surfaces(cell)
    hard_names = ("building", "carriageway", "pavement", "path_paved", "water", "playground", "parking")
    hard = shapely.union_all([sf[k] for k in hard_names if k in sf]) if any(k in sf for k in hard_names) else Point(1e9, 1e9)
    mapped = [(p["x"], p["y"]) for p in D.points.get("bench", ()) if p["cell"] == cell]
    blds = D.in_cell("buildings", cell) or []
    r = rng(cell, "benches")

    def free(x, y, seat=True):
        if hard.contains(Point(x, y)) or RO.in_lane(x, y, .3): return False
        if seat and _cls(sf, x, y) not in SEAT: return False
        return not any(shapely.contains(Polygon(b["ring"]), Point(x, y)) for b in blds)

    # ---- benches along the footways inside this cell
    lines = []
    for rr in D.in_cell("roads", cell) or []:
        if rr["kind"] in ("footway", "path") and len(rr["pts"]) > 1:
            lines.append(LineString(rr["pts"]))
    for ls in sorted(lines, key=lambda t: -t.length):
        if ls.length < 60: continue
        side = 1
        s = r.uniform(10, 20)
        while s < ls.length - 8:
            p = ls.interpolate(s)
            d = ls.interpolate(min(s + .5, ls.length)) - ls.interpolate(max(s - .5, 0))
            d = np.array([d.x - p.x, d.y - p.y]); dl = float(np.hypot(*d)) or 1.0
            nrm = np.array([-d[1], d[0]]) / dl * 1.35 * side
            x, y = p.x + nrm[0], p.y + nrm[1]
            side = -side
            if free(x, y) and all(math.hypot(x - mx, y - my) > 16 for mx, my in mapped):
                z = ground(x, y) + DZ
                yield "furniture/bench_iron" if r.random() < .4 else "furniture/bench", \
                    x, y, z, math.degrees(math.atan2(p.y - y, p.x - x)) + r.uniform(-5, 5), r.uniform(.92, 1.08)
                if r.random() < .6:
                    bx, by = x + d[0] / dl * 1.1, y + d[1] / dl * 1.1
                    if free(bx, by): yield "furniture/bin_steel", bx, by, ground(bx, by) + DZ, r.uniform(0, 360), 1.0
            s += 30.0 + r.uniform(-4, 6)

    # ---- rest spot by the kiosk at the top of the alley. The hut stands at
    # the edge of the playground surface, so its 5 m ring is playground too:
    # for this spot only the bench is allowed to stand on that surface, 5 m
    # south of the hut and facing it, with a bin beside it.
    k = D.by_id.get("m1914023987")
    if k:
        kc = np.asarray(k["centre"], float)

        def rest_free(px, py):
            if RO.in_lane(px, py, .3):
                return False
            if hard.contains(Point(px, py)) and _cls(sf, px, py) != "playground":
                return False
            return not any(shapely.contains(Polygon(b["ring"]), Point(px, py)) for b in blds)

        x, y = kc[0], kc[1] - 5.0
        if rest_free(x, y) and all(math.hypot(x - mx, y - my) > 16 for mx, my in mapped):
            yield "furniture/bench_iron", x, y, ground(x, y) + DZ, \
                math.degrees(math.atan2(kc[1] - y, kc[0] - x)) + r.uniform(-4, 4), r.uniform(.95, 1.05)
            bx, by = x + 1.7, y + .5
            if rest_free(bx, by):
                yield "furniture/bin_steel", bx, by, ground(bx, by) + DZ, r.uniform(0, 360), 1.0