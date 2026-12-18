"""Courtyards and garden plots of the villa slope above Lyulin 6 (cell c-6_24).

The shared ground modules leave the house plots as open lawn: no fence on the
inner and back sides, no drive from the road to the gate, no worn path to the
door, nothing in the garden. This file fills exactly that:

  * a low fence around every house plot (wire on concrete posts, grey concrete
    panels or dusty corrugated sheet, mixed per plot as in a real quarter),
    with a gate where the drive enters; the pavement-side edge is left to the
    barriers module's own garden fences;
  * a concrete-slab drive from the road edge to the gate and a worn dirt path
    from the gate to the house, both draped on the terrain;
  * garden life: clothes lines with laundry, a fenced vegetable bed, a wood
    pile, tyres around a stem, a bench in the shade;
  * place(): the street lamps the data has no light poles for, a bus sign at
    the shelter, benches under the roadside trees, two fruit trees.

Sizes in metres, all heights from ground(x, y). Nothing in a traffic lane.
"""
import math
import numpy as np
import shapely
from shapely.ops import nearest_points
from shapely.geometry import LineString, Point, Polygon
from ks import D, Wall, ground, rng, surfaces, cell_box
from ks import roads as R
from ks.build import arch_of

CELL = "c-6_24"
FENCE_STEP = 2.4            # fence post spacing
PANEL_H = 1.8               # concrete panel fence height
SHEET_H = 2.0               # corrugated sheet fence height
WIRE_H = (0.65, 1.15)       # wire fence rail heights
GATE_HALF = 1.5             # half width of the gate opening in the fence
DRIVE_W = 2.6               # drive width
DRIVE_Z = .15               # drive surface: above the pavement's +.13 where it crosses
PATH_W = 0.9                # worn path width
PATH_Z = .09                # worn path: above the terrain's yard patches (+.045..+.06)
LAMP_STEP = 28.0            # street lamp spacing along a street

PANEL = ("#b7b3a9", "#a09c92", "#c2beb4", "#948f86")
SHEET = ("#7d8388", "#8a6a52", "#6f7a80", "#98826a")     # dusty metal, rusted sheet
CONC = "#b2aea5"
WOOD = ("#98826a", "#8b765e", "#a18d73")
SOIL = "#6b5844"
CLOTH = ("#8f9a9c", "#a89a8a", "#7c8894", "#9c8f7c")
TYRE = "#26282a"


def _cls(sf, x, y):
    for k, g in sf.items():
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return k
    return None


def _gz(p):
    return float(ground(*p))


def _pts(hit):
    """all vertices of any shapely result as 2-tuples"""
    if hit.is_empty: return []
    if hit.geom_type == "Point": return [hit.coords[0]]
    if hit.geom_type == "LineString": return list(hit.coords)
    out = []
    for g in shapely.get_parts(hit):
        out += _pts(g)
    return out


def _longest(hit):
    """coords of the longest line part of any shapely result"""
    best = []
    parts = shapely.get_parts(hit) if hit.geom_type.startswith("Multi") else [hit]
    for g in parts:
        if g.geom_type == "LineString" and len(g.coords) > len(best): best = list(g.coords)
    return best


def _chain(segs):
    """Join fence segments into runs of connected points."""
    runs = []
    for a, b in segs:
        for run in runs:
            if math.dist(run[-1], b) < .35: run.append(a); break
            if math.dist(run[0], b) < .35: run.insert(0, a); break
            if math.dist(run[-1], a) < .35: run.append(b); break
            if math.dist(run[0], a) < .35: run.insert(0, b); break
        else:
            runs.append([a, b])
    return runs


def _fence_wire(m, run):
    posts = [(p, _gz(p)) for p in run]
    for p, z in posts:
        m.box("concrete", (p[0], p[1], z + .62), (.10, .10, 1.24), 0, CONC)
    for h in WIRE_H:
        m.tube("metal", [[p[0], p[1], z + h] for p, z in posts], .012, 4, "#8b8f92", caps=False)


def _fence_solid(m, run, h, r):
    """concrete panels or corrugated sheet: one sloped band per segment with an open
    joint at every post, posts standing proud, tones further apart than one panel"""
    sheet = h > SHEET_H - .1
    for a, b in zip(run[:-1], run[1:]):
        za, zb = _gz(a), _gz(b)
        d = math.dist(a, b)
        if d < .3: continue
        z0, z1 = min(za, zb) + .04, max(za, zb) + h + r.uniform(-.06, .06)
        u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
        a2 = (a[0] + u[0] * .05, a[1] + u[1] * .05); b2 = (b[0] - u[0] * .05, b[1] - u[1] * .05)
        m.block("metal" if sheet else "concrete", Wall(a2, b2, z0, z1), 0, 0, d - .10,
                z1 - z0, -.04, .04, r.choice(SHEET) if sheet else r.choice(PANEL))
    for p in run:
        z = _gz(p)
        m.box("concrete", (p[0], p[1], z + h / 2 + .06), (.17, .17, h + .12), 0, "#9b978e")


def _build_plot(m, b, sf, roads, roads_ln, allb, accepted, r):
    """One house plot: fence, drive, worn path, garden life. allb = [(id, footprint), ...] of every building in the cell."""
    boxpoly = cell_box(CELL)
    d = r.uniform(3.5, 6.0)
    plot = Polygon(b.ring).buffer(d, join_style=1)
    plot = plot.difference(roads_ln).intersection(boxpoly.buffer(-.2))
    if sf.get("pavement") is not None:
        plot = plot.difference(sf["pavement"].buffer(.35))
    for oid, poly in allb:
        if oid != b["id"]:
            plot = plot.difference(poly.buffer(.5))
    if plot.is_empty or plot.area < 25:
        return
    parts = shapely.get_parts(plot) if plot.geom_type.startswith("Multi") else [plot]
    plot = max(parts, key=lambda q: q.area)

    # gate: the plot boundary point nearest the road
    ln, w = _nearest_road(b, roads)
    hctr = Polygon(b.ring).representative_point()
    gate = None
    if not plot.is_empty:
        gp, _ = nearest_points(plot.boundary, ln)
        if not gp.is_empty: gate = (gp.x, gp.y)
    if gate is None:
        return
    keep = boxpoly.buffer(-.3)                            # ribbons must stay inside this cell

    # ---- fence around the plot, skipping the pavement side and the gate
    kind = r.choices(["wire", "panel", "sheet"], [.45, .35, .20])[0]
    cs = list(plot.exterior.coords)
    segs = []
    for a, c in zip(cs[:-1], cs[1:]):
        mid = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
        if math.dist(mid, gate) < GATE_HALF + .8: continue
        if sf.get("pavement") is not None and sf["pavement"].distance(Point(mid)) < 3.2: continue
        if sf.get("path_unpaved") is not None and sf["path_unpaved"].distance(Point(mid)) < 1.0: continue
        if _cls(sf, *mid) in ("carriageway", "building", "water"): continue
        if any(Point(mid).distance(t) < .9 for t in accepted): continue
        segs.append((a, c))
    for run in _chain(segs):
        if LineString(run).length < 2.0: continue
        accepted.append(LineString(run))
        if kind == "wire": _fence_wire(m, run)
        else: _fence_solid(m, run, PANEL_H if kind == "panel" else SHEET_H, r)

    # ---- drive from the road edge to the gate, worn path gate -> house
    g2 = np.asarray(gate)
    q = ln.interpolate(ln.project(Point(gate)))
    q2 = np.asarray((q.x, q.y))
    u = q2 - g2; un = u / (np.linalg.norm(u) or 1)
    e = q2 - un * (w / 2 + .05)                      # road edge on the gate side
    if math.dist(e, gate) <= 30:
        mid = (e + g2) / 2
        nrm = np.array([-un[1], un[0]])
        mid = mid + nrm * r.uniform(-.6, .6)
        cs = _longest(LineString([(e[0], e[1]), (mid[0], mid[1]), gate]).intersection(keep))
        if len(cs) > 1:
            m.ribbon("paving", cs, DRIVE_W, lambda xs, ys: ground(xs, ys) + DRIVE_Z)
    fp = Polygon(b.ring).buffer(.25)
    hit = LineString([gate, (hctr.x, hctr.y)]).intersection(fp)
    ps = [Point(c) for c in _pts(hit)]
    if ps:
        end = min(ps, key=lambda p: p.distance(Point(gate)))
        cs = _longest(LineString([gate, (end.x, end.y)]).intersection(keep))
        if len(cs) > 1:
            m.ribbon("soil", cs, PATH_W, lambda xs, ys: ground(xs, ys) + PATH_Z, color=SOIL)

    # ---- garden life
    def free_spot(rad, tries=10):
        x0, y0, x1, y1 = plot.bounds
        for _ in range(tries):
            p = (r.uniform(x0, x1), r.uniform(y0, y1))
            if not plot.contains(Point(p)): continue
            if Polygon(b.ring).buffer(rad).contains(Point(p)): continue
            if R.in_lane(p[0], p[1], .3): continue
            if math.dist(p, gate) < 2.5: continue
            return p
        return None

    if r.random() < .5:                                                  # clothes line with laundry
        p = free_spot(1.6)
        if p:
            ang = r.uniform(0, math.pi); ux, uy = math.cos(ang), math.sin(ang); L = 1.9
            a = (p[0] - ux * L, p[1] - uy * L); c = (p[0] + ux * L, p[1] + uy * L)
            if plot.contains(Point(a)) and plot.contains(Point(c)):
                za, zc = _gz(a), _gz(c)
                for pp, zz in ((a, za), (c, zc)):
                    m.box("wood", (pp[0], pp[1], zz + 1.1), (.09, .09, 2.2), math.degrees(ang), r.choice(WOOD))
                pts = []
                for t in np.linspace(0, 1, 5):
                    x = a[0] + (c[0] - a[0]) * t; y = a[1] + (c[1] - a[1]) * t
                    z = za + (zc - za) * t + 2.02 - .16 * math.sin(math.pi * t)
                    pts.append([x, y, z])
                m.tube("metal", pts, .010, 4, "#8b8f92", caps=False)
                for t in (.32, .52, .72):
                    x = a[0] + (c[0] - a[0]) * t; y = a[1] + (c[1] - a[1]) * t
                    z = za + (zc - za) * t + 2.02 - .16 * math.sin(math.pi * t) - .05
                    hgt = r.uniform(.55, .8)
                    m.quad("fabric", [x - ux * .3, y - uy * .3, z], [x + ux * .3, y + uy * .3, z],
                           [x + ux * .3, y + uy * .3, z - hgt], [x - ux * .3, y - uy * .3, z - hgt],
                           CLOTH[int(r.uniform(0, len(CLOTH)))])
    if r.random() < .4:                                                  # vegetable bed
        p = free_spot(1.2, 14)
        if p:
            Rr = Polygon(plot).minimum_rotated_rectangle
            rc = list(Rr.exterior.coords)[:-1]
            ee = [math.dist(rc[i], rc[(i + 1) % 4]) for i in range(4)]
            i0 = 0 if ee[0] >= ee[1] else 1
            ang = math.degrees(math.atan2(rc[(i0 + 1) % 4][1] - rc[i0][1], rc[(i0 + 1) % 4][0] - rc[i0][0]))
            bl, bw = 3.6, 2.0
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            cor = [(p[0] + (u2 * bl / 2) * ca - (v * bw / 2) * sa, p[1] + (u2 * bl / 2) * sa + (v * bw / 2) * ca)
                   for u2, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            bed = Polygon(cor)
            if bed.difference(plot.buffer(-.6)).area < .4:
                m.drape("soil", bed, .10, 2.0, color=SOIL)
                for a, c in zip(cor, cor[1:] + cor[:1]):
                    mm = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
                    m.box("wood", (mm[0], mm[1], _gz(mm) + .11), (math.dist(a, c), .10, .22),
                          math.degrees(math.atan2(c[1] - a[1], c[0] - a[0])), r.choice(WOOD))
    if r.random() < .35:                                                  # wood pile
        p = free_spot(1.2)
        if p:
            ang = r.uniform(0, math.pi); ux, uy = math.cos(ang), math.sin(ang)
            for k in range(4):
                off = (k % 2) * .26 - .13; zz = _gz(p) + .13 + (k // 2) * .24
                m.tube("wood", [[p[0] - ux * .5 - uy * off, p[1] - uy * .5 + ux * off, zz],
                                [p[0] + ux * .5 - uy * off, p[1] + uy * .5 + ux * off, zz]], .12, 6, r.choice(WOOD))
    if r.random() < .3:                                                   # tyres around a stem
        p = free_spot(1.0)
        if p:
            for k in range(2):
                m.revolve("rubber", [(.20, 0), (.42, .02), (.42, .12), (.20, .14)],
                          (p[0], p[1], _gz(p) + .05 + k * .16), 10, color=TYRE)


def _nearest_road(b, roads):
    c = shapely.centroid(Polygon(b.ring))
    _, ln, w = min(((ln.distance(c), ln, w) for ln, w in roads), key=lambda t: t[0])
    return ln, w


def build(cell, m, lod):
    if lod: return
    sf = surfaces(cell)
    box = cell_box(cell)
    # every drivable road that passes through the cell, not only the ones the data
    # files under this cell: the southern houses reach their road in the next cell
    roads = []
    for r in D.roads:
        if r["kind"] not in R.DRIVE or r.get("bridge") or len(r.get("pts") or []) < 2: continue
        ln = LineString([p[:2] for p in r["pts"]])
        if ln.intersects(box): roads.append((ln, float(r.get("width") or 5.0)))
    roads_ln = shapely.union_all([ln.buffer(w / 2 + .5, cap_style=2) for ln, w in roads]) if roads else Polygon()
    houses = [b for b in D.in_cell("buildings", cell) if arch_of(b) == "house" and b.area > 30]
    allb = [(b["id"], Polygon(b["ring"])) for b in D.in_cell("buildings", cell)]
    accepted = []
    for b in houses:
        _build_plot(m, b, sf, roads, roads_ln, allb, accepted, rng(b["id"], "plot"))


def place(cell):
    sf = surfaces(cell)
    box = cell_box(cell)
    keep = box.buffer(-2.0)
    roads = [(LineString([p[:2] for p in r["pts"]]), float(r.get("width") or 5))
             for r in D.in_cell("roads", cell)
             if r["kind"] in ("residential", "service") and len(r.get("pts") or []) > 1]
    for ln, w in roads:
        L = ln.length
        n = max(1, int(L / LAMP_STEP))
        for i in range(n):
            s = (i + .55) * L / n
            if s > L - 3: continue
            q = ln.interpolate(s)
            a, b2 = ln.interpolate(max(0, s - 1)), ln.interpolate(min(L, s + 1))
            nv = np.array([-(b2.y - a.y), b2.x - a.x]); nv /= np.linalg.norm(nv) or 1
            spot = None
            for side in ((1, -1) if i % 2 else (-1, 1)):
                x, y = q.x + nv[0] * side * (w / 2 + 1.1), q.y + nv[1] * side * (w / 2 + 1.1)
                if not keep.contains(Point(x, y)): continue          # no lamps in the neighbouring cells
                if R.in_lane(x, y, .3): continue
                c = _cls(sf, x, y)
                if c in ("building", "carriageway", "water"): continue
                spot = (x, y, c); break
            if spot is None: continue
            x, y, c = spot
            z = ground(x, y) + (.13 if c == "pavement" else 0)
            yield "lights/lamp_steel", x, y, z, math.degrees(math.atan2(q.y - y, q.x - x)), 1.0
    # bus sign at the shelter, benches under the roadside trees
    sh = D.by_id.get("r21171169_1")
    if sh:
        c = shapely.centroid(Polygon(sh["ring"]))
        x, y = c.x - 4.5, c.y + 1.5
        if not R.in_lane(x, y, .3):
            yield "furniture/bus_sign", x, y, ground(x, y) + .13, 90, 1.0
    for x, y, rot in ((-2924.0, 3371.0, 200), (-2851.5, 3330.0, 20)):
        if not R.in_lane(x, y, .3):
            c = _cls(sf, x, y)
            yield "furniture/bench", x, y, ground(x, y) + (.13 if c == "pavement" else .06), rot, 1.0