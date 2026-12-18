"""c44_15: the freight yard proper - two long warehouse halls and the fan of standard-gauge
(1435) service tracks between them. ground/tram only draws rail_tram, so this cell renders
the rail_rail yard tracks itself: one unioned ballast bed (no flicker where sidings overlap),
concrete sleepers (skipped at the junction fans) and swept rails, clipped to the cell and to
the buildings. A worn gravel apron along the hall doors and a path to the little house at the
west end break up the big industrial pad.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng
from ks import roads as R

GAUGE_OFF = 0.5395                 # rail centre from track centre, 1435 gauge
RAIL_W, RAIL_H = 0.07, 0.12        # rail head width / height above sleeper
SLEEP_PITCH = 1.6                  # sleeper spacing, m
SLEEP_L = 2.4                      # sleeper length across the track
DUP = 1.2                          # samples closer than this to a drawn track are junction
BALL_DZ = 0.09                     # ballast bed above the terrain (yard patches reach .06)
SLEEP_DZ = 0.105
RAIL_DZ = 0.12
PAD_DZ = 0.09


def _lane_mask(cell):
    """Drivable lanes near the cell (rails and pads keep out of them)."""
    bx = D.cells[cell]["bounds"]; near = shapely.box(*bx).buffer(30)
    L = [R.line(r).buffer(r["width"] / 2 + 1.0, cap_style=2) for r in R.drivable()
         if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
    return shapely.union_all(L) if L else Point(1e7, 1e7)


def _yard_runs(cell):
    """rail_rail tracks clipped to the cell, de-duplicated; [[(x, y) station lists]]"""
    bx = D.cells[cell]["bounds"]; box = shapely.box(*bx)
    lane = _lane_mask(cell)
    near = box.buffer(30)
    hs = shapely.union_all([Polygon(b["ring"]).buffer(0.4) for b in D.buildings
                            if Polygon(b["ring"]).intersects(near)] or [Point(1e7, 1e7)])
    cands = []
    for r in D.roads:
        if r["kind"] != "rail_rail" or r.get("tunnel") or len(r["pts"]) < 2:
            continue
        g = LineString(r["pts"]).intersection(box)
        for p in shapely.get_parts(g):
            if p.geom_type == "LineString" and p.length >= 8:
                p = (p - lane).difference(hs)
                for q in shapely.get_parts(p):
                    if q.geom_type == "LineString" and q.length >= 8:
                        cands.append(q)
    cands.sort(key=lambda p: -p.length)
    acc, runs = [], []
    for p in cands:
        n = max(8, int(p.length / 2))
        pts = [p.interpolate(p.length * i / n) for i in range(n + 1)]
        cur = []
        for q in pts:
            if any(shapely.distance(a, q) < DUP for a in acc):
                if len(cur) > 1:
                    runs.append(cur)
                cur = []
            else:
                cur.append(q)
        if len(cur) > 1:
            runs.append(cur)
        if p.length > 12:
            acc.append(p)
    return runs


def _rails(m, runs, lod):
    """Ballast bed (one union, draped once so overlaps cannot flicker), sleepers, rails."""
    bed = shapely.unary_union([LineString(r).buffer(1.7, cap_style=2) for r in runs])
    m.drape("ballast", bed, BALL_DZ, 4 if lod == 0 else 32)
    allg = [LineString(r) for r in runs]
    for r in runs:
        g = LineString(r)
        step = 2.0 if lod == 0 else 12.0
        n = max(2, int(g.length / step))
        pts = [g.interpolate(g.length * i / n) for i in range(n + 1)]
        # rails: two swept bars at lod 0, flat dark ribbons at lod 1
        for sgn in (-1, 1):
            off = []
            for i, p in enumerate(pts):
                a, b = pts[max(0, i - 1)], pts[min(n, i + 1)]
                dx, dy = b.x - a.x, b.y - a.y; l = math.hypot(dx, dy) or 1
                off.append((p.x - dy / l * sgn * GAUGE_OFF, p.y + dx / l * sgn * GAUGE_OFF))
            if lod:
                m.ribbon("rail", off, RAIL_W, lambda xs, ys: ground(xs, ys) + RAIL_DZ + 0.02,
                         color="#6e675f")
                continue
            w = RAIL_W / 2
            prof = [(-w, RAIL_H), (w, RAIL_H), (w, 0), (-w, 0)]
            m.sweep("rail", prof, off, z=lambda xs, ys: ground(xs, ys) + RAIL_DZ, closed=True,
                    color="#767069" if sgn < 0 else "#817a72")
        if lod:
            continue
        # sleepers, skipped where another track crosses (junction fans)
        ns = max(2, int(g.length / SLEEP_PITCH))
        sp = [g.interpolate(g.length * i / ns) for i in range(1, ns)]
        for c in sp:
            if any(shapely.distance(o, c) < 2.2 for o in allg if o is not g):
                continue
            s = c.project(c)
            a, b = g.interpolate(max(0, s - 1)), g.interpolate(min(g.length, s + 1))
            dx, dy = b.x - a.x, b.y - a.y; l = math.hypot(dx, dy) or 1
            ux, uy = dx / l * SLEEP_L / 2, dy / l * SLEEP_L / 2
            vx, vy = -dy / l * 0.12, dx / l * 0.12
            z = lambda x, y: ground(x, y) + SLEEP_DZ
            m.quad("concrete", (c.x - ux - vx, c.y - uy - vy, z(c.x - ux - vx, c.y - uy - vy)),
                   (c.x + ux - vx, c.y + uy - vy, z(c.x + ux - vx, c.y + uy - vy)),
                   (c.x + ux + vx, c.y + uy + vy, z(c.x + ux + vx, c.y + uy + vy)),
                   (c.x - ux + vx, c.y - uy + vy, z(c.x - ux + vx, c.y - uy + vy)), color="#918c82")


def _apron(cell, m, lod):
    """Worn gravel apron along the hall doors and around the little sheds."""
    bx = shapely.box(*D.cells[cell]["bounds"])
    ids = ["w106413836", "w106413843", "m2712221588", "m2702821589", "m2719621518"]
    rings, foot = [], []
    for i in ids:
        b = D.by_id[i]
        g = Polygon(b["ring"])
        if not g.intersects(bx):
            continue
        rings.append(g)
        foot.append(g.buffer(5.0))
    if not foot:
        return
    pad = shapely.unary_union(foot).intersection(bx.buffer(1.5)) - shapely.unary_union(rings)
    pad = pad - _lane_mask(cell)
    m.drape("gravel", pad, PAD_DZ, 4 if lod == 0 else 32)


def build(cell, m, lod):
    runs = _yard_runs(cell)
    if runs:
        _rails(m, runs, lod)
    _apron(cell, m, lod)


def place(cell):
    g = lambda x, y: ground(x, y)
    # yard lamps between hall and the first siding
    for (x, y, rot) in ((7070.0, 1520.0, 45.0), (7123.0, 1479.0, 45.0)):
        yield "lights/lamp_conc", x, y, g(x, y), rot, 1.0
    # containers and wagons in the yard between hall and sidings
    yield "furniture/container", 7064.0, 1510.0, g(7064, 1510), 135.0, 1.0
    yield "furniture/container_green", 7071.0, 1503.0, g(7071, 1503), 135.0, 1.0
    yield "vehicles/wagon", 7050.0, 1527.0, g(7050, 1527) + 0.24, 135.0, 1.0
    yield "vehicles/wagon", 7120.0, 1470.0, g(7120, 1470) + 0.24, -33.0, 1.0
    yield "furniture/bin_steel", 7036.0, 1585.0, g(7036, 1585), 0.0, 1.0