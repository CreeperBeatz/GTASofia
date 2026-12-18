"""c08_37 streets and courtyards (bl. 301 / 306 / 307 / 328, Фантастико, the park by
хан Кубрат). The parking lot by the supermarket gets its booth and raised boom, the park
its benches and picnic tables, the lottery / bakery row a bench and a bin, and a
clothesline stands by the garages. Worn desire lines link the doors to the stops.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as RO

CELL = "c08_37"
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
      "grass": .06, "yard": .06, "playground": .06, "pitch": .06, "bare": .04}
ON = ("pavement", "path_paved", "path_unpaved", "yard", "grass", "playground", "pitch", "bare")
HARD = ("building", "carriageway", "tram_bed", "parking", "pavement", "path_paved",
        "cycleway", "pitch", "playground", "water", "cut", "steps")


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt):
            return k
    return None


def _z(sf, x, y):
    return float(ground(x, y)) + DZ.get(_cls(sf, x, y) or "", 0.0)


def _lanes(cell):
    """Drivable lines within 25 m of the cell (the checker counts neighbours too)."""
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    near = sbox(x0 - 25, y0 - 25, x1 + 25, y1 + 25)
    out = []
    for r in RO.drivable():
        if r["tunnel"] or r["bridge"]:
            continue
        g = RO.line(r)
        if g.intersects(near):
            out.append((g, r["width"] / 2))
    return out


def _face(lanes, x, y):
    best, bd = None, 1e18
    for g, _ in lanes:
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd:
            bd, best = d, (q.x, q.y)
    return math.degrees(math.atan2(best[1] - y, best[0] - x)) if best else 0.0


def _soft(cell, sf, lanes):
    """Soft ground where a worn path or a bed may sit: grass / yard / bare,
    minus buildings, hard surfaces and a margin around every drivable lane."""
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    parts = [sf[k] for k in ("grass", "yard", "bare", "path_unpaved") if sf.get(k) is not None]
    if not parts:
        return None
    cut = [sf[k] for k in HARD if sf.get(k) is not None]
    cut += [g.buffer(hw + .5, cap_style=2) for g, hw in lanes]
    return unary_union(parts).difference(unary_union(cut)).intersection(sbox(x0 + .4, y0 + .4, x1 - .4, y1 - .4))


def _stair(cell, off=1.8):
    """(x, y, wall normal angle) of every staircase entrance, `off` m out of the wall."""
    out = []
    for b in D.in_cell("buildings", cell):
        for e in b.get("entrances", []):
            if e.get("kind") != "staircase" or e["edge"] >= len(b["edges"]):
                continue
            ed = b["edges"][e["edge"]]
            i = ed["i"]
            p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
            t = min(max(e.get("at", 0) / ed["len"], 0.0), 1.0)
            nx, ny = ed["normal"]
            out.append((p[0] + (q[0] - p[0]) * t + nx * off,
                        p[1] + (q[1] - p[1]) * t + ny * off, math.atan2(ny, nx)))
    return out


def _targets(cell):
    """Places people actually walk to: stops, playground, bins, recycling, ATM."""
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    t = []
    for k in ("bus_stop", "tram_stop", "playground", "recycling", "waste_disposal", "atm"):
        for p in D.points.get(k, []):
            if x0 - 20 <= p["x"] <= x1 + 20 and y0 - 20 <= p["y"] <= y1 + 20:
                t.append((p["x"], p["y"]))
    g = surfaces(cell).get("playground")
    if g is not None:
        c = shapely.centroid(g)
        t.append((c.x, c.y))
    return t


def _bed(x, y, ang):
    """One oval soil bed in front of a door: 3.4 x 2.0 m, long axis along the wall."""
    ax, ay = math.cos(ang + math.pi / 2), math.sin(ang + math.pi / 2)
    nx, ny = math.cos(ang), math.sin(ang)
    return Polygon([(x + ax * 1.7 * math.cos(t) + nx * 1.0 * math.sin(t),
                     y + ay * 1.7 * math.cos(t) + ny * 1.0 * math.sin(t))
                    for t in [i * math.pi / 6 for i in range(12)]])


def _booth(m, x, y):
    """Parking booth by the Фантастико lot with its boom RAISED: the lot mouth is
    walled in by three roads, so no horizontal arm could stay out of the lanes."""
    z = float(ground(x, y))
    m.box("concrete", (x, y, z + .06), (3.0, 3.0, .12))                       # pad
    m.box("concrete_panel", (x, y, z + 1.27), (1.9, 1.9, 2.3), color="#c7c2b4")
    m.quad("glass", (x + .96, y - .62, z + 1.05), (x + .96, y + .62, z + 1.05),
           (x + .96, y + .62, z + 1.85), (x + .96, y - .62, z + 1.85))         # window to the lot
    m.quad("door", (x - .96, y + .55, z + .05), (x - .96, y - .55, z + .05),
           (x - .96, y - .55, z + 1.95), (x - .96, y + .55, z + 1.95), color="#5c6a70")
    m.box("metal", (x, y, z + 2.49), (2.4, 2.4, .14), color="#9aa0a2")         # roof
    px, py = x + 1.55, y - 1.15                                                # boom post, SE of the pad
    m.box("metal_dark", (px, py, z + .6), (.22, .22, 1.2))
    for i in range(4):                                                          # boom raised over the drive
        c = "#b23a30" if i % 2 == 0 else "#e8e6df"
        m.box("flat", (px + .05 + .07 * i, py + .04 + .05 * i, z + 1.42 + .42 * i), (.34, .09, .42), color=c)


def _clothesline(m, a, b, r):
    """Two metal poles, a sagging wire and a few pieces of laundry between them."""
    za, zb = float(ground(*a)), float(ground(*b))
    for (x, y), zz in ((a, za), (b, zb)):
        m.tube("metal_dark", [(x, y, zz), (x, y, zz + 2.15)], .035, sides=6, color="#43474b")
    pts = [(a[0] + (b[0] - a[0]) * i / 8, a[1] + (b[1] - a[1]) * i / 8,
            za + (zb - za) * i / 8 + 2.05 - .3 * math.sin(math.pi * i / 8)) for i in range(9)]
    m.tube("metal_dark", pts, .006, sides=4, color="#3c4044")
    col = ["#d8d5cc", "#b9c4cf", "#c9b8a8", "#a8b5a0"]
    for i in range(r.randint(2, 3)):
        t0 = .18 + .5 * i / 3 + .08 * r.random()
        t1 = t0 + .10 + .05 * r.random()
        p = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
                       za + (zb - za) * t + 2.0 - .3 * math.sin(math.pi * t))
        x0, y0, z0 = p(t0)
        x1, y1, z1 = p(t1)
        m.quad("fabric", (x0, y0, z0 - .03), (x1, y1, z1 - .03),
               (x1, y1, z1 - 1.15), (x0, y0, z0 - 1.15), color=col[r.randint(0, 3)])


def build(cell, m, lod):
    sf = surfaces(cell)
    lanes = _lanes(cell)
    soft = _soft(cell, sf, lanes)
    r = rng(cell, "yard")

    if soft is not None and not soft.is_empty:
        stair = _stair(cell)
        tg = _targets(cell)
        # worn desire lines: from most doors to the two nearest things people walk to
        seen = set()
        for (x, y, _ang) in stair:
            key = (round(x / 3), round(y / 3))
            if key in seen or r.random() > .8:
                continue
            seen.add(key)
            for (tx, ty) in sorted(tg, key=lambda t: math.dist((x, y), t))[:2]:
                d = math.dist((x, y), (tx, ty))
                if d < 6 or d > 75:
                    continue
                g = LineString([(x, y), (tx, ty)]).buffer(.35 + .25 * r.random()).intersection(soft)
                if g.is_empty or g.area < 2.5:
                    continue
                if r.random() < .55:
                    m.drape("gravel", g, .02, 5 if lod == 0 else 12, "#e4e0d8")
                else:
                    m.drape("soil", g, .02, 5 if lod == 0 else 12)
        # soil beds at the doors (only some of them, like real courtyards); lod 1: too far to see
        if lod == 0:
            for (x, y, ang) in stair:
                if rng(x, y, "bed").random() > .7:
                    continue
                g = _bed(x, y, ang).intersection(soft)
                if g.is_empty or g.area < 1.2:
                    continue
                m.drape("soil", g, .03, 2)

    if lod == 0:
        _booth(m, -121.0, 5857.0)
        a, b = (-172.0, 5904.0), (-167.0, 5907.0)
        if (all(_cls(sf, *p) in ("yard", "grass", "bare") for p in (a, b))
                and not RO.in_lane(*a, 0) and not RO.in_lane(*b, 0)):
            _clothesline(m, a, b, rng(cell, "line"))


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "props")

    # shrubs and thujas in the door beds - same bed decision as build()
    for (x, y, _ang) in _stair(cell):
        if rng(x, y, "bed").random() > .7:
            continue
        rr = rng(x, y, "bedplants")
        for _ in range(rr.randint(2, 4)):
            t = rr.uniform(0, 2 * math.pi)
            rad = rr.uniform(.2, 1.0)
            q = RO.push_out(x + math.cos(t) * rad * 1.5, y + math.sin(t) * rad * .9, .5)
            if q is None or RO.in_lane(q[0], q[1], 0) or _cls(sf, *q) not in ON:
                continue
            w = rr.random()
            if w < .5:
                n, h = "trees/shrub", rr.uniform(.9, 1.4)
                yield n, q[0], q[1], _z(sf, *q), rr.uniform(0, 360), h / 2.0
            elif w < .8:
                n, h = "trees/shrub_b", rr.uniform(1.2, 2.2)
                yield n, q[0], q[1], _z(sf, *q), rr.uniform(0, 360), h / 3.0
            else:
                n, h = "trees/thuja", rr.uniform(1.6, 3.2)
                yield n, q[0], q[1], _z(sf, *q), rr.uniform(0, 360), h / 5.8

    # fixed furniture: the park, the lottery / bakery row, the stops, the lot edge
    # (name, x, y, rot or "road", kind)
    lanes = _lanes(cell)
    fixed = [("seat", -192.0, 5820.0, "road", "park"), ("seat", -180.0, 5808.0, "road", "park"),
             ("seat", -160.0, 5806.0, "road", "park"), ("seat", -140.0, 5810.0, "road", "park"),
             ("table", -165.0, 5825.0, 15, "park"), ("table", -145.0, 5872.0, -20, "park"),
             ("bin", -188.0, 5845.0, 0, "park"), ("bin", -135.0, 5860.0, 0, "park"),
             ("seat", -127.0, 5903.0, 40, "shops"), ("bin", -123.0, 5906.0, 0, "shops"),
             ("bin", -130.0, 5851.0, 0, "stop"), ("seat", -142.0, 5936.0, "road", "stop"),
             ("bollard", -119.0, 5858.5, 0, "lot"), ("bollard", -122.5, 5854.0, 0, "lot"),
             ("bollard", -108.0, 5856.0, 0, "lot")]
    for name, x, y, rot, kind in fixed:
        q = RO.push_out(x, y, .4 if kind == "lot" else .7)
        if q is None or RO.in_lane(q[0], q[1], 0):
            continue
        x, y = q
        c = _cls(sf, x, y)
        if c not in ON and not (kind == "lot" and c == "parking"):
            continue
        z = _z(sf, x, y)
        if name == "seat":
            n = "furniture/bench_iron" if r.random() < .4 else "furniture/bench"
            a = _face(lanes, x, y) if rot == "road" else rot
            yield n, x, y, z, a + r.uniform(-4, 4), r.uniform(.92, 1.08)
        elif name == "bin":
            n = "furniture/bin_steel" if r.random() < .6 else "furniture/bin_stone"
            yield n, x, y, z, r.uniform(0, 360), 1.0
        elif name == "table":
            yield "furniture/picnic_table", x, y, z, rot + r.uniform(-8, 8), 1.0
        elif name == "bollard":
            yield "furniture/bollard", x, y, z, 0, 1.0