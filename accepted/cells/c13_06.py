"""Hand-made details of c13_06 (Дедеагач / бл. 91-93-60А towers, НЧ „Светлина - 1940“).

Adds what the shared modules do not: worn dirt desire-lines from every mapped door
towards the pavement, clothes lines in the courtyard gardens, a booth and a boom
barrier at the parking entrance, and café tables on the pavement outside the
ground-floor cafés of бл. 60А.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

DIRT = ("#b7a98d", "#ab9c82", "#c0b295")          # worn soil over grass, dry season


# ---------------------------------------------------------------- helpers
def _door(b, p):
    """(x, y) of a mapped entrance and the outward direction of its edge."""
    ring = b["ring"]; i = p["edge"]
    a = np.array(ring[i][:2], float); c = np.array(ring[(i + 1) % len(ring)][:2], float)
    L = float(np.linalg.norm(c - a))
    if L < 1.2 or "at" not in p or p["at"] is None: return None
    pt = a + (c - a) * (float(p["at"]) / L)
    n = np.array([c[1] - a[1], a[0] - c[0]]); n /= np.linalg.norm(n)      # outward for CCW
    cen = np.array(Polygon(ring).centroid.coords[0])
    if np.dot(n, pt - cen) < 0: n = -n
    return pt, n, L


def _guards(cell, bx):
    """(lane, buildings, allowed-ground) shapely shapes for safety tests."""
    near = shapely.box(*bx.bounds).buffer(30)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)])
    hs = unary_union([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)])
    shapely.prepare(lane); shapely.prepare(hs)
    sf = {k: g for k, g in surfaces(cell).items() if g is not None}
    soft = unary_union([sf[k] for k in ("grass", "yard", "bare", "wood") if k in sf])
    return lane, hs, soft, shapely.box(*bx.bounds)


def _free(x, y, lane, hs):
    return not lane.contains(Point(x, y)) and not hs.contains(Point(x, y))


# ---------------------------------------------------------------- ground details
def build(cell, m, lod):
    if lod: return                                      # lod 1: keep it under the small budget
    bx = cell_box(cell)
    lane, hs, soft, cellq = _guards(cell, bx)
    r = rng(cell, "cell")

    # ---- worn desire-lines: door -> pavement, only over grass/yard/bare
    for b in D.in_cell("buildings", cell):
        rb = rng(b["id"], "path")
        for p in b.get("entrances") or []:
            d = _door(b, p)
            if not d: continue
            pt, n, L = d
            E = {e["i"]: e for e in b["edges"]}
            e = E.get(p["edge"]) or {}
            reach = min((e.get("road_dist") or 6.0) + 2.0, 26.0)
            end = pt + n * reach
            line = LineString([pt, end])
            strip = line.buffer(rb.uniform(.55, .95), cap_style=2).intersection(soft).intersection(cellq)
            if strip.is_empty or strip.area < 4: continue
            m.drape("soil", strip, dz=.03, step=2.0, color=rb.choice(DIRT))

    # ---- clothes lines in the courtyard gardens
    sf = surfaces(cell)
    yards = unary_union([sf[k] for k in ("yard", "grass") if sf.get(k) is not None]) if sf.get("yard") is not None or sf.get("grass") is not None else None
    if yards is not None:
        parts = [g for g in shapely.get_parts(yards) if g.geom_type == "Polygon" and 90 < g.area < 1600]
        r.shuffle(parts)
        for g in parts[:3]:
            rc = rng(g.wkt[:40], "line")
            cen = np.array(g.centroid.coords[0])
            th = rc.uniform(0, math.pi)
            dvec = np.array([math.cos(th), math.sin(th)])
            hits = []
            for s in (-1, 1):
                ray = LineString([cen, cen + dvec * s * 60])
                cut = g.exterior.intersection(ray)
                pts = list(getattr(cut, "geoms", [cut]))
                pts = [np.array(p.coords[0]) for p in pts if p is not None and not p.is_empty]
                if not pts: continue
                co = max(pts, key=lambda p: np.linalg.norm(p - cen))
                hits.append(cen + (co - cen) * .94)
            if len(hits) != 2 or np.linalg.norm(hits[0] - hits[1]) < 9: continue
            a, c = hits
            seg = LineString([tuple(a), tuple(c)])
            if not g.covers(seg): continue
            ok = True
            for i in range(15):
                s = seg.interpolate(i / 14)
                if not _free(s.x, s.y, lane, hs): ok = False; break
            if not ok: continue
            za, zc = ground(*a), ground(*c)
            for q, z in ((a, za), (c, zc)):
                m.tube("metal", [(q[0], q[1], z - .1), (q[0], q[1], z + 1.9)], .05, 6, "#7d7f82")
            for h in (1.78, 1.55):
                pts = [(a[0], a[1], za + h), ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, (za + zc) / 2 + h - .14), (c[0], c[1], zc + h)]
                m.tube("metal", pts, .012, 4, "#c9c9c4")
            for t in (.3, .55, .8):                     # a couple of hung cloths, muted
                q = a + (c - a) * t
                w = rc.uniform(.5, .9); hgt = rc.uniform(.7, 1.1)
                zt = (za + (zc - za) * t) + 1.7 - .1 * math.sin(math.pi * t)
                m.quad("fabric", (q[0], q[1], zt), (q[0] + .06 * math.sin(th), q[1] - .06 * math.cos(th), zt),
                       (q[0] + .06 * math.sin(th), q[1] - .06 * math.cos(th), zt - hgt), (q[0], q[1], zt - hgt),
                       rc.choice(["#b9c3c9", "#c9b8a6", "#a8b0a0", "#d0cbc0"]))

    # ---- parking entrances: a guard booth, whole footprint clear of lanes, buildings, borders
    inner = shapely.box(bx.bounds[0] + 1.2, bx.bounds[1] + 1.2, bx.bounds[2] - 1.2, bx.bounds[3] - 1.2)
    for p in D.points.get("parking_entrance", []):
        if p.get("cell") != cell: continue
        x0, y0 = p["x"], p["y"]
        spot = None
        for dist in (1.9, 2.6, 3.3):
            for ang in range(0, 360, 30):
                x = x0 + dist * math.cos(math.radians(ang)); y = y0 + dist * math.sin(math.radians(ang))
                foot = Point(x, y).buffer(1.25)
                if not lane.intersects(foot) and not hs.intersects(foot) and inner.contains(foot):
                    spot = (x, y, ang); break
            if spot: break
        if not spot: continue
        x, y, ang = spot
        z = ground(x, y)
        rot = ang + 90
        m.box("concrete", (x, y, z + 1.15), (1.15, 1.5, 2.3), rot, "#c9c5ba")           # booth
        m.box("flat", (x, y, z + 2.36), (1.35, 1.7, .12), rot, "#8f8d87")               # roof plate
        m.box("glass_shop", (x + .62 * math.cos(math.radians(ang)), y + .62 * math.sin(math.radians(ang)), z + 1.55),
              (.06, .9, .8), rot)                                                        # window to the drive

    # ---- café tables on the pavement outside the ground-floor cafés
    for b in D.in_cell("buildings", cell):
        for p in b.get("pois") or []:
            if not str(p.get("kind", "")).startswith(("amenity=cafe", "amenity=restaurant", "amenity=fast_food", "amenity=bar")): continue
            d = _door(b, p)
            if not d: continue
            pt, n, L = d
            for k, off in ((0, -2.2), (1, 2.2)):
                q = pt + n * 2.6 + np.array([n[1], -n[0]]) * off
                foot = Point(float(q[0]), float(q[1])).buffer(1.15)
                if lane.intersects(foot) or hs.intersects(foot) or not inner.contains(foot): continue
                z = ground(q[0], q[1]) + (.13 if _on(sf, q, ("pavement", "path_paved")) else .0)
                _table(m, q[0], q[1], z, rng(b["id"], "cafe", k))


def _on(sf, q, kinds):
    return any(g is not None and g.contains(Point(q)) for g in (sf.get(k) for k in kinds))


def _table(m, x, y, z, r):
    m.revolve("plastic", [(0, .02), (.05, .02), (.05, .70), (.42, .70), (.42, .74), (0, .74)], (x, y, z), 10, r.choice(["#ddd8cc", "#c8c2b4"]))
    for ang in (r.uniform(0, 360), r.uniform(0, 360)):
        cx = x + .85 * math.cos(math.radians(ang)); cy = y + .85 * math.sin(math.radians(ang))
        m.box("plastic", (cx, cy, z + .23), (.38, .38, .46), ang, r.choice(["#8f9a92", "#a89a86", "#7d8890"]))
        m.box("plastic", (cx + .17 * math.cos(math.radians(ang)), cy + .17 * math.sin(math.radians(ang)), z + .62), (.06, .38, .4), ang)


# ---------------------------------------------------------------- placed props
def place(cell):
    bx = cell_box(cell)
    lane, hs, soft, cellq = _guards(cell, bx)
    q = shapely.box(*bx.bounds).buffer(-3)
    sf = {k: g for k, g in surfaces(cell).items() if g is not None}

    def z_of(x, y):
        g = ground(x, y)
        for k in ("pavement", "path_paved", "steps"):
            if sf.get(k) is not None and sf[k].contains(Point(x, y)): return g + .13
        return g + .06

    r = rng(cell, "props")
    # benches under the courtyard trees, facing the paths
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell and q.contains(Point(p["x"], p["y"]))]
    r.shuffle(trees)
    n = 0
    for p in trees:
        if n >= 8: break
        x, y = p["x"], p["y"]
        bx0 = x + 1.7
        if not _free(bx0, y, lane, hs): continue
        yield "furniture/bench", bx0, y, z_of(bx0, y), r.uniform(0, 360), .95
        n += 1
    # bins at the shop-front corners of the big slabs
    for bid in ("w166219310", "w166219304", "w166219149"):
        b = D.by_id.get(bid)
        if not b: continue
        ring = b["ring"]
        for i in (0, 2):
            a = np.array(ring[i][:2], float); c = np.array(ring[(i + 1) % len(ring)][:2], float)
            u = (c - a) / (np.linalg.norm(c - a) or 1)
            x, y = a + u * min(3.0, np.linalg.norm(c - a) - 1.0)
            cen = np.array(Polygon(ring).centroid.coords[0])
            nrm = np.array([u[1], -u[0]])
            if np.dot(nrm, a - cen) < 0: nrm = -nrm
            x, y = x + nrm[0] * 1.0, y + nrm[1] * 1.0
            if not _free(x, y, lane, hs): continue
            yield "furniture/bin_steel", x, y, z_of(x, y), r.uniform(0, 360), 1.0
    # bike racks near the ground-floor shops of бл. 60А
    for bid in ("w166219149",):
        b = D.by_id.get(bid)
        if not b: continue
        me = b.main_edge()
        if not me: continue
        ring = b["ring"]; a = np.array(ring[me["i"]][:2], float); c = np.array(ring[(me["i"] + 1) % len(ring)][:2], float)
        q2 = (a + c) / 2
        cen = np.array(Polygon(ring).centroid.coords[0])
        nrm = np.array([c[1] - a[1], a[0] - c[0]]); nrm /= np.linalg.norm(nrm)
        if np.dot(nrm, q2 - cen) < 0: nrm = -nrm
        x, y = q2 + nrm * 2.2
        if not _free(x, y, lane, hs): continue
        yield "furniture/bike_rack", x, y, z_of(x, y), math.degrees(math.atan2(nrm[1], nrm[0])) + 90, 1.0
    # benches in front of НЧ „Светлина - 1940“, looking at the reading room
    b = D.by_id.get("w166213647")
    if b:
        me = b.main_edge()
        if me:
            ring = b["ring"]; a = np.array(ring[me["i"]][:2], float); c2 = np.array(ring[(me["i"] + 1) % len(ring)][:2], float)
            cen = np.array(Polygon(ring).centroid.coords[0])
            nrm = np.array([c2[1] - a[1], a[0] - c2[0]]); nrm /= np.linalg.norm(nrm)
            if np.dot(nrm, (a + c2) / 2 - cen) < 0: nrm = -nrm
            for t in (.30, .50, .70):
                qx, qy = a + (c2 - a) * t + nrm * 3.0
                if _free(qx, qy, lane, hs):
                    yield "furniture/bench_iron", qx, qy, z_of(qx, qy), math.degrees(math.atan2(-nrm[1], -nrm[0])), 1.0