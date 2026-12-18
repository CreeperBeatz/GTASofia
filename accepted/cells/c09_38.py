"""c09_38 courtyard (bl. 303 / 330 / 332 / 333, ж.к. Надежда 3, ул. Царевец / Хан Кубрат).

The football pitch gets its sideline bench, the little playground its benches,
the Царевец shop row its picnic tables and a bin, and a clothesline stands in
the yard by the footpath. Worn desire lines connect the staircase doors to the
stops, the pitch and the bins. Clipped to soft ground, kept out of the lanes.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
from ks import roads as RO

CELL = "c09_38"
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
    """Places people actually walk to: stops, playground, pitch, bins, recycling."""
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    t = []
    for k in ("bus_stop", "tram_stop", "playground", "recycling", "waste_disposal"):
        for p in D.points.get(k, []):
            if x0 - 20 <= p["x"] <= x1 + 20 and y0 - 20 <= p["y"] <= y1 + 20:
                t.append((p["x"], p["y"]))
    for k in ("playground", "pitch"):
        g = surfaces(cell).get(k)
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

    # a clothesline in the yard between bl. 303 and the shop row
    if lod == 0:
        for a, b in (((13.0, 6087.0), (19.0, 6091.0)), ((11.0, 6090.0), (17.0, 6094.0)),
                     ((15.0, 6084.0), (21.0, 6088.0))):
            if (all(_cls(sf, *p) in ("yard", "grass", "bare") for p in (a, b))
                    and not RO.in_lane(*a, 0) and not RO.in_lane(*b, 0)):
                _clothesline(m, a, b, rng(cell, "line"))
                break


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

    # fixed furniture: pitch sideline, playground, Царевец shop row
    # (name, x, y, rot or "road", kind)
    fixed = [("seat", 104.5, 6043.0, 0, "pitch"), ("bin", 104.0, 6045.5, 0, "pitch"),
             ("seat", 93.0, 6081.0, 90, "play"), ("seat", 100.0, 6081.0, 90, "play"),
             ("bin", 96.5, 6081.0, 0, "play"),
             ("table", 17.0, 6107.0, 20, "shop"), ("table", 13.0, 6119.0, -30, "shop"),
             ("bin", 18.5, 6105.5, 0, "shop"), ("bin", 14.0, 6122.0, 0, "shop"),
             ("seat", 15.0, 6112.0, 0, "shop"), ("bike_rack", 12.5, 6127.0, 0, "shop")]
    for name, x, y, rot, kind in fixed:
        q = RO.push_out(x, y, .7)
        if q is None or RO.in_lane(q[0], q[1], 0) or _cls(sf, *q) not in ON:
            continue
        x, y = q
        z = _z(sf, x, y)
        if name == "seat":
            n = "furniture/bench_iron" if r.random() < .4 else "furniture/bench"
            yield n, x, y, z, rot + r.uniform(-4, 4), r.uniform(.92, 1.08)
        elif name == "bin":
            n = "furniture/bin_steel" if r.random() < .6 else "furniture/bin_stone"
            yield n, x, y, z, r.uniform(0, 360), 1.0
        elif name == "table":
            yield "furniture/picnic_table", x, y, z, rot + r.uniform(-8, 8), 1.0
        elif name == "bike_rack":
            yield "furniture/bike_rack", x, y, z, rot, 1.0