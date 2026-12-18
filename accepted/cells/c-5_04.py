"""Cell c-5_04: the office campus of the former Профсъюзна школа (бул. Никола Петков 84) and the
last villas of бул. Букет / ул. Евлия Челеби (Ovcha kupel South).

Big 1970s-90s office slabs, an industrial hall, a retail block by Любляна 46, a ruined wing of
the old school, and a handful of 1940s-50s houses under very big trees. What the generic
modules leave empty here: worn paths from the road to the office and shop entrances, a footpath
through the campus, entrance paths and flower strips for the Buket villas, benches on the
campus lawn and bins at the shop doors.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_W, PATH_DZ = 1.8, .11
VILLA_KINDS = ("house", "yes")
SHOP_KINDS = ("office", "retail", "commercial", "hotel")


def _road_lines(cell):
    out = []
    for r in D.in_cell("roads", cell):
        pts = [p[:2] for p in r["pts"]]
        if len(pts) > 1: out.append((LineString(pts), r))
    return out


def _strip(a, b, w):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d))
    if L < 1e-6: return None
    n = np.array([-d[1], d[0]]) / L * w / 2
    return Polygon([a - n, b - n, b + n, a + n])


def build(cell, m, lod):
    cb = cell_box(cell)
    roads = _road_lines(cell)
    blds = D.in_cell("buildings", cell)
    others = [Polygon(b.ring).buffer(.4) for b in blds]
    for o in others: shapely.prepare(o)
    step = 2 if lod == 0 else 8

    # ---- entrance paths: from the road edge to the facade of every office / shop / hall
    for b in blds:
        if b.kind not in SHOP_KINDS and b.kind != "industrial": continue
        E = [e for e in (b.edges or []) if e.get("road")]
        if not E: continue
        e = min(E, key=lambda e: e.get("road_dist", 99))
        if e.get("party", 0) > .5 or not roads: continue
        if (b.area or 0) > 2500: continue
        p = np.asarray(b.ring[e["i"]], float)
        q = np.asarray(b.ring[(e["i"] + 1) % len(b.ring)], float)
        d = p + (q - p) * .5
        L, rec = min(roads, key=lambda t: t[0].distance(Point(d)))
        s = L.project(Point(d)); rp = np.array(L.interpolate(s).coords[0])
        w_road = rec.get("width", 6.0) or 6.0
        t1 = float(np.hypot(*(d - rp))) - w_road / 2 - .35
        if t1 < 1.5: continue
        n = (d - rp) / (float(np.hypot(*(d - rp))) or 1)
        g = _strip(rp + n * (w_road / 2 + .35), d, PATH_W).intersection(cb)
        if g.is_empty or g.area < 1.0: continue
        if any(o.intersects(g) for o in others): continue
        m.drape("paving", g, PATH_DZ, step)

    # ---- villa fronts on Букет / Евлия Челеби: worn paving to the door
    for b in blds:
        if b.kind not in VILLA_KINDS or (b.area or 0) > 300: continue
        E = [e for e in (b.edges or []) if e.get("road")]
        if not E or not roads: continue
        e = min(E, key=lambda e: e.get("road_dist", 99))
        if e.get("party", 0) > .5: continue
        r = rng(b.id, "door")
        ring = b.ring; i = e["i"]
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
        d = p + (q - p) * (.38 + .24 * r.random())
        n = np.asarray(e["normal"], float)
        L, rec = min(roads, key=lambda t: t[0].distance(Point(d)))
        s = L.project(Point(d)); rp = np.array(L.interpolate(s).coords[0])
        t1 = float(np.hypot(*(d - rp))) - (rec.get("width", 6.0) or 6.0) / 2 - .35
        if t1 < 1.2: continue
        g = _strip(d + n * .25, d + n * t1, 1.3).intersection(cb)
        if g.is_empty or g.area < 1.0: continue
        if any(o.intersects(g) for o in others): continue
        m.drape("gravel", g, .06, step)

    if lod == 0:
        # ---- soil strips with flowers along the office entrance paths
        for b in blds:
            if b.kind not in SHOP_KINDS: continue
            r = rng(b.id, "bed")
            if r.random() > .6: continue
            E = [e for e in (b.edges or []) if e.get("road")]
            if not E or not roads: continue
            e = min(E, key=lambda e: e.get("road_dist", 99))
            ring = b.ring; i = e["i"]
            p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
            n = np.asarray(e["normal"], float)
            t = np.array([-n[1], n[0]])
            c = p + (q - p) * (.5 + .18 * (1 if r.random() < .5 else -1)) + n * 1.6
            g = _strip(c - t * 1.6, c + t * 1.6, 1.2)
            if g is None or not cb.buffer(-3).contains(g): continue
            if any(o.intersects(g) for o in others): continue
            if R.in_lane(c[0], c[1], .5): continue
            m.drape("soil", g, .09, 2, "#8a7a62")


def place(cell):
    """Benches on the campus lawn by the office entrance, bins at the shop doors."""
    cb = cell_box(cell).buffer(-6)
    S = surfaces(cell)
    for bid, dx, dy, kind in (("w167324772", 0, -24, "bench"), ("w167324772", 10, -22, "bin_steel"),
                              ("w1498419722", -6, -6, "bin_steel"), ("w167324669", 4, -18, "bench")):
        b = D.by_id.get(bid)
        if not b: continue
        c = np.asarray(b.centre, float) + np.array([dx, dy])
        if not cb.contains(Point(c).buffer(1.5)): continue
        if any(Polygon(bb.ring).buffer(.5).covers(Point(c)) for bb in D.in_cell("buildings", cell)): continue
        p = R.push_out(c[0], c[1], .8)
        if p is None or R.in_lane(p[0], p[1], .4): continue
        z = float(ground(p[0], p[1]))
        if S.get("pavement") is not None and S["pavement"].contains(Point(p)): z += .13
        v = np.asarray(b.centre, float) - np.array(p)
        yield f"furniture/{kind}", p[0], p[1], z, math.degrees(math.atan2(v[1], v[0])), 1.0