"""c46_-4: the yard of бл.3 (the 154 m slab), бл.2А and tower 1А in Mladost 1.

Courtyard life the generic modules leave empty: worn dirt desire lines out of the
thirteen staircase doors, bench / bin / bike-rack clusters beside the busiest
stairwells, a pair of waste containers on their pad by the west staircases and a
parking barrier by the yard entrance on the south-east.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as RO

# classes a desire line never runs over (soil stays on dirt / grass)
STOP = ("carriageway", "pavement", "building", "parking", "steps",
        "path_paved", "path_unpaved", "water")
# classes a bench / bin / rack / container must stay off
BLOCK = ("carriageway", "building", "steps", "water", "parking")

SLABS = ("w166111349", "w532943950")              # бл.3, бл.2А
# staircase doors that get a bench cluster: (edge, metres along it)
SEATS = {"w166111349": ((5, 24.0), (7, 23.2), (7, 83.2)),
         "w532943950": ((2, 11.0),)}
CONTAINER_AT = ("w166111349", 7, 53.2)            # container pad beside this staircase


def _sf(cell):
    return surfaces(cell)


def _blocked(sf, x, y, pad=0.0, keys=BLOCK):
    p = Point(x, y)
    if pad > 0:
        p = p.buffer(pad, quad_segs=8)
        return any(sf.get(k) is not None and sf[k].intersects(p) for k in keys)
    return any(sf.get(k) is not None and sf[k].covers(p) for k in keys)


def _lanes(cell):
    """the traffic-lane polygons the checker measures against"""
    bx = box(*D.cells[cell]["bounds"]).buffer(30)
    gl = [RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
          for r in RO.drivable()
          if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(bx)]
    return shapely.union_all(gl) if gl else shapely.Point(1e7, 1e7)


def _in_lane(L, x, y, pad=0.0):
    p = Point(x, y)
    if pad > 0:
        p = p.buffer(pad, quad_segs=8)
        return L.intersects(p)
    return L.contains(p)


def _stair_xy(b, e):
    """(x, y, outward normal deg) of a doorway at edge e['edge'], e['at'] metres along it"""
    R = b.ring
    i = e["edge"]
    p, q = R[i], R[(i + 1) % len(R)]
    L = math.dist(p, q)
    if L < 0.2:
        return None
    d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    n = (d[1], -d[0])                             # ring is ccw -> n points out
    x, y = p[0] + d[0] * e["at"], p[1] + d[1] * e["at"]
    return x, y, math.degrees(math.atan2(n[1], n[0]))


def _road_dir(cell, x, y):
    """direction (deg) of the nearest vehicle road at (x, y), None if there is none"""
    best, bd = None, 1e18
    for r in D.in_cell("roads", cell):
        if r["kind"] not in ("residential", "service") or len(r["pts"]) < 2:
            continue
        g = LineString(r["pts"])
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd:
            bd = d
            loc = shapely.line_locate_point(g, q)
            a = shapely.line_interpolate_point(g, max(0, loc - 2))
            b = shapely.line_interpolate_point(g, min(g.length, loc + 2))
            best = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
    return best


_DZ = (("pavement", .13), ("path_paved", .13), ("steps", .13), ("path_unpaved", .02),
       ("grass", .06), ("yard", .06), ("wood", .06), ("playground", .06))


def _dz(sf, x, y):
    for k, dz in _DZ:
        g = sf.get(k)
        if g is not None and g.covers(Point(x, y)):
            return dz
    return 0.06


def build(cell, m, lod):
    if lod > 0:
        return
    sf = _sf(cell)
    L = _lanes(cell)
    B = box(*D.cells[cell]["bounds"])

    # ---- worn desire lines: dirt ribbons out of every staircase door
    for bid in SLABS:
        b = D.by_id[bid]
        r = rng(bid, "paths")
        for e in b.entrances:
            if e.get("kind") != "staircase":
                continue
            s = _stair_xy(b, e)
            if not s:
                continue
            x, y, ang = s
            a = math.radians(ang + r.uniform(-25, 25))
            pts, ok = [(x + 0.6 * math.cos(a), y + 0.6 * math.sin(a))], True
            for k in range(11):
                x += 1.3 * math.cos(a)
                y += 1.3 * math.sin(a)
                a += math.radians(r.uniform(-14, 14))
                if not (B.bounds[0] + 1 <= x <= B.bounds[2] - 1 and B.bounds[1] + 1 <= y <= B.bounds[3] - 1):
                    ok = False
                    break
                if _blocked(sf, x, y, 0.8, STOP):
                    break
                pts.append((x, y))
            if ok and len(pts) > 3:
                m.ribbon("soil", pts, 1.0 + r.uniform(-0.15, 0.3),
                         lambda xs, ys: ground(xs, ys) + 0.10, color="#a89877")

    # ---- parking barrier by the yard entrance: pedestal clear of the lane,
    #      a short arm lying parallel to it (an arm across the road would stand in the lane)
    for p in D.points.get("parking_entrance", ()):
        if p.get("cell") != cell:
            continue
        x, y = p["x"], p["y"]
        if not B.covers(Point(x, y)):
            continue
        ang = _road_dir(cell, x, y)
        if ang is None:
            continue
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        px = py = None
        for off in (2.6, 3.4, 4.2, 5.0, 5.8):     # first spot clear of road and buildings
            for sgn in (1, -1):
                bx, by = x - sa * sgn * off, y + ca * sgn * off
                if not _blocked(sf, bx, by, 0.3) and not _in_lane(L, bx, by, 0.2):
                    px, py = bx, by
                    break
            if px is not None:
                break
        if px is None:
            continue
        z = float(ground(px, py))
        m.box("concrete", (px, py, z + 0.5), (0.35, 0.35, 1.0), rot=ang, color="#b8b4aa")
        arm = 2.4                                 # lying arm along the lane edge, red tip at the end
        end = None
        for k in range(1, 9):
            qx, qy = px + ca * arm * k / 8, py + sa * arm * k / 8
            if _in_lane(L, qx, qy, 0.15) or _blocked(sf, qx, qy, 0.2):
                break
            end = (qx, qy)
        if end:
            m.box("metal", ((px + end[0]) / 2, (py + end[1]) / 2, z + 1.02),
                  (math.dist((px, py), end), 0.1, 0.1), rot=ang, color="#d9d5cc")
            m.box("metal", (end[0] - ca * 0.3, end[1] - sa * 0.3, z + 1.02),
                  (0.5, 0.11, 0.11), rot=ang, color="#b04a3a")


def place(cell):
    sf = _sf(cell)
    L = _lanes(cell)

    def z(x, y):
        return float(ground(x, y)) + _dz(sf, x, y)

    def ok(x, y):
        return not _blocked(sf, x, y, 0.25) and not _in_lane(L, x, y, 0.2)

    # ---- bench + bin + bike rack beside the busiest staircase doors
    for bid, ents in SEATS.items():
        b = D.by_id[bid]
        for ei, at in ents:
            e = next((e for e in b.entrances if e["edge"] == ei and abs(e["at"] - at) < 0.1), None)
            if not e:
                continue
            s = _stair_xy(b, e)
            if not s:
                continue
            x, y, ang = s
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            bx, by = x + ca * 2.0 + sa * 1.3, y + sa * 2.0 - ca * 1.3   # bench, a step aside of the door
            if ok(bx, by):
                yield "furniture/bench", bx, by, z(bx, by), ang, 1.0
            tx, ty = x + ca * 1.7 - sa * 1.6, y + sa * 1.7 + ca * 1.6   # bin on the other side
            if ok(tx, ty):
                yield "furniture/bin_steel", tx, ty, z(tx, ty), 0, 1.0
            rx, ry = x + ca * 3.6 + sa * 2.0, y + sa * 3.6 - ca * 2.0   # bike rack further out
            if ok(rx, ry):
                yield "furniture/bike_rack", rx, ry, z(rx, ry), ang + 90, 1.0

    # ---- waste containers on their pad beside the west staircases of бл.3
    bid, ei, at = CONTAINER_AT
    b = D.by_id[bid]
    e = next((e for e in b.entrances if e["edge"] == ei and abs(e["at"] - at) < 0.1), None)
    if e:
        s = _stair_xy(b, e)
        if s:
            x, y, ang = s
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            px, py = x + ca * 3.0, y + sa * 3.0
            if ok(px, py):
                ra = _road_dir(cell, px, py)
                ra = ang if ra is None else ra
                ca2, sa2 = math.cos(math.radians(ra)), math.sin(math.radians(ra))
                for i in (0, 1):
                    cx, cy = px + ca2 * 1.35 * i, py + sa2 * 1.35 * i
                    if ok(cx, cy):
                        yield "furniture/container", cx, cy, z(cx, cy), ra, 1.0
                r = rng(bid, "bags")
                for i in range(r.randint(1, 2)):                     # bags that did not fit
                    u, v = r.uniform(-0.5, 2.2), r.choice((-1.0, 1.0)) * r.uniform(0.7, 1.1)
                    bx2, by2 = px + ca2 * u + sa2 * v, py + sa2 * u - ca2 * v
                    if ok(bx2, by2):
                        yield "furniture/trashbag", bx2, by2, z(bx2, by2), r.uniform(0, 360), r.uniform(.8, 1.15)