"""c27_-9 - Asen Raztsevnikov / Emanuil Popdimitrov / Angel Karalichev: the street side of the blocks.

The generic modules leave the ground between house and pavement, and the yards behind the
big blocks, empty green. Here: worn gravel paths from the house gates to the pavement,
paved aprons and a soil flower bed in front of the shops, low wire fences around the
free-standing villa plots (posts + two rails, gate towards the street), clothes lines
in the gaps between houses, benches and grouped waste containers where people stand.
Everything is draped on ground(x, y); nothing stands in a traffic lane or inside a building.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
from ks import roads as R

HOUSEY = ("detached", "semidetached_house", "house")


def _box(cell):
    """The cell rectangle - everything gets clipped to it so no geometry leaves the cell."""
    return box(*D.cells[cell]["bounds"])
FABRIC = ["#d8d4c6", "#b9c2b0", "#c9a08a", "#8fa3b8", "#d9c9a8"]
TINT_PATH, TINT_SLAB, TINT_GRASS = "#d8d3c8", "#c6c2b8", "#b7ae6d"


def _g(sf, k):
    g = sf.get(k)
    return g if g is not None else shapely.GeometryCollection()


def _blds(cell):
    return [b for b in D.buildings if b.cell == cell]


def _runs(boundary, cut):
    """boundary as point lists, with the parts inside `cut` removed (gates, roads, neighbours)."""
    q = boundary.difference(cut)
    out = []
    for g in getattr(q, "geoms", [q]):
        if g.geom_type == "LineString" and g.length > .4: out.append(list(g.coords))
    return out


def _wire_fence(m, runs, h=1.05, posts=2.4):
    """Low garden fence: metal posts and two rails per bay."""
    for pts in runs:
        L = LineString(pts)
        n = max(1, int(L.length / posts))
        top = []
        for sv in np.linspace(0, L.length, n + 1):
            p = L.interpolate(sv)
            z = ground(p.x, p.y)
            m.box("metal", [p.x, p.y, z + h / 2], [.06, .06, h], rot=0, color="#787d82")
            top.append((p.x, p.y, z))
        for (x0, y0, z0), (x1, y1, z1) in zip(top, top[1:]):
            dx, dy = x1 - x0, y1 - y0
            ln = math.hypot(dx, dy)
            if ln < .2: continue
            a = math.degrees(math.atan2(dy, dx))
            zm = (z0 + z1) / 2
            for v in (h - .06, h * .52):
                m.box("metal", [(x0 + x1) / 2, (y0 + y1) / 2, zm + v - h / 2], [ln, .045, .045], rot=a, color="#82878c")


def _clothesline(m, p, q, h=2.05):
    (x0, y0), (x1, y1) = p, q
    z0, z1 = ground(x0, y0), ground(x1, y1)
    for (x, y, z) in ((x0, y0, z0), (x1, y1, z1)):
        m.box("metal", [x, y, z + h / 2], [.09, .09, h], rot=0, color="#7d8288")
    m.tube("metal", [[x0, y0, z0 + h], [x1, y1, z1 + h]], .012, 4, color="#9a9ea2")
    d = np.array([x1 - x0, y1 - y0], float); ln = float(np.hypot(*d)); d = d / ln
    n = np.array([-d[1], d[0]])
    r = rng("c27_-9", "line")
    for t in np.arange(.12, .95, .16):
        c = np.array([x0, y0]) + d * ln * t
        zt = z0 + (z1 - z0) * t + h - .04
        w = .38 + r.random() * .2
        hang = .95 + r.random() * .35
        col = r.choice(FABRIC)
        p0, p1 = c - n * w, c + n * w
        zz = zt - .12
        m.quad("fabric", [p0[0], p0[1], zz], [p1[0], p1[1], zz], [p1[0] - d[0] * .1, p1[1] - d[1] * .1, zt - hang], [p0[0] - d[0] * .1, p0[1] - d[1] * .1, zt - hang], color=col)


def _worn_paths(cell, m, sf, lod):
    """Gravel stubs from the house door / gate to the pavement - the paths people really take."""
    if lod > 1: return
    pav, car = _g(sf, "pavement"), _g(sf, "carriageway")
    blds = _blds(cell)
    others = unary_union([b.poly() for b in blds])
    r = rng(cell, "path")
    cb = _box(cell)
    n = 0
    for b in blds:
        if n >= 26: break
        if b.kind not in HOUSEY and not (b.kind == "apartments" and (b.levels or 0) <= 2): continue
        cands = [e for e in (b.edges or []) if e.get("road") and (e.get("road_dist") or 99) <= 26]
        if not cands: continue
        e = min(cands, key=lambda e: e["road_dist"])
        i = e["i"]; ring = b.ring
        p0, p1 = np.array(ring[i], float), np.array(ring[(i + 1) % len(ring)], float)
        nrm = np.array(e["normal"], float)
        mid = (p0 + p1) / 2 + nrm * .15
        own = b.poly().buffer(.5)
        t_end = None
        for t in np.arange(1.2, (e["road_dist"] or 26) - 3.0, .6):
            q = mid + nrm * t
            pt = Point(q)
            if pav.contains(pt) or car.contains(pt): break
            if others.difference(own).buffer(.2).contains(pt): break
            t_end = t
        if t_end is None or t_end - 1.2 < 1.6: continue
        g = LineString([mid + nrm * 1.2, mid + nrm * t_end]).buffer(.8 + r.random() * .35, cap_style=2).intersection(cb)
        if g.is_empty: continue
        m.drape("gravel", g, .03, 2, TINT_PATH)
        gate = Point(mid + nrm * 1.0).buffer(1.3).intersection(cb)
        if not gate.is_empty: m.drape("gravel", gate, .03, 2, TINT_PATH)   # the gate step
        n += 1


def _aprons(cell, m, sf, lod):
    """Paved slab in front of the blocks that have shops on the ground floor."""
    if lod > 1: return
    pav, car = _g(sf, "pavement"), _g(sf, "carriageway")
    cb = _box(cell)
    for b in _blds(cell):
        if not b.pois: continue
        cands = [e for e in (b.edges or []) if e.get("road") and (e.get("road_dist") or 99) <= 10 and e["len"] >= 6]
        if not cands: continue
        e = min(cands, key=lambda e: e["road_dist"])
        i = e["i"]; ring = b.ring
        p0, p1 = np.array(ring[i], float), np.array(ring[(i + 1) % len(ring)], float)
        d = (p1 - p0) / np.linalg.norm(p1 - p0); nrm = np.array(e["normal"], float)
        u0, u1 = 1.5, max(3.0, np.linalg.norm(p1 - p0) - 1.5)
        ringp = [p0 + d * u0, p0 + d * u1, p0 + d * u1 + nrm * 3.6, p0 + d * u0 + nrm * 3.6]
        g = Polygon(ringp).difference(pav.buffer(.3)).difference(car).intersection(cb)
        if g.is_empty or g.area < 5: continue
        m.drape("paving_slab", g, .12, 2, TINT_SLAB)
        # flower bed of soil along the outer edge of the apron
        f = Polygon([p0 + d * u0 + nrm * 2.6, p0 + d * u1 + nrm * 2.6, p0 + d * u1 + nrm * 3.5, p0 + d * u0 + nrm * 3.5]).intersection(g)
        if not f.is_empty and f.area > 2:
            m.drape("soil", f, .14, 2, "#6b5a44")


def _near_buildings(cell, pad=10):
    """Every building near this cell (neighbours from other cells included) - the same wall the check uses."""
    nb = shapely.box(*D.cells[cell]["bounds"]).buffer(pad)
    return unary_union([b.poly() for b in D.buildings if b.poly().intersects(nb)])


def _plot_rects(cell, sf, r=None):
    """Rectangles of the free-standing villa plots that get a fenced garden."""
    blds = _blds(cell)
    allb = _near_buildings(cell)
    pav, car = _g(sf, "pavement"), _g(sf, "carriageway")
    r = r or rng(cell, "plot")
    cb = _box(cell)
    lane = R._lane_area(.2)                      # the real traffic lane, wider than the map's road surface
    out = []
    for b in blds:
        if b.kind not in HOUSEY: continue
        poly = b.poly()
        rect = poly.buffer(2.6 + r.random() * 1.2, join_style=2).difference(pav.buffer(.9)).difference(car).difference(lane).intersection(cb)
        if rect.is_empty or rect.geom_type != "Polygon": continue
        if rect.difference(allb.buffer(-.2)).area < rect.area * .55: continue      # too tight between neighbours
        if rect.intersects(allb.difference(poly).buffer(.3)): continue
        out.append((b, poly, rect))
        if len(out) >= 12: break
    return out


def _fenced_plots(cell, m, sf):
    allb = _near_buildings(cell)
    for b, poly, rect in _plot_rects(cell, sf):
        bnd = rect.boundary
        cut = unary_union([allb.difference(poly).buffer(.5), poly.buffer(.5)])   # never through a house wall
        cands = [e for e in (b.edges or []) if e.get("road")]
        if cands:                                     # gate towards the closest road
            e = min(cands, key=lambda e: e["road_dist"])
            i = e["i"]; ring = b.ring
            mid = (np.array(ring[i], float) + np.array(ring[(i + 1) % len(ring)], float)) / 2 + np.array(e["normal"], float) * 3.0
            gate = bnd.interpolate(bnd.project(Point(mid)))
            cut = unary_union([cut, gate.buffer(1.1)])
        runs = [run for run in (r_ for rr in _runs(bnd, cut) for r_ in R.clear(rr, margin=.15)) if len(run) >= 2]
        _wire_fence(m, runs)
        inner = rect.buffer(-.25)
        m.drape("grass", inner, .07, 3, TINT_GRASS)
        bed = inner.buffer(-.6).intersection(poly.buffer(4.5).difference(poly.buffer(1.5)))
        for q in getattr(bed, "geoms", [bed]):
            if q.geom_type == "Polygon" and q.area > 3:
                m.drape("soil", q, .09, 2, "#6f5c46")


def _garden_spots(cell, sf):
    """(x, y) spots inside the fenced plots for shrubs and fruit trees - same rects as build()."""
    out = []
    for b, poly, rect in _plot_rects(cell, sf):
        g = rect.buffer(-.5).difference(poly.buffer(.8))          # the garden ring, not the house
        if g.is_empty: continue
        c = g.representative_point()
        out.append((c.x, c.y))
    return out


def build(cell, m, lod):
    sf = surfaces(cell)
    bld = unary_union([b.poly() for b in _blds(cell)])
    if lod == 0:
        _worn_paths(cell, m, sf, lod)
        _aprons(cell, m, sf, lod)
        _fenced_plots(cell, m, sf)
        # clothes lines in the gaps between houses / behind the panel slab
        for (p, q, h) in (((3613.5, -3313.6), (3623.0, -3314.2), 2.05), ((3735.0, -3252.0), (3744.0, -3251.0), 1.9)):
            mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            if bld.buffer(-.2).contains(Point(*p)) or bld.buffer(-.2).contains(Point(*q)): continue
            if any(R.in_lane(*pt, .4) for pt in (p, mid, q)): continue
            _clothesline(m, p, q, h)
    elif lod == 1:
        _worn_paths(cell, m, sf, lod)
        _aprons(cell, m, sf, lod)


def place(cell):
    sf = surfaces(cell)
    pav = _g(sf, "pavement")
    bx = D.cells[cell]["bounds"]
    bld = unary_union([b.poly() for b in _blds(cell)])
    nb = shapely.box(*bx).buffer(30)
    hs = unary_union([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(nb)])   # the same wall check_details uses
    r = rng(cell, "place")

    def ok(x, y):
        return bx[0] + 1 < x < bx[2] - 1 and bx[1] + 1 < y < bx[3] - 1 and not R.in_lane(x, y, .35) and not bld.buffer(-.3).contains(Point(x, y)) and not hs.contains(Point(x, y))

    def z(x, y):
        return ground(x, y) + (.13 if pav.contains(Point(x, y)) else 0.0)

    # benches under the big street trees
    n = 0
    for p in D.points["tree"]:
        if n >= 5: break
        if p.get("cell") != cell or (p.get("h") or 0) < 7: continue
        a = r.uniform(0, 2 * math.pi)
        x, y = p["x"] + math.cos(a) * 2.2, p["y"] + math.sin(a) * 2.2
        if not ok(x, y): continue
        yield "furniture/bench", x, y, z(x, y), r.uniform(0, 360), 1.0
        n += 1
    # grouped waste containers by the yard of the panel slab and by the brick block
    for (x, y, a) in ((3744.5, -3250.5, 90), (3660.0, -3250.0, 0)):
        q = R.push_out(x, y, .8)
        if q and ok(*q):
            yield "furniture/container_green", q[0], q[1], z(*q), a, 1.0
            x2, y2 = q[0] + math.cos(math.radians(a)) * 2.6, q[1] + math.sin(math.radians(a)) * 2.6
            if ok(x2, y2): yield "furniture/container_green", x2, y2, z(x2, y2), a, 1.0
    # a few bins at the shop aprons
    for b in _blds(cell):
        if not b.pois: continue
        x, y = b.centre[0] + 4.0, b.centre[1] - 4.0
        if ok(x, y): yield "furniture/bin_steel", x, y, z(x, y), r.uniform(0, 360), 1.0
    # shrubs and fruit trees in the fenced plots
    for (x, y) in _garden_spots(cell, sf):
        sx, sy = x + r.uniform(-1.2, 1.2), y + r.uniform(-1.2, 1.2)
        if ok(sx, sy):
            yield "trees/shrub", sx, sy, ground(x, y) + .06, r.uniform(0, 360), r.uniform(.8, 1.2)
        fx, fy = x + r.uniform(-1.8, 1.8), y + r.uniform(-1.8, 1.8)
        if r.random() < .6 and ok(fx, fy):
            yield "trees/fruit", fx, fy, ground(x, y) + .06, 0, r.uniform(.9, 1.15)
    # picnic table in the gap between the two 7-floor blocks
    x, y = 3712.0, -3262.0
    if ok(x, y): yield "furniture/picnic_table", x, y, z(x, y), 15, 1.0