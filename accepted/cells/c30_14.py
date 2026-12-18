"""c30_14 — Zagore, the old village by the boulevard: cobbled one-way lanes
(3.7 m) with 2-3 floor houses behind small gardens, and the 4-7 floor co-op
blocks on Цар Иван Асен II. This file adds what the shared modules cannot
know about a village: worn paths from the lane to each front door, kitchen
garden beds, clotheslines in the yards, and the Asen II playground (mapped
as a point, so no equipment module picks it up) plus benches and a cabinet.

Standalone: small helpers copied in, nothing imported from other cell files.
"""
import math
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- named sizes -----------------------------------------------------------
DRIVE_W, DRIVE_DZ = 1.6, 0.10     # worn path lane->door: over yard .06, under pavement .13
DRIVE_MAX = 22.0                  # no village path runs longer than this
CL_H, CL_SAG, CL_L = 1.8, 0.12, 4.0   # clothesline poles and the sag of the line
BED_W, BED_L, BED_DZ = 1.2, 2.6, 0.09  # kitchen-garden beds of turned soil

# houses whose front door gets a worn path to the lane (nearest road inside the cell)
DRIVEWAYS = ["w286593936", "w286594385", "w286594437", "w286593940",
             "w286594386", "w286593938", "w286589191"]
# clotheslines: (x, y, rot_deg) in clear yard corners, poles re-checked at build time
LINES = [(4311.6, 1301.5, 0), (4271.9, 1280.8, 90), (4312.8, 1323.8, 0),
         (4372.3, 1324.2, 90), (4385.9, 1336.0, 0), (4294.2, 1359.0, 90)]
# kitchen beds: (x, y, rot_deg), each spot probed clear of houses and lanes
BEDS = [(4270.2, 1283.2, 90), (4305.5, 1299.0, 0), (4318.0, 1300.0, 90)]

PG = (4371.8, 1388.8)             # the mapped leisure=playground point
PLAY = [("swing", 4369.5, 1387.5, 0), ("slide", 4374.0, 1387.8, 180),
        ("climbing_frame", 4372.5, 1391.0, 90), ("spring_rider", 4369.8, 1390.8, 270)]
BENCHES = [("bench_iron", 4368.5, 1389.5, PG), ("bench_iron", 4375.0, 1390.5, PG),
           ("bench", 4288.0, 1228.0, (4286.6, 1229.7))]
CABS = [("cabinet", 4382.6, 1364.6, 160.7), ("cabinet_s", 4387.2, 1388.3, 155.0)]
PICNIC = ("picnic_table", 4377.0, 1392.0, 20.0)

_DZ = (("pavement", .13), ("path_paved", .13), ("playground", .06), ("yard", .06),
       ("grass", .06), ("wood", .06), ("path_unpaved", .02), ("parking", .0))


def _guards(cell):
    """(lane, buildings) polygons with the same buffers the checker uses."""
    import shapely
    bx = D.cells[cell]["bounds"]
    near = shapely.box(*bx).buffer(30)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable()
                              if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                            if b.poly().intersects(near)])
    return lane, hs


def _ok(lane, hs, x, y):
    return not lane.contains(Point(x, y)) and not hs.contains(Point(x, y))


def _z(cell, x, y):
    sf = surfaces(cell)
    for kind, dz in _DZ:
        g = sf.get(kind)
        if g is not None and g.contains(Point(x, y)):
            return float(ground(x, y)) + dz
    return float(ground(x, y)) + .06


def build(cell, m, lod):
    if lod > 1:
        return
    lane, hs = _guards(cell)

    # ---- worn paths from the cobbled lane to the front door
    for bid in DRIVEWAYS:
        b = D.by_id[bid]
        c = Point(b["centre"])
        best = None
        for road in R.drivable():
            ln = R.line(road)
            d = ln.distance(c)
            if best is None or d < best[0]:
                best = (d, road, ln)
        if best is None:
            continue
        d, road, ln = best
        if d > DRIVE_MAX:
            continue
        q = ln.interpolate(ln.project(c))
        ux, uy = c.x - q.x, c.y - q.y
        n = math.hypot(ux, uy)
        if n < 1:
            continue
        ux, uy = ux / n, uy / n
        e = Point(q.x + ux * (road["width"] / 2 + .2), q.y + uy * (road["width"] / 2 + .2))
        try:
            poly = Polygon(b["ring"])
        except Exception:
            poly = None
        hit = None
        if poly is not None:
            seg = LineString([e, c]).intersection(poly.boundary)
            pts = list(seg.geoms) if hasattr(seg, "geoms") else ([seg] if not seg.is_empty else [])
            if pts:
                hit = min(pts, key=lambda p: p.distance(e))
        if hit is None:
            continue
        if hit.distance(e) > DRIVE_MAX or hit.distance(e) < 2.0:
            continue
        strip = LineString([e, hit]).buffer(DRIVE_W / 2, cap_style=2, join_style=2)
        m.drape("paving", strip, DRIVE_DZ, 2.5)

    # ---- clotheslines in the clear yard corners (poles and the sagging line
    #      must all stand clear of houses and lanes)
    for x, y, rot in LINES:
        for rr, L in ((rot, CL_L), (rot + 90, CL_L), (rot, CL_L - 1.0), (rot + 90, CL_L - 1.0)):
            ca, sa = math.cos(math.radians(rr)), math.sin(math.radians(rr))
            p1 = (x - ca * L / 2, y - sa * L / 2)
            p2 = (x + ca * L / 2, y + sa * L / 2)
            if not (_ok(lane, hs, *p1) and _ok(lane, hs, *p2) and _ok(lane, hs, x, y)):
                continue
            g1, g2 = float(ground(*p1)), float(ground(*p2))
            m.tube("metal_dark", [(p1[0], p1[1], g1), (p1[0], p1[1], g1 + CL_H)], .035, sides=5)
            m.tube("metal_dark", [(p2[0], p2[1], g2), (p2[0], p2[1], g2 + CL_H)], .035, sides=5)
            m.tube("metal", [(p1[0], p1[1], g1 + CL_H - .08),
                             (x, y, (g1 + g2) / 2 + CL_H - .08 - CL_SAG),
                             (p2[0], p2[1], g2 + CL_H - .08)], .012, sides=4)
            break

    # ---- kitchen-garden beds of turned soil
    if lod == 0:
        for x, y, rot in BEDS:
            if not _ok(lane, hs, x, y):
                continue
            ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
            ring = [(x - ca * BED_L / 2 - sa * BED_W / 2, y - sa * BED_L / 2 + ca * BED_W / 2),
                    (x + ca * BED_L / 2 - sa * BED_W / 2, y + sa * BED_L / 2 + ca * BED_W / 2),
                    (x + ca * BED_L / 2 + sa * BED_W / 2, y + sa * BED_L / 2 - ca * BED_W / 2),
                    (x - ca * BED_L / 2 + sa * BED_W / 2, y - sa * BED_L / 2 - ca * BED_W / 2)]
            m.drape("soil", Polygon(ring), BED_DZ, 2.0)


def place(cell):
    for nm, x, y, rot in PLAY:
        yield "furniture/" + nm, x, y, float(ground(x, y)) + .06, rot, 1.0
    for nm, x, y, tgt in BENCHES:
        rot = math.degrees(math.atan2(tgt[1] - y, tgt[0] - x))
        yield "furniture/" + nm, x, y, _z(cell, x, y), rot, 1.0
    for nm, x, y, rot in CABS:
        yield "furniture/" + nm, x, y, _z(cell, x, y), rot, 1.0
    nm, x, y, rot = PICNIC
    yield "furniture/" + nm, x, y, _z(cell, x, y), rot, 1.0