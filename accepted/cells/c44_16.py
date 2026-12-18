"""c44_16: the freight-yard edge of the neighbourhood - diagonal shed row, garage co-op,
warehouse and the standard-gauge (1435) service tracks of the yard.

ground/tram only draws rail_tram lines, so the rail_rail yard tracks here would render
as bare soil; this cell draws its own ballast bed, concrete sleepers and rails for the
tracks that cross the cell (clipped to the cell, junctions de-duplicated, nothing on a
carriageway). Gravel aprons at the shed doors and a worn path tie the yard together.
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
    """rail_rail tracks clipped to the cell, de-duplicated; [(LineString-of-stations)]"""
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
    m.drape("ballast", bed, BALL_DZ, 4 if lod == 0 else 8)
    allg = [LineString(r) for r in runs]
    for r in runs:
        g = LineString(r)
        step = 2.0 if lod == 0 else 6.0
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
            a, b = g.interpolate(max(0, c.project(c) - 1)), g.interpolate(min(g.length, c.project(c) + 1))
            dx, dy = b.x - a.x, b.y - a.y; l = math.hypot(dx, dy) or 1
            ux, uy = dx / l * SLEEP_L / 2, dy / l * SLEEP_L / 2
            vx, vy = -dy / l * 0.12, dx / l * 0.12
            z = lambda x, y: ground(x, y) + SLEEP_DZ
            m.quad("concrete", (c.x - ux - vx, c.y - uy - vy, z(c.x - ux - vx, c.y - uy - vy)),
                   (c.x + ux - vx, c.y + uy - vy, z(c.x + ux - vx, c.y + uy - vy)),
                   (c.x + ux + vx, c.y + uy + vy, z(c.x + ux + vx, c.y + uy + vy)),
                   (c.x - ux + vx, c.y - uy + vy, z(c.x - ux + vx, c.y - uy + vy)), color="#918c82")


def _pads(cell, m, lod):
    """Worn gravel aprons: shed / garage doors and the yard between them."""
    bx = shapely.box(*D.cells[cell]["bounds"])
    ids = ["m2708521681", "m2709521675", "m2712821639", "m2713921647", "m2714521706",
           "m2715021696", "m2715521686", "m2715821630", "m2717621612", "m2714221608",
           "w166204202", "m2708521777", "m2701921780", "w166204034"]
    rings, foot = [], []
    for i in ids:
        b = D.by_id[i]
        if not Polygon(b["ring"]).intersects(bx):
            continue
        g = Polygon(b["ring"])
        rings.append(g)
        foot.append(g.buffer(4.0))
    if not foot:
        return
    pad = shapely.unary_union(foot).intersection(bx.buffer(1.5)) - shapely.unary_union(rings)
    pad = pad - _lane_mask(cell)
    m.drape("gravel", pad, PAD_DZ, 4 if lod == 0 else 16)


def build(cell, m, lod):
    runs = _yard_runs(cell)
    if runs:
        _rails(m, runs, lod)
    _pads(cell, m, lod)


def place(cell):
    r = rng(cell, "yard")
    g = lambda x, y: ground(x, y)
    # yard lamps along the service lane between the sheds and Майчина слава
    for (x, y) in ((7123.2, 1709.9), (7101.2, 1687.9)):
        yield "lights/lamp_conc", x, y, g(x, y), 140.0, 1.0
    # freight wagons standing on two sidings, aligned with the track
    yield "vehicles/wagon", 7100.0, 1626.0, g(7100, 1626) + 0.24, 134.0, 1.0
    yield "vehicles/wagon", 7050.0, 1668.0, g(7050, 1668) + 0.24, -46.0, 1.0
    # a couple of cars and a container by the garage co-op and the warehouse
    yield "vehicles/saloon", 7041.0, 1745.0, g(7041, 1745), 137.0, 1.0
    yield "vehicles/hatch", 7052.0, 1741.0, g(7052, 1741), 137.0, 1.0
    yield "furniture/container", 7160.0, 1668.0, g(7160, 1668), 38.0, 1.0
    yield "furniture/bin_steel", 7090.0, 1702.0, g(7090, 1702), 0.0, 1.0