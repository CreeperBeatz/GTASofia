"""c-10_13: blk 23/25/27/28 (ЕПЖС БС-69, 1986-88), ДГ №84 „Детелина", pitch, two mapped
playground points. The terrain module already mottles the yards; this adds what the data
names but no shared module builds: slab paths from the staircase doors to the pavement,
a gravel pad + play equipment under each mapped playground point, flower beds by the
kindergarten door, benches under the mapped trees, bins by the doors."""
import math
from ks import D, ground, rng, surfaces, cell_box
from shapely.geometry import Point, Polygon

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_PATH_DZ = .085          # above the yard patches (soil .045, paving .055, grass .06) and below pavement .13
FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b", "#a83a5a", "#c2b04a"]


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


def _clump(m, x, y, z, w, h, color):
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot)
        dx, dy = ca * w / 2, sa * w / 2
        for sgn in (1, -1):                                  # double sided
            m.quad("plastic", (x - dx, y - dy * sgn, z), (x + dx, y + dy * sgn, z),
                   (x + dx, y + dy * sgn, z + h), (x - dx, y - dy * sgn, z + h), color)


def _flowerbed(m, cx, cy, rx, ry, r, box, blds):
    """one oval bed: soil, low kerb, flower clumps"""
    ring = [(cx + rx * math.cos(a), cy + ry * math.sin(a)) for a in [i * math.pi / 8 for i in range(16)]]
    g = Polygon(ring).intersection(box)
    if g.is_empty or g.area < 2: return
    if not _free(blds, g): return
    m.drape("soil", g, .08, 2)
    m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, .12), (-.05, .12)], list(g.exterior.coords),
            closed=True, z=lambda xs, ys: ground(xs, ys), caps=False)
    inner = g.buffer(-.25)
    x0, y0, x1, y1 = inner.bounds
    for _ in range(int(g.area * 1.2)):
        cx2, cy2 = r.uniform(x0, x1), r.uniform(y0, y1)
        if not inner.contains(Point(cx2, cy2)): continue
        _clump(m, cx2, cy2, float(ground(cx2, cy2)) + .08, r.uniform(.4, .7), r.uniform(.2, .38), r.choice(FLOWERS))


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


def build(cell, m, lod):
    if lod: return                                               # lod 1+: nothing, budget is for props
    sf = surfaces(cell)
    box = cell_box(cell)
    r = rng(cell, "cell1013")
    blds = [Polygon(b.ring) for b in D.in_cell("buildings", cell)]

    # --- slab paths: every staircase door of the four blocks to the nearest pavement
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

    # --- gravel pads under the two mapped playground points
    for p in D.points.get("playground", []):
        if p.get("cell") != cell: continue
        x, y = p["x"], p["y"]
        if _cls(sf, x, y) in _BLOCK: continue
        ring = [(x + 4.6 * math.cos(a), y + 4.6 * math.sin(a)) for a in [i * math.pi / 10 for i in range(20)]]
        g = Polygon(ring).intersection(box)
        if not g.is_empty and _free(blds, g): m.drape("gravel", g, _PATH_DZ, 2, "#d4d0c8")

    # --- two flower beds flanking the kindergarten door (longest south wall), bike rack beside
    kb = next((b for b in D.in_cell("buildings", cell) if b.get("kind") == "kindergarten"), None)
    de = _door_edge(kb) if kb else None
    if de:
        mx, my, ux, uy, nx, ny = de
        for s in (-4.0, 4.0):
            _flowerbed(m, mx + ux * s + nx * 2.6, my + uy * s + ny * 2.6, 2.6, 1.5,
                       rng(kb["id"], "bed", s), box, blds)


def place(cell):
    sf = surfaces(cell)
    box = cell_box(cell)
    paths = [("pavement", g) for g in _geoms(sf.get("pavement"))] + \
            [("path_paved", g) for g in _geoms(sf.get("path_paved"))] + \
            [("path_unpaved", g) for g in _geoms(sf.get("path_unpaved"))]

    # --- play equipment around each mapped playground point
    for p in D.points.get("playground", []):
        if p.get("cell") != cell: continue
        x, y = p["x"], p["y"]
        r = rng(x, y, "play")
        items = ["swing", "slide", "spring_rider"]
        a0 = r.uniform(0, 2 * math.pi)
        for i, nm in enumerate(items):
            a = a0 + i * 2.1 + r.uniform(-.3, .3)
            rad = r.uniform(2.0, 3.6)
            px, py = x + rad * math.cos(a), y + rad * math.sin(a)
            if _cls(sf, px, py) in _BLOCK: continue
            yield "furniture/" + nm, px, py, float(ground(px, py)) + .06, r.uniform(0, 360), .9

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

    # --- bins beside the staircase doors, bike rack at the kindergarten
    for b in D.in_cell("buildings", cell):
        if b.get("kind") != "apartments": continue
        for en in (b.entrances or [])[:2]:
            x, y, nx, ny = _ent(b, en)
            bx, by = x + nx * 1.6 + ny * 2.2, y + ny * 1.6 - nx * 2.2
            if _cls(sf, bx, by) in _BLOCK or not box.contains(Point(bx, by)): continue
            yield "furniture/bin_steel", bx, by, _z(sf, bx, by), rng(bx, by, "bin").uniform(0, 360), 1.0
    kb = next((b for b in D.in_cell("buildings", cell) if b.get("kind") == "kindergarten"), None)
    de = _door_edge(kb) if kb else None
    if de:
        mx, my, ux, uy, nx, ny = de
        blds = [Polygon(b.ring) for b in D.in_cell("buildings", cell)]
        bx, by = mx + ux * 7.0 + nx * 2.0, my + uy * 7.0 + ny * 2.0
        if _cls(sf, bx, by) not in _BLOCK and _free(blds, Polygon([(bx - .6, by - .4), (bx + .6, by - .4), (bx + .6, by + .4), (bx - .6, by + .4)])):
            yield "furniture/bike_rack", bx, by, _z(sf, bx, by), math.degrees(math.atan2(uy, ux)), 1.0