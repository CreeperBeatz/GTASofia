"""c44_-24 - Sofia Park (София парк), streets Бяла река and Зефир.

A villa quarter on the slope: 1-3 floor houses on deep plots, garages and sheds
behind, mature trees everywhere. What the generic modules leave empty is filled
here: the worn concrete paths people actually walk from the pavement to the
front door, gravel/concrete drives to the garages, clothes lines and small
fenced vegetable patches in the back yards, the paved terrace of the private
swimming pool, and the sheet-metal hoarding of the "Гаритидж парк" construction
site that eats the north of the cell.

Nothing stands in a traffic lane (R.in_lane / R.push_out), nothing floats
(heights from ground()), everything is clipped to the cell box.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, cell_box, surfaces
from ks import roads as R

PAV = ("#a5a199", "#9b968c", "#ada89e", "#a09a90")      # worn concrete slabs
SHEET = ("#7d8288", "#8a6a52", "#6f7a80", "#7d6b55")     # hoarding sheets, dusty
FABRIC = ("#c8c2b4", "#a8b0b8", "#b06050", "#8f9a8c", "#d6cfae")
CONC = "#b2aea5"


def _box(cell):
    b = cell_box(cell)
    x0, y0, x1, y1 = b.bounds
    return sbox(x0 + .3, y0 + .3, x1 - .3, y1 - .3)


def _lines(g):
    """Every LineString inside a (possibly multi) geometry."""
    if g.is_empty:
        return
    if g.geom_type == "LineString":
        yield g
    elif hasattr(g, "geoms"):
        for s in g.geoms:
            yield from _lines(s)


def _path(cell, m, b, polys, SF, lod):
    """One worn path / drive: from the pavement edge to the road-facing wall."""
    edges = [e for e in (b.edges or []) if e.get("road") and e.get("road_dist", 99) < 32]
    if not edges:
        return
    r = rng(b.id, "path")
    e = min(edges, key=lambda q: q["road_dist"])
    i = e["i"]
    p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
    mid = ((p[0] + q[0]) / 2 + e["normal"][0] * .5, (p[1] + q[1]) / 2 + e["normal"][1] * .5)
    walk = SF.get("pavement")
    extra = SF.get("path_paved")
    if extra is not None:
        walk = extra if walk is None else unary_union([walk, extra])
    if walk is None or walk.is_empty:
        return
    geoms = walk.geoms if hasattr(walk, "geoms") else [walk]
    g = min(geoms, key=lambda q: q.distance(Point(mid)))
    d = g.distance(Point(mid))
    if d < 2.5 or d > 34:
        return
    bd = g.boundary
    pr = bd.interpolate(bd.project(Point(mid)))
    ux, uy = mid[0] - pr.x, mid[1] - pr.y
    L = math.hypot(ux, uy) or 1
    ux, uy = ux / L, uy / L
    st = (pr.x + ux * .4, pr.y + uy * .4)                 # start inside the pavement seam
    st = R.push_out(st[0], st[1], .4) or st
    w = (3.0 if b.kind in ("garage", "garages", "shed") else 1.1 + r.random() * .5)
    side = (-uy, ux)
    j = r.uniform(-1.2, 1.2)
    mpt = ((mid[0] + st[0]) / 2 + side[0] * j, (mid[1] + st[1]) / 2 + side[1] * j)
    line = LineString([st, mpt, mid])
    poly = line.buffer(w / 2, cap_style=2).intersection(_box(cell))
    if poly.is_empty or poly.area < 1.0:
        return
    for other, pg in polys:
        if other is not b and pg.intersects(poly):
            return                                    # path through a neighbour: not a real path
    if b.kind in ("garage", "garages", "shed") or (b.kind == "utility"):
        if r.random() < .45:
            m.drape("paving", poly, dz=.15, step=2, color=r.choice(PAV))
        else:
            m.drape("gravel", poly, dz=.15, step=2)
    else:
        m.drape("paving", poly, dz=.15, step=2, color=r.choice(PAV))
    return line


def build(cell, m, lod):
    box = _box(cell)
    SF = surfaces(cell)
    blds = [b for b in D.buildings if b.cell == cell]
    polys = [(b, Polygon(b.ring)) for b in blds]
    if lod >= 1:
        return                                                # lod1: nothing, budget is tiny

    # ---- paths and drives: the thing a person who lives here would recognise
    for b in blds:
        if b.kind in ("garage", "garages", "shed", "house", "yes"):
            _path(cell, m, b, polys, SF, lod)

    # ---- clothes lines and vegetable patches behind the houses
    houses = [b for b in blds if b.kind in ("house", "yes") and b.levels <= 3]
    for b in houses:
        r = rng(b.id, "line")
        if r.random() < .45:
            continue
        c = Point(b.centre)
        near = min((LineString(x["pts"]) for x in D.roads if x["kind"] in ("residential", "service")),
                   key=lambda g: g.distance(c), default=None)
        if near is None:
            continue
        pr = near.interpolate(near.project(c))
        away = (c.x - pr.x, c.y - pr.y)
        L = math.hypot(*away) or 1
        away = (away[0] / L, away[1] / L)
        depth = math.sqrt(b.area)
        px = c.x + away[0] * (depth * .5 + 3.5 + r.random() * 3.5)
        py = c.y + away[1] * (depth * .5 + 3.5 + r.random() * 3.5)
        px, py = round(px, 1), round(py, 1)
        if R.in_lane(px, py, .8) or not box.contains(Point(px, py)):
            continue
        if any(pg.contains(Point(px, py)) for ob, pg in polys if ob is not b):
            continue
        _clothes_line(m, px, py, away, r)
        if r.random() < .30:
            _veg_patch(m, px + away[0] * 4.5, py + away[1] * 4.5, away, r, box, polys, b)

    # ---- the pool: paved terrace ring around it (water itself is the areas module)
    for a in D.in_cell("areas", cell):
        ring = a.get("pts") or a.get("ring") or []
        if a.get("kind") == "leisure=swimming_pool" and len(ring) > 2:
            pool = Polygon(ring)
            m.drape("paving", pool.buffer(1.3).difference(pool), dz=.15, step=2, color="#b3aea4")

    # ---- hoarding of the construction site north of the streets
    for a in D.in_cell("areas", cell):
        ring = a.get("pts") or a.get("ring") or []
        if (a.get("kind") == "landuse=construction" or (a.get("tags") or {}).get("landuse") == "construction") and len(ring) > 2:
            for g in _lines(Polygon(ring).boundary):
                for s in _lines(g.intersection(box)):
                    if s.length > 2:
                        _hoarding(m, s)


def _clothes_line(m, x, y, away, r):
    v = (-away[1], away[0])
    pts = []
    for s in (-2.4, 0.0, 2.4):
        px, py = x + v[0] * s, y + v[1] * s
        z = ground(px, py)
        pts.append((px, py, z))
        m.tube("metal_dark", [(px, py, z - .25), (px, py, z + 2.15)], .035, 5, "#666c72")
    m.tube("metal_dark", [(px, py, z + 2.1) for px, py, z in pts], .012, 4, "#666c72")
    if r.random() < .75:                                # something hanging on the line
        i = r.randint(0, 1)
        a, b2 = pts[i], pts[i + 1]
        zt = a[2] + 2.05
        h = r.uniform(.9, 1.3)
        col = r.choice(FABRIC)
        m.quad("fabric", (a[0], a[1], zt), (b2[0], b2[1], zt),
               (b2[0], b2[1], zt - h), (a[0], a[1], zt - h), color=col)
        m.quad("fabric", (b2[0], b2[1], zt), (a[0], a[1], zt),
               (a[0], a[1], zt - h), (b2[0], b2[1], zt - h), color=col)


def _veg_patch(m, x, y, away, r, box, polys, b):
    v = (-away[1], away[0])
    hu, hv = 2.6, 1.8                                  # half sizes of the bed
    ring = [(x + away[0] * a + v[0] * c, y + away[1] * a + v[1] * c)
            for a, c in ((-hu, -hv), (hu, -hv), (hu, hv), (-hu, hv))]
    poly = Polygon(ring)
    if any(pg.intersects(poly) for ob, pg in polys if ob is not b) or not box.contains(poly):
        return
    m.drape("soil", poly, dz=.12, step=2)
    per = list(poly.exterior.coords)
    for i in range(len(per) - 1):
        (x0, y0), (x1, y1) = per[i], per[i + 1]
        n = max(1, int(math.dist((x0, y0), (x1, y1)) / 1.6))
        for k in range(n):
            px, py = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
            z = ground(px, py)
            m.tube("wood", [(px, py, z - .2), (px, py, z + 1.0)], .04, 5, "#8b765e")
        zs = [ground(x0, y0), ground(x1, y1)]
        for zz in (.35, .65, .95):
            m.tube("metal_dark", [(x0, y0, zs[0] + zz), (x1, y1, zs[1] + zz)], .012, 4, "#666c72")


def _hoarding(m, g):
    n = max(1, int(g.length / 3.0))
    pts = [g.interpolate(s * g.length / n) for s in range(n)]
    cols = SHEET
    for i, p in enumerate(pts):
        z = ground(p.x, p.y)
        m.tube("concrete", [(p.x, p.y, z - .3), (p.x, p.y, z + 2.0)], .07, 6, CONC)
        q = pts[(i + 1) % len(pts)] if i + 1 < len(pts) else None
        if q is None:
            continue
        z0, z1 = ground(p.x, p.y), ground(q.x, q.y)
        m.quad("metal_dark", (p.x, p.y, z0 - .15), (q.x, q.y, z1 - .15),
               (q.x, q.y, z1 + 1.9), (p.x, p.y, z0 + 1.9), color=cols[i % len(cols)])
        m.quad("metal_dark", (q.x, q.y, z1 - .15), (p.x, p.y, z0 - .15),   # back face
               (p.x, p.y, z0 + 1.9), (q.x, q.y, z1 + 1.9), color=cols[i % len(cols)])
        m.tube("metal", [(p.x, p.y, z0 + 1.95), (q.x, q.y, z1 + 1.95)], .03, 4, "#8a8f94")


def place(cell):
    # pool terrace: two benches and a bin, the way a private pool yard looks
    yield "furniture/bench", 7093.5, -6327.5, ground(7093.5, -6327.5) + .15, 45.0, 1.0
    yield "furniture/bench", 7094.0, -6335.0, ground(7094.0, -6335.0) + .15, 135.0, 1.0
    yield "furniture/bin_steel", 7096.5, -6324.0, ground(7096.5, -6324.0) + .15, 30.0, 1.0