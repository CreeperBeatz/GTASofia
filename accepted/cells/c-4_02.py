"""Ovcha kupel South 2, cell c-4_02: the villa quarter between бул. Никола Петков, Киевска and Загребска.

The ground module already lays the pavements, the mottled yards and the garden fences from the map data.
What this file adds is the wear of daily life on top of it: worn gravel shortcuts from the pavement to the
front doors, dirt driveways to the garages and sheds, a paved entrance court and walk for the one panel
block on the boulevard (НН 58А), and a small paved apron around the retail kiosk. Heights follow
ground(x, y); every strip is clipped to the cell box and to the open ground, so nothing lands in a lane
or inside a building.

place() stands the small street furniture the data has no points for: bins and a bench by the panel
entrance, planters, a bench and a bin on the boulevard pavement, a bin or two in the villa yards.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R
from ks.build import arch_of

PATH_DZ = .07          # worn gravel a little above the yard patches, below the 8 cm apron
COURT_DZ = .08         # paved court / walk of the panel block


def _open_ground(sf, box):
    """Grass, yard and bare ground inside the cell: where paths and courts may be laid."""
    parts = [sf[k] for k in ("grass", "yard", "bare", "path_unpaved") if k in sf and sf[k] is not None]
    return shapely.intersection(shapely.union_all(parts), box) if parts else shapely.Point(1e7, 1e7)


def _door(b):
    """A point ~1.5 m outside the street-facing edge of a building, at its midpoint."""
    e = b.main_edge()
    ring = b.ring
    p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    L = math.dist(p, q) or 1
    nx, ny = -(q[1] - p[1]) / L, (q[0] - p[0]) / L          # edge normal; ring is ccw so one side is outside
    for s in (1, -1):
        t = Point(mx + nx * s * 1.5, my + ny * s * 1.5)
        if not Polygon(b.ring, b.holes).covers(t):
            return t.x, t.y
    return mx, my


def build(cell, m, lod):
    sf = surfaces(cell)
    box = shapely.box(*D.cells[cell]["bounds"])
    step = 3.0 if lod == 0 else 8.0
    open_g = _open_ground(sf, box)
    bs = D.in_cell("buildings", cell)
    r = rng(cell, "wear")

    # ---- worn gravel shortcuts from the pavement to the front doors of the villas
    pave = sf.get("pavement")
    if pave is not None:
        for b in bs:
            if arch_of(b) != "house" or b.levels > 3: continue
            if r.random() < .3: continue                    # not every door gets a shortcut
            c = b.poly().centroid
            q = nearest_points(c, pave)[1]
            L = c.distance(q)
            if not (3.5 < L < 32): continue
            strip = LineString([(q.x, q.y), (c.x, c.y)]).buffer(.8, cap_style=2, join_style=2)
            strip = shapely.intersection(strip, open_g)
            if strip.is_empty or strip.area < 5: continue
            m.drape("gravel", strip, PATH_DZ, step)

    # ---- dirt driveways from the street to the garages and sheds
    roads = [R.line(x) for x in R.drivable()]
    roads = [g for g in roads if g.intersects(box)]
    for b in bs:
        if b.kind not in ("garage", "shed", "service", "garages"): continue
        c = b.poly().centroid
        g = min(roads, key=lambda g: c.distance(g)) if roads else None
        if g is None: continue
        q = nearest_points(c, g)[1]
        L = c.distance(q)
        if not (4 < L < 60): continue
        strip = LineString([(q.x, q.y), (c.x, c.y)]).buffer(1.5, cap_style=2, join_style=2)
        strip = shapely.intersection(strip, open_g)
        if strip.is_empty or strip.area < 8: continue
        m.drape("gravel", strip, PATH_DZ, step)

    # ---- paved entrance court and walk for the panel block on the boulevard
    panel = D.by_id.get("w501422167")
    park = sf.get("parking")
    if panel is not None:
        dx, dy = _door(panel)
        end = park.centroid.coords[0] if park is not None and not park.is_empty else (dx, dy)
        walk = LineString([(dx, dy), end]).buffer(1.4, cap_style=2, join_style=2)
        pad = Polygon(panel.ring).buffer(1.6, join_style=2).difference(Polygon(panel.ring))
        court = shapely.union_all([walk, pad])
        court = shapely.intersection(court, open_g)
        if not court.is_empty: m.drape("paving", court, COURT_DZ, step)

    # ---- paved apron around the little retail kiosk
    kiosk = D.by_id.get("m1742718849")
    if kiosk is not None:
        apron = Polygon(kiosk.ring).buffer(1.3, join_style=2).difference(Polygon(kiosk.ring))
        apron = shapely.intersection(apron, open_g)
        if not apron.is_empty and apron.area > 3: m.drape("paving", apron, COURT_DZ, step)


def _z(x, y, sf):
    for k in ("pavement", "path_paved", "cycleway"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, Point(x, y)): return float(ground(x, y)) + .13
    return float(ground(x, y)) + .06


def place(cell):
    sf = surfaces(cell)
    box = shapely.box(*D.cells[cell]["bounds"])
    bs = D.in_cell("buildings", cell)
    houses = [b.poly().buffer(-.3) for b in bs]
    hs = shapely.union_all(houses)
    out = []

    def ok(x, y, rot=0.0, sc=1.0):
        if not box.buffer(-1).covers(Point(x, y)): return False
        if R.in_lane(x, y, .35): return False
        if hs.contains(Point(x, y)): return False
        return True

    def add(n, x, y, rot=0.0, sc=1.0):
        if ok(x, y, rot, sc): out.append((n, round(x, 2), round(y, 2), round(_z(x, y, sf), 2), round(rot, 1), sc))

    r = rng(cell, "props")
    panel = D.by_id.get("w501422167")

    # ---- the panel block entrance: bins, a bench, planters, bike rack
    if panel is not None:
        dx, dy = _door(panel)
        near = min((R.line(x) for x in R.drivable()), key=lambda g: Point(dx, dy).distance(g), default=None)
        if near is not None:
            q = nearest_points(Point(dx, dy), near)[1]
            ang = math.degrees(math.atan2(q.y - dy, q.x - dx))               # bench faces the street
        else:
            ang = 0.0
        for i, (ox, oy) in enumerate(((-1.6, .8), (1.9, -.6), (2.6, 1.2))):
            add("furniture/bin_steel", dx + ox, dy + oy, r.uniform(0, 360))
        add("furniture/bench_iron", dx - 3.2, dy + 2.4, ang)
        add("furniture/bike_rack", dx + 3.4, dy - 2.2, ang + 90)
        add("furniture/block", dx - .6, dy + 3.0, r.uniform(0, 90))
        add("furniture/block", dx + 1.1, dy + 3.2, r.uniform(0, 90))
        if r.random() < .7: add("furniture/trashbag", dx + 1.2, dy + .4, r.uniform(0, 360), .9)

    # ---- the retail kiosk: a bin and a bench on its apron
    kiosk = D.by_id.get("m1742718849")
    if kiosk is not None:
        c = kiosk.poly().centroid
        q = nearest_points(c, sf["pavement"])[1] if sf.get("pavement") is not None else None
        if q is not None:
            ang = math.degrees(math.atan2(q.y - c.y, q.x - c.x))
            add("furniture/bin_steel", c.x + 2.2, c.y - 1.6, r.uniform(0, 360))
            add("furniture/bench", c.x - 2.6, c.y + 1.4, ang)

    # ---- one bench and a bin on the boulevard pavement, where the cell meets НН Петков
    boulev = [x for x in R.drivable() if x["kind"] in ("trunk", "primary") and R.line(x).intersects(box)]
    if boulev and sf.get("pavement") is not None:
        g = R.line(min(boulev, key=lambda x: Point(-2560, -1140).distance(R.line(x))))
        for t, nm in ((.35, "furniture/bench_iron"), (.62, "furniture/bin_steel")):
            p = g.interpolate(g.length * t)
            p2 = g.interpolate(min(g.length * t + 2, g.length))
            dx, dy = p2.x - p.x, p2.y - p.y
            L = math.hypot(dx, dy) or 1
            nx, ny = -dy / L, dx / L
            best = None
            for s in (1, -1):
                for d in np.arange(1.5, 10.5, .5):
                    xx, yy = p.x + nx * d * s, p.y + ny * d * s
                    if sf["pavement"].covers(Point(xx, yy)) and not R.in_lane(xx, yy, .3):
                        best = (xx, yy); break
                if best: break
            if best is None: continue
            xx, yy = best
            rot = math.degrees(math.atan2(p.y - yy, p.x - xx)) if nm.endswith("bench_iron") else r.uniform(0, 360)
            add(nm, xx, yy, rot)

    # ---- a bin or two in the yard strip where the villa walls meet the pavement
    n = 0
    pave = sf.get("pavement")
    if pave is not None:
        for b in bs:
            if n >= 3: break
            if arch_of(b) != "house" or r.random() < .5: continue
            poly = b.poly()
            w, q = nearest_points(poly, pave)
            d = poly.distance(pave)
            if not (1.5 < d < 12): continue
            L = math.dist((w.x, w.y), (q.x, q.y)) or 1
            ux, uy = (q.x - w.x) / L, (q.y - w.y) / L
            x, y = w.x + ux * (1.0 + .4 * d * r.random()), w.y + uy * (1.0 + .4 * d * r.random())
            add("furniture/bin_steel", x, y, r.uniform(0, 360))
            n += 1
    return out