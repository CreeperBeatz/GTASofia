"""Cell c32_-7 street life: dorm blk.11 courtyard and shopfronts on Мл.46 / 8-ми декември.

Stands alone (no imports from other cells). build() adds the small courtyard furniture the
ground modules leave out - entrance aprons, worn paths, flower beds with clipped hedges;
place() adds the benches, bins and bike racks the map data has no points for.
"""
import math
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box, kit, roads

_PAVE = ("pavement", "path_paved")
_YARD = ("yard", "grass", "bare", "flowerbed")

# building -> where flower beds may run along the street edge (fraction of the edge)
_BEDS = {"w42207333": (.25, .75), "w1249912794": (.5,), "w1126101272": (.5,), "w461484851": (.5,)}
# building -> [(fraction along edge, prop kind)]; the spot is found on real pavement
_PROPS = {
    "w42207333": [(.3, "furniture/bench"), (.7, "furniture/bench_iron"), (.5, "furniture/bike_rack")],
    "w1249912794": [(.4, "furniture/bench_iron"), (.6, "furniture/bin_steel")],
    "w1126101272": [(.5, "furniture/bench"), (.2, "furniture/bin_steel")],
    "w614283054": [(.5, "furniture/bin_steel")],
    "w461484851": [(.5, "furniture/bench")],
}
# free-standing spots not tied to a building (x, y, prop)
_EXTRA = []


def _cls(sf, x, y):
    for k, g in sf.items():
        if g is not None and g.contains(Point(x, y)):
            return k
    return None


def _edges(b):
    """Non-party edges of a building, street-facing first: (p, d, n, L, road_dist)."""
    R = b["ring"]; E = {e["i"]: e for e in (b.get("edges") or [])}
    out = []
    for i in range(len(R)):
        e = E.get(i)
        if not e or e.get("party", 0) > .5:
            continue
        p, q = R[i], R[(i + 1) % len(R)]
        L = math.dist(p, q)
        if L < 6:
            continue
        d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        rd = e.get("road_dist") if e.get("road_dist") is not None else 99
        out.append(((0 if e.get("road") else 1, rd), p, d, (d[1], -d[0]), L))
    out.sort(key=lambda t: t[0])
    return [(p, d, n, L) for _, p, d, n, L in out]


def _at(p, d, n, u, t):
    return (p[0] + d[0] * u + n[0] * t, p[1] + d[1] * u + n[1] * t)


def _kerb_t(sf, p, d, n, u, stop=12.0):
    """t of the first carriageway / tram bed along the outward normal: nothing goes past it."""
    t = .3
    while t < stop:
        if _cls(sf, *_at(p, d, n, u, t)) in ("carriageway", "tram_bed", "water"):
            return t
        t += .3
    return stop


def build(cell, m, lod):
    sf = surfaces(cell)
    step = 8 if lod == 0 else 16
    for bid, fracs in _BEDS.items():
        b = D.by_id.get(bid)
        if not b:
            continue
        es = _edges(b)
        if not es:
            continue
        p, d, n, L = es[0]
        r = rng(bid, "cell")
        # entrance apron: a concrete pad bridging building and pavement at the middle of the edge
        km = min(_kerb_t(sf, p, d, n, L / 2 + du) for du in (-2.6, 0, 2.6))
        if km >= 3.0:
            ta = min(2.4, km - .6)
            quad = Polygon([_at(p, d, n, L / 2 - 2.6, .2), _at(p, d, n, L / 2 + 2.6, .2),
                            _at(p, d, n, L / 2 + 2.6, ta), _at(p, d, n, L / 2 - 2.6, ta)])
            if not quad.intersection(cell_box(cell)).is_empty:
                m.drape("paving_slab", quad, .15, 6)
        # worn path from the entrance out towards the yard / service road
        pts = []
        t = 1.5
        while t < min(14, km - .8):
            pts.append(_at(p, d, n, L / 2, t))
            t += 1.0
        if len(pts) > 3:
            m.drape("soil", LineString(pts).buffer(.9, cap_style=1), .09, step)
        # flower beds: strip of soil with a clipped hedge border where the yard is open
        for f in fracs:
            u = L * f
            kerb = min(_kerb_t(sf, p, d, n, u + du) for du in (-2.6, 0, 2.6)) - 1.6   # lane bends: worst case
            run = []
            for tt in [2 + .5 * k for k in range(17)]:
                if tt < kerb and _cls(sf, *_at(p, d, n, u, tt)) in _YARD:
                    run.append(tt)
                elif run:
                    break
            if len(run) < 5:
                continue
            t0, t1 = run[0], run[-1]
            if t1 - t0 > 9:
                t1 = t0 + 9
            tc = (t0 + t1) / 2
            bed = Polygon([_at(p, d, n, u - 2.6, tc - .55), _at(p, d, n, u + 2.6, tc - .55),
                           _at(p, d, n, u + 2.6, tc + .55), _at(p, d, n, u - 2.6, tc + .55)])
            m.drape("soil", bed, .10, 5)
            ring = list(bed.exterior.coords)
            zs = [ground(x, y) + .10 for x, y in ring]
            kit.hedge(m, ring, zs, .45, lod, rng(bid, "hedge", f), .3)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "props")
    used = []

    def free(x, y):
        if roads.in_lane(x, y, .3):
            return False
        for ux, uy in used:
            if math.dist((ux, uy), (x, y)) < 2.2:
                return False
        return True

    def spots(b):
        """Furniture spots: the pavement strip along each non-party edge, at 5 stations."""
        out = []
        for p, d, n, L in _edges(b):
            ang = math.degrees(math.atan2(n[1], n[0]))
            for f in (.2, .35, .5, .65, .8):
                u = L * f
                ts = [.6 + .25 * k for k in range(30)
                      if _cls(sf, *_at(p, d, n, u, .6 + .25 * k)) in _PAVE]
                if not ts or ts[-1] - ts[0] < .8:
                    continue
                x, y = _at(p, d, n, u, (ts[0] + ts[-1]) / 2)
                out.append((x, y, ang, d, u, L))
        return out

    def emit(x, y, kind, rot):
        if not free(x, y):
            return
        used.append((x, y))
        yield kind, x, y, ground(x, y) + .13, rot, 1.0

    for bid, spec in _PROPS.items():
        b = D.by_id.get(bid)
        if not b:
            continue
        cand = spots(b)
        for f, kind in spec:
            ok = [c for c in cand if free(c[0], c[1])]
            if not ok:
                continue
            pick = min(ok, key=lambda c: abs(c[4] - c[5] * f))   # station nearest the wanted fraction
            x, y, ang, d, u, L = pick
            rot = ang + r.uniform(-6, 6)
            for item in emit(x, y, kind, rot):
                yield item
            if kind.startswith("furniture/bench"):
                bx, by = x + d[0] * 2.6, y + d[1] * 2.6
                if _cls(sf, bx, by) in _PAVE:
                    for item in emit(bx, by, "furniture/bin_steel" if r.random() < .5 else "furniture/bin_stone",
                                     r.uniform(0, 360)):
                        yield item
    for x, y, kind in _EXTRA:
        if free(x, y) and _cls(sf, x, y) in _PAVE:
            for item in emit(x, y, kind, r.uniform(0, 360)):
                yield item