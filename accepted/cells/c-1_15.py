"""c-1_15 - villa quarter at the south-west foot of Vitosha (Fakulteta): winding asphalt
streets (305-та, 310А), small houses behind low fences and gardens, a wood on the
south-west. The shared modules know the lots and the roads; this file adds what only a
neighbourhood knows: worn dirt paths from the gate to every front door, gravel drives
to the roadside garages, a line of street lamps the map data does not carry, a bench
or two at the junctions and the corner where the waste containers stand."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R
from ks.classify import arch

CELL = "c-1_15"

# class -> how high the shared ground module lays it above the terrain
_DZ = {"yard": .06, "grass": .06, "bare": .0, "wood": .06, "path_unpaved": .02,
       "pavement": .13, "path_paved": .13, "carriageway": .0, "parking": .0}
_OKSIDE = ("pavement", "path_paved", "yard", "grass", "path_unpaved", "bare")


def _cell_roads():
    """Road lines that serve this cell (own + neighbours' pieces that enter the box)."""
    bx = cell_box(CELL)
    out = []
    for r in D.in_cell("roads", CELL) + [r for c in ("c-0_15", "c-2_15", "c-1_14", "c-1_16")
                                          for r in D.in_cell("roads", c)]:
        if r["kind"] in ("footway", "steps", "rail_tram", "rail_subway"): continue
        ln = LineString([p[:2] for p in r["pts"]])
        if ln.intersects(bx): out.append((r, ln))
    return out


def _cls(sf, x, y):
    for k in ("carriageway", "pavement", "path_paved", "path_unpaved", "parking", "building",
              "yard", "grass", "wood", "water", "bare", "flowerbed", "playground", "pitch"):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)): return k
    return None


def _fence_lines(cell, sf):
    """The garden fences the barriers module will raise along pavement-side yard edges,
    so our worn paths stop at the gate instead of running through a wall."""
    yards, pav = sf.get("yard"), sf.get("pavement")
    if yards is None or pav is None: return None
    houses = [b for b in D.in_cell("buildings", cell) if arch(b) == "house"]
    hp = [Polygon(b.ring) for b in houses]
    pb = pav.buffer(0.9)
    segs = []
    polys = list(yards.geoms) if yards.geom_type.startswith("Multi") else [yards]
    for y in polys:
        if y.geom_type != "Polygon" or y.area < 60: continue
        if not any(y.distance(h) < 14 for h in hp): continue
        bds = y.boundary
        for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
            if bl.geom_type != "LineString": continue
            cs = list(bl.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                if LineString([p, q]).intersection(pb).length > 1.0: segs.append((p, q))
    if not segs: return None
    g = unary_union([LineString(s) for s in segs])
    shapely.prepare(g)
    return g


def _trim(pts, fence, back=.6):
    """Cut the polyline where it would meet a fence, a little before the meeting."""
    if fence is None: return pts
    ln = LineString(pts)
    hit = ln.intersection(fence.buffer(.15))
    if hit.is_empty: return pts
    ts = []
    for q in getattr(hit, "geoms", [hit]):
        if q.is_empty: continue
        ts += [ln.project(c) for c in ([q.centroid] if q.geom_type == "Point" else
                                       [q.interpolate(f) for f in np.linspace(0, 1, 5)])]
    if not ts: return pts
    t = max(0.0, min(ts) - back)
    if t < 1.0: return []
    out = [ln.interpolate(u).coords[0] for u in np.linspace(0, t, max(2, int(t / 2) + 2))]
    return out


def _strip(m, sf, pts, width, dz, mat="gravel", color=None, jitter=None):
    """A worn strip along pts: only where the ground is soft (yard, grass, bare), laid just
    above that surface so nothing floats and nothing z-fights."""
    ln = LineString(pts)
    strip = ln.buffer(width / 2, cap_style=2, join_style=1)
    for k in ("yard", "grass", "bare", "path_unpaved"):
        g = sf.get(k)
        if g is None: continue
        piece = strip.intersection(g)
        if piece.is_empty or (hasattr(piece, "area") and piece.area < .3): continue
        m.drape(mat, piece, _DZ.get(k, .06) + dz, step=2.0, color=color)


def build(cell, m, lod):
    if lod > 1: return
    sf = surfaces(cell)
    bx = cell_box(CELL)
    roads = _cell_roads()
    fence = _fence_lines(cell, sf)

    # ---- worn paths from every front door towards the street -------------------------
    r = rng(CELL, "paths")
    for b in D.in_cell("buildings", cell):
        if arch(b) != "house": continue
        rd = min((e.get("road_dist", 99) for e in b["edges"]), default=99)
        if not (2.5 < rd < 17): continue
        e = b.main_edge()
        if not e: continue
        p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy) or 1.0
        nx, ny = dy / L, -dx / L                      # wall faces outwards (CCW ring)
        # towards the nearest road
        best = None
        for _r, ln in roads:
            t = ln.project(Point(mx + nx * 2, my + ny * 2))
            d = ln.distance(Point(mx + nx * 2, my + ny * 2))
            if best is None or d < best[0]: best = (d, ln, _r, t)
        if best is None: continue
        d0, ln, _r, t = best
        if d0 > 26: continue
        T = ln.interpolate(t)
        # a gate point on the road side, then a gently crooked walk across the yard
        vx, vy = T.x - mx, T.y - my
        vl = math.hypot(vx, vy) or 1.0
        vx, vy = vx / vl, vy / vl
        back = max(1.0, vl - (_r.get("width") or 6) / 2 - .8)
        g0 = (mx + vx * back, my + vy * back)
        n = 3
        pts = [(mx + nx * .3, my + ny * .3)]
        for i in range(1, n):
            f = i / n
            w = r.uniform(-.9, .9) * math.sin(math.pi * f)
            pts.append((mx + (g0[0] - mx) * f - vy * w, my + (g0[1] - my) * f + vx * w))
        pts.append(g0)
        pts = [c for c in pts if bx.contains(Point(*c))]
        pts = _trim(pts, fence)
        if len(pts) < 2: continue
        _strip(m, sf, pts, r.uniform(.9, 1.3), .02,
               mat=r.choice(["gravel", "soil", "gravel"]), color=r.choice([None, None, "#b9b3a6"]))

    # ---- gravel drives to the roadside garages ---------------------------------------
    for b in D.in_cell("buildings", cell):
        if arch(b) != "utility": continue
        rd = min((e.get("road_dist", 99) for e in b["edges"]), default=99)
        if rd > 12 or b["area"] < 14: continue
        cx, cy = b["centre"]
        best = None
        for _r, ln in roads:
            d = ln.distance(Point(cx, cy))
            if best is None or d < best[0]: best = (d, ln)
        if best is None: continue
        d0, ln = best
        if d0 > 22: continue
        T = ln.interpolate(ln.project(Point(cx, cy)))
        vx, vy = T.x - cx, T.y - cy
        vl = math.hypot(vx, vy) or 1.0
        back = max(.5, vl - (_r.get("width") or 6) / 2 - 1.2)
        g0 = (cx + vx / vl * back, cy + vy / vl * back)
        pts = _trim([(cx, cy), g0], fence, back=.4)
        if len(pts) < 2: continue
        _strip(m, sf, pts, 2.4, .02, mat="gravel")


def place(cell):
    sf = surfaces(cell)
    bx = cell_box(cell)
    roads = _cell_roads()

    # ---- street lamps: every ~30 m along the asphalt, on the verge -------------------
    r = rng(CELL, "lamps")
    for _r, ln in roads:
        L = ln.length
        if L < 20: continue
        s = r.uniform(10, 22)
        while s < L - 6:
            p = ln.interpolate(s)
            a = ln.interpolate(max(0, s - 1)).coords[0]; b = ln.interpolate(min(L, s + 1)).coords[0]
            ux, uy = b[0] - a[0], b[1] - a[1]
            ul = math.hypot(ux, uy) or 1.0
            ux, uy = ux / ul, uy / ul
            rx, ry = uy, -ux
            half = (_r.get("width") or 6) / 2
            spot = None
            for sgn in (1, -1):
                for off in np.arange(half + .8, half + 4.5, .5):
                    x, y = p.x + rx * sgn * off, p.y + ry * sgn * off
                    if not bx.contains(Point(x, y)): break
                    c = _cls(sf, x, y)
                    if c in _OKSIDE: spot = (x, y, c); break
                    if c in ("carriageway", "building", "water"): break
                if spot: break
            if spot is not None:
                x, y, c = spot
                near_junction = any(ln2.distance(Point(x, y)) < 5 for _r2, ln2 in roads if ln2 is not ln)
                if not near_junction:
                    z = ground(x, y) + _DZ.get(c, .06)
                    rot = math.degrees(math.atan2(p.y - y, p.x - x))
                    yield ("lights/lamp_conc" if r.random() < .5 else "lights/lamp_steel"), \
                          x, y, z, rot, r.uniform(.95, 1.05)
            s += r.uniform(26, 34)

    # ---- benches at the two junction corners and the bend, facing the road -----------
    for (x0, y0) in ((-1928.5, 1559.0), (-1855.5, 1531.0), (-1818.5, 1502.0)):
        best = None
        for _r, ln in roads:
            d = ln.distance(Point(x0, y0))
            if best is None or d < best[0]: best = (d, ln, _r)
        if best is None or best[0] > 12: continue
        d0, ln, _r = best
        t = ln.project(Point(x0, y0)); T = ln.interpolate(t)
        vx, vy = x0 - T.x, y0 - T.y
        vl = math.hypot(vx, vy) or 1.0
        x, y = T.x + vx / vl * (_r.get("width", 6) / 2 + 1.0), T.y + vy / vl * (_r.get("width", 6) / 2 + 1.0)
        c = _cls(sf, x, y)
        if c not in ("pavement", "path_paved", "yard", "grass"): continue
        if R.in_lane(x, y, .3): continue
        rot = math.degrees(math.atan2(T.y - y, T.x - x))
        yield "furniture/bench", x, y, ground(x, y) + _DZ.get(c, .06), rot, 1.0

    # ---- the waste-container corner by the 310А bend ----------------------------------
    for (x0, y0, n) in ((-1849.0, 1531.5, 2), (-1922.0, 1487.0, 2)):
        best = None
        for _r, ln in roads:
            d = ln.distance(Point(x0, y0))
            if best is None or d < best[0]: best = (d, ln, _r)
        d0, ln, _r = best
        t = ln.project(Point(x0, y0)); T = ln.interpolate(t)
        a = ln.interpolate(max(0, t - 1)).coords[0]; b2 = ln.interpolate(min(ln.length, t + 1)).coords[0]
        ang = math.degrees(math.atan2(b2[1] - a[1], b2[0] - a[0]))
        vx, vy = x0 - T.x, y0 - T.y
        vl = math.hypot(vx, vy) or 1.0
        x, y = T.x + vx / vl * (_r.get("width", 4) / 2 + 1.6), T.y + vy / vl * (_r.get("width", 4) / 2 + 1.6)
        if R.in_lane(x, y, .4):
            q = R.push_out(x, y, .7)
            if q is None or math.dist(q, (x, y)) > 4: continue
            x, y = q
        c = _cls(sf, x, y)
        if c not in _OKSIDE: continue
        z = ground(x, y) + _DZ.get(c, .06)
        rr = rng(CELL, "waste", x0)
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        for i in range(n):
            xx, yy = x + ca * 1.7 * i, y + sa * 1.7 * i
            if R.in_lane(xx, yy, .4) or not bx.contains(Point(xx, yy)): continue
            yield ("furniture/container_green" if rr.random() < .2 else "furniture/container"), \
                  xx, yy, ground(xx, yy) + _DZ.get(_cls(sf, xx, yy) or c, .06), ang + rr.uniform(-5, 5), 1.0
        for _ in range(rr.randint(1, 3)):
            u, v = rr.uniform(-1, 1.5 * n), rr.choice((-1, 1)) * rr.uniform(.8, 1.3)
            xx, yy = x + ca * u - sa * v, y + sa * u + ca * v
            if R.in_lane(xx, yy, .3) or not bx.contains(Point(xx, yy)): continue
            if _cls(sf, xx, yy) not in _OKSIDE: continue
            yield "furniture/trashbag", xx, yy, ground(xx, yy) + _DZ.get(_cls(sf, xx, yy), .06), \
                  rr.uniform(0, 360), rr.uniform(.8, 1.15)