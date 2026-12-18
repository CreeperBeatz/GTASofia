"""c-9_13: blk 29 (134 m bent slab), blk 31, blk 39А tower, the supermarket row and the
clinic. The terrain module mottles the yards and the furniture module works from D.points;
this adds what nothing else builds: slab paths from the staircase doors of blk 29/31 to
the pavement, the underground-parking gate (curbs, barrier post, raised striped arm) at
the mapped entrance, benches under the mapped trees, bins by the doors, bike rack at the
supermarket. The mapped playground area is equipped by the shared areas module."""
import math
from ks import D, ground, rng, surfaces, cell_box
from shapely.geometry import Point, Polygon

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_PATH_DZ = .085          # above the yard patches (soil .045, paving .055, grass .06), below pavement .13


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and g.covers(pt): return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and g.covers(pt): return k
    return None


def _z(sf, x, y, d=.06):
    c = _cls(sf, x, y)
    return float(ground(x, y)) + {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02}.get(c, d)


def _geoms(g):
    return list(getattr(g, "geoms", [g])) if g is not None else []


def _nearest(geoms, x, y):
    """geoms: list of (name, geom); nearest point on any + distance + its name"""
    pt, best, bd, bn = Point(x, y), None, 1e18, None
    for nm, g in geoms:
        if g.is_empty: continue
        if g.geom_type.endswith("Polygon"): g = g.boundary     # project/interpolate need lineal parts
        if g.is_empty: continue
        q = g.interpolate(g.project(pt))
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd: bd, best, bn = d, (q.x, q.y), nm
    return best, math.sqrt(bd) if best else 1e9, bn


def _strip(ax, ay, bx, by, w, box):
    dx, dy = bx - ax, by - ay
    L = math.hypot(dx, dy)
    if L < 1e-6: return None
    ux, uy = dx / L, dy / L
    px, py = -uy, ux
    h = w / 2
    poly = Polygon([(ax + px * h, ay + py * h), (bx + px * h, by + py * h),
                    (bx - px * h, by - py * h), (ax - px * h, ay - py * h)])
    poly = poly.intersection(box)
    return None if poly.is_empty else poly


def _ent(b, en):
    """world xy of a mapped entrance + outward normal (ring is CCW)"""
    R = b.ring
    i = en["edge"] % len(R)
    p, q = R[i], R[(i + 1) % len(R)]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    return p[0] + ux * en["at"], p[1] + uy * en["at"], uy, -ux


def _door_edge(b):
    """longest south-facing wall edge of a building: (mid, tangent, outward normal)"""
    R = b.ring
    n, best = len(R), None
    for i in range(n):
        p, q = R[i], R[(i + 1) % n]
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy)
        if L < 5: continue
        ux, uy = dx / L, dy / L
        nx, ny = uy, -ux                                   # outward normal, ring is CCW
        if ny < -.7 and (best is None or L > best[0]):
            best = (L, (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, ux, uy, nx, ny)
    if best is None: return None
    _, mx, my, ux, uy, nx, ny = best
    return mx, my, ux, uy, nx, ny


def _free(blds, geom):
    return not any(g.intersects(geom) for g in blds)


def _gate(m, x, y, sf, box):
    """underground parking mouth: two low curbs flanking a 4 m opening, barrier post
    with a raised red/white arm. The axis u runs from the street edge into the yard,
    perpendicular to the carriageway edge at the mapped point."""
    u = None
    for g in _geoms(sf.get("carriageway")):
        if g.is_empty or g.distance(Point(x, y)) > .5: continue
        lb = g.boundary                                          # project/interpolate are lineal-only
        t = lb.project(Point(x, y))
        a, b = lb.interpolate(max(0, t - .15)), lb.interpolate(t + .15)
        dx, dy = b.x - a.x, b.y - a.y
        L = math.hypot(dx, dy)
        if L < 1e-6: continue
        nx, ny = dy / L, -dx / L
        if g.covers(Point(x + nx * .6, y + ny * .6)): nx, ny = -nx, -ny   # away from the road
        u = (nx, ny)
        break
    if u is None: return
    ux, uy = u
    px, py = -uy, ux
    gx, gy = x + ux * 1.7, y + uy * 1.7                    # keep the whole mouth in the yard
    for s in (1, -1):
        cx, cy = gx + px * 2.2 * s, gy + py * 2.2 * s
        if _cls(sf, cx, cy) in _BLOCK or not box.contains(Point(cx, cy)): continue
        ring = [(cx - ux * 1.5 - px * .15, cy - uy * 1.5 - py * .15),
                (cx + ux * 1.5 - px * .15, cy + uy * 1.5 - py * .15),
                (cx + ux * 1.5 + px * .15, cy + uy * 1.5 + py * .15),
                (cx - ux * 1.5 + px * .15, cy - uy * 1.5 + py * .15)]
        m.prism("concrete", ring, float(ground(cx, cy)) - .1, float(ground(cx, cy)) + .42, color="#b8b4ac")
    bx, by = gx + px * 2.7, gy + py * 2.7
    if _cls(sf, bx, by) in _BLOCK or not box.contains(Point(bx, by)): return
    bz = float(ground(bx, by))
    m.box("concrete", (bx, by, bz + .5), (.26, .26, 1.0), color="#b8b4ac")
    a, seg = math.radians(62), .62                         # raised arm, 6 striped segments
    ca, sa = math.cos(a), math.sin(a)
    for i in range(6):
        t0, t1 = i * seg, (i + 1) * seg
        h0, h1 = t0 * ca, t1 * ca
        z0, z1 = bz + 1.0 + t0 * sa, bz + 1.0 + t1 * sa
        col = "#d8d3c8" if i % 2 == 0 else "#b04a4a"
        for off in (.04, -.04):
            ox, oy = ux * off, uy * off
            m.quad("metal", (bx - px * h0 + ox, by - py * h0 + oy, z0),
                   (bx - px * h1 + ox, by - py * h1 + oy, z1),
                   (bx - px * h1 - ox, by - py * h1 - oy, z1),
                   (bx - px * h0 - ox, by - py * h0 - oy, z0), col)


def build(cell, m, lod):
    if lod: return                                               # lod 1+: nothing, budget is for props
    sf = surfaces(cell)
    box = cell_box(cell)
    blds = [Polygon(b.ring) for b in D.in_cell("buildings", cell)]

    # --- slab paths: every staircase door of blk 29 / blk 31 to the nearest pavement
    paths = [("path_paved", g) for g in _geoms(sf.get("path_paved"))] + \
            [("path_unpaved", g) for g in _geoms(sf.get("path_unpaved"))] + \
            [("pavement", g) for g in _geoms(sf.get("pavement"))]
    for b in D.in_cell("buildings", cell):
        if b.get("kind") != "apartments": continue
        for en in (b.entrances or []):
            x, y, nx, ny = _ent(b, en)
            tgt, d, tn = _nearest(paths, x + nx * 1.0, y + ny * 1.0)
            if tgt is None or not (5.0 < d < 55.0): continue
            if tn not in ("pavement", "path_paved", "path_unpaved"): continue
            poly = _strip(x, y, tgt[0], tgt[1], 1.6, box)
            if poly is None: continue
            for g in blds: poly = poly.difference(g)          # doors sit in recessed porches
            for part in _geoms(poly):
                if part.area > 2.5:
                    m.drape("paving_slab", part, _PATH_DZ, 2, "#c9c4b8")

    # --- underground parking mouth at the mapped entrance
    pe = next((p for p in D.points.get("parking_entrance", []) if p.get("cell") == cell), None)
    if pe:
        x, y = pe["x"], pe["y"]
        if _cls(sf, x, y) not in _BLOCK:
            _gate(m, x, y, sf, box)


def place(cell):
    sf = surfaces(cell)
    box = cell_box(cell)
    paths = [("pavement", g) for g in _geoms(sf.get("pavement"))] + \
            [("path_paved", g) for g in _geoms(sf.get("path_paved"))] + \
            [("path_unpaved", g) for g in _geoms(sf.get("path_unpaved"))]

    # --- benches under some of the mapped trees, facing the nearest path
    n = 0
    for t in D.points.get("tree", []):
        if t.get("cell") != cell or n >= 6: continue
        x, y = t["x"], t["y"]
        rr = rng(x, y, "benchspot")
        if rr.random() > .3: continue
        a = rr.uniform(0, 2 * math.pi)
        bx, by = x + 2.4 * math.cos(a), y + 2.4 * math.sin(a)
        if not (box.bounds[0] < bx < box.bounds[2] and box.bounds[1] < by < box.bounds[3]): continue
        if _cls(sf, bx, by) not in ("yard", "grass", "path_unpaved"): continue
        tgt, d, _ = _nearest(paths, bx, by)
        rot = math.degrees(math.atan2(tgt[1] - by, tgt[0] - bx)) if tgt and d < 40 else rr.uniform(0, 360)
        yield "furniture/bench_iron", bx, by, _z(sf, bx, by), rot + rr.uniform(-6, 6), .95
        n += 1

    # --- bins beside the staircase doors of blk 29 / blk 31
    for b in D.in_cell("buildings", cell):
        if b.get("kind") != "apartments": continue
        for en in (b.entrances or [])[:2]:
            x, y, nx, ny = _ent(b, en)
            bx, by = x + nx * 1.6 + ny * 2.2, y + ny * 1.6 - nx * 2.2
            if _cls(sf, bx, by) in _BLOCK or not box.contains(Point(bx, by)): continue
            yield "furniture/bin_steel", bx, by, _z(sf, bx, by), rng(bx, by, "bin").uniform(0, 360), 1.0

    # --- bike rack on the pavement in front of the supermarket
    rl = next((b for b in D.in_cell("buildings", cell) if b["id"] == "w167324428"), None)
    de = _door_edge(rl) if rl else None
    if de:
        mx, my, ux, uy, nx, ny = de
        blds = [Polygon(b.ring) for b in D.in_cell("buildings", cell)]
        bx, by = mx + ux * 3.0 + nx * 2.0, my + uy * 3.0 + ny * 2.0
        if _cls(sf, bx, by) not in _BLOCK and _free(blds, Polygon([(bx - .7, by - .5), (bx + .7, by - .5), (bx + .7, by + .5), (bx - .7, by + .5)])):
            yield "furniture/bike_rack", bx, by, _z(sf, bx, by), math.degrees(math.atan2(uy, ux)), 1.0