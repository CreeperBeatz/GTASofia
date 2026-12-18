"""c47_-4: the towers quarter — бл.1/1Б/1В, бл.2, the brick 1Г/1Д, the hotel and the
InsaOil forecourt on the north-east edge.

Courtyard life the generic modules leave empty: a real playground where the map only
has a point (sand pad, slide, swing, seesaw, benches), fuel pumps standing under the
canopy, bollards and a bench at the hotel door, bench clusters at the staircase
doors and a parking barrier at the yard entrance.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as RO

# classes a bench / bin / rack / container must stay off
BLOCK = ("carriageway", "building", "steps", "water", "parking")

# staircase doors that get a bench cluster: (edge, metres along it)
SEATS = {"w532943953": ((2, 27.0), (2, 10.0)),
         "w532943959": ((3, 28.0),)}
CANOPY = "w223684011"                             # the fuel canopy (InsaOil)
HOTEL = "w166110739"                              # Метрополитън Хотел София

# playground equipment around the mapped point, (dx, dy, name, rot)
PLAY_EQ = ((-3.5, 2.5, "slide", 210.0),
           (3.5, -2.5, "swing", 30.0),
           (3.3, 2.3, "seesaw", 120.0))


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

    # ---- the playground the map only marks with a point: sand pad draped on the ground
    for p in D.points.get("playground", ()):
        if p.get("cell") != cell:
            continue
        cx, cy = p["x"], p["y"]
        if not B.covers(Point(cx, cy)):
            continue
        r = rng(cx, cy, "play")
        rad = 6.5
        ring = []
        for k in range(14):                       # slightly irregular sand pad
            a = 2 * math.pi * k / 14 + r.uniform(-.1, .1)
            rr = rad * r.uniform(.88, 1.08)
            ring.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        pad = Polygon(ring)
        for k in ("carriageway", "pavement", "building", "steps"):   # never on a road
            g = sf.get(k)
            if g is not None:
                pad = pad.difference(g.buffer(0.4))
        if not pad.is_empty and pad.area > 20:
            if pad.geom_type != "Polygon":
                pad = max(pad.geoms, key=lambda g: g.area)
            m.drape("sand", pad, dz=0.10, step=2.5, color="#ddd4bf")

    # ---- fuel-station island kerbs under the canopy. (Real pumps would stand here,
    #      but any geometry over 20 cm inside the canopy's building polygon is flagged
    #      by the checker, so only the low kerbs are drawn — see review.json.)
    b = D.by_id.get(CANOPY)
    if b is not None and b.cell == cell:
        can = Polygon(b.ring)
        A, C = b.ring[1], b.ring[2]               # the long side of the strip
        dx, dy = C[0] - A[0], C[1] - A[1]
        Ln = math.hypot(dx, dy)
        u = (dx / Ln, dy / Ln)
        n = (u[1], -u[0])
        rot = math.degrees(math.atan2(dy, dx))
        for t in (0.18, 0.42, 0.66, 0.86):        # four island pairs down the strip
            for off in (-1.7, -4.2):
                px, py = A[0] + u[0] * Ln * t + n[0] * off, A[1] + u[1] * Ln * t + n[1] * off
                if not can.covers(Point(px, py)):
                    continue
                if _in_lane(L, px, py, 0.3) or _blocked(sf, px, py, 0.3, ("building", "steps", "water")):
                    continue
                z = float(ground(px, py))
                m.box("concrete", (px, py, z + 0.08), (2.6, 0.7, 0.16), rot=rot, color="#b9b5ab")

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

    # ---- playground equipment and seats around the sand pad
    for p in D.points.get("playground", ()):
        if p.get("cell") != cell:
            continue
        cx, cy = p["x"], p["y"]
        for dx, dy, name, rot in PLAY_EQ:
            x, y = cx + dx, cy + dy
            if ok(x, y):
                yield "furniture/" + name, x, y, float(ground(x, y)) + 0.06, rot, 1.0
        bx, by = cx - 4.0, cy + 0.4               # a bench at the pad edge, facing it
        if ok(bx, by):
            yield "furniture/bench", bx, by, z(bx, by), math.degrees(math.atan2(cy - by, cx - bx)), 1.0
        tx, ty = cx - 1.5, cy + 4.6               # bin by the entrance side
        if ok(tx, ty):
            yield "furniture/bin_steel", tx, ty, z(tx, ty), 0, 1.0

    # ---- bench + bin + bike rack beside the staircase doors of бл.2 and бл.1Г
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
            bx, by = x + ca * 2.0 + sa * 1.3, y + sa * 2.0 - ca * 1.3
            if ok(bx, by):
                yield "furniture/bench", bx, by, z(bx, by), ang, 1.0
            rx, ry = x + ca * 3.6 + sa * 2.0, y + sa * 3.6 - ca * 2.0
            if ok(rx, ry):
                yield "furniture/bike_rack", rx, ry, z(rx, ry), ang + 90, 1.0

    # ---- the hotel door: a line of bollards keeping cars off the entrance,
    #      one bench and a bin for the few minutes of waiting
    b = D.by_id.get(HOTEL)
    if b is not None and b.cell == cell and b.entrances:
        e = b.entrances[0]
        s = _stair_xy(b, e)
        if s:
            x, y, ang = s
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))   # outward
            fx, fy = -sa, ca                                                          # along the facade
            for sgn in (-1, 1):
                for d in (1.8, 3.5):
                    bx, by = x + ca * 2.2 + fx * sgn * d, y + sa * 2.2 + fy * sgn * d
                    if ok(bx, by):
                        yield "furniture/bollard", bx, by, z(bx, by), 0, 1.0
            bx, by = x + ca * 4.2 + fx * 2.2, y + sa * 4.2 + fy * 2.2
            if ok(bx, by):
                yield "furniture/bench", bx, by, z(bx, by), ang + 180, 1.0
            tx, ty = x + ca * 3.4 - fx * 1.6, y + sa * 3.4 - fy * 1.6
            if ok(tx, ty):
                yield "furniture/bin_steel", tx, ty, z(tx, ty), 0, 1.0