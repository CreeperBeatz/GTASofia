"""Cell c-2_15 (Fakulteta Southwest, the self-built village fringe by the wood):
hand-made ground details the map data does not carry - worn earth paths from each
gate to the lane, low front-yard walls / wire fences, clothes lines, gravel pads in
front of the garage doors, the trodden track into the southern wood, plus the street
lamps 323-та has none of its own and a few garden trees, benches and bins.
Nothing here stands in a traffic lane; everything is clipped to the cell box.
"""
import math
import shapely
import shapely.affinity
from shapely.geometry import Point, LineString, box as shbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- sizes (m) ------------------------------------------------------------------
PATH_W = (0.9, 1.4)        # worn door-to-lane path width, per house
PATH_DZ = 0.02             # unpaved path sits just below the grass
TRACK_W = 1.6              # the wood track
FENCE_H = 0.95             # low front-yard wall
WALL_T = 0.16
COP_T = 0.06
WIRE_H = 1.05              # wire fence posts
CLOTH_H = 2.05             # clothes-line poles
LINE_SAG = 0.12
PAD = (4.6, 3.2)           # gravel pad in front of a garage door
LAMP_STEP = 46.0           # metre spacing of the concrete poles on 323-та
LAMP_SCALE = 1.3           # 10 m pole on a 7.4 m model, like the real ones here
DZ = {"pavement": 0.13, "path_paved": 0.13, "grass": 0.06, "yard": 0.06, "wood": 0.06}

# buildings the overrides turn into houses (kind "yes" farm houses of the village)
HOUSE_X = {"w424526879", "w424601247", "w424601246", "w424601241", "w424526877",
           "w424599290", "w424601235", "w424601016", "w424601224", "w424599287",
           "w424526872", "w424601233", "w424526874", "w424526875",
           "w424602685", "w424602689", "w424526870", "w424526878", "w424601024", "w424599282"}

CLOTH = ["#b9c0c6", "#c9b8a4", "#a4b0a0", "#c4c0b2", "#93a0ab", "#b5a48e", "#a8938b"]
COP = "#b3aea2"
WIRE = "#75786f"
POST = "#6b6f66"

_C = {}


def _ctx(cell):
    """surfaces, cell box and the two vehicle roads of this cell, once per run."""
    if cell not in _C:
        roads = [(LineString(r["pts"]), r.get("width") or 5.0, r["kind"])
                 for r in D.in_cell("roads", cell) if r["kind"] in ("residential", "service") and len(r["pts"]) > 1]
        _C[cell] = (surfaces(cell), cell_box(cell), roads)
    return _C[cell]


def _drape(m, mat, g, dz, step):
    for geom in getattr(g, "geoms", [g]):
        if geom is not None and not geom.is_empty and shapely.area(geom) > 0.4:
            m.drape(mat, geom, dz, step)


def _cls(sf, x, y, kinds):
    pt = Point(x, y)
    for k in kinds:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt):
            return k
    return None


def _dir_at(ln, pt):
    """unit direction of the road line at the point nearest pt."""
    loc = shapely.line_locate_point(ln, pt)
    a = shapely.line_interpolate_point(ln, max(0, loc - 1.5))
    b = shapely.line_interpolate_point(ln, min(ln.length, loc + 1.5))
    dx, dy = b.x - a.x, b.y - a.y
    L = math.hypot(dx, dy) or 1.0
    return dx / L, dy / L


def _door(b, road_line):
    """(door point, outward unit, angle deg) at the wall edge facing the nearest road."""
    ring = b["ring"]
    best, bd = None, 1e18
    for e in b.get("edges") or []:
        i = e["i"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        d = shapely.distance(Point(m), road_line)
        if d < bd:
            nx, ny = e.get("normal") or (0, 0)
            n = math.hypot(nx, ny) or 1.0
            best, bd = (m, (nx / n, ny / n), math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))), d
    if best is None:
        return None
    m, n, ang = best
    return (m[0] + n[0] * 0.25, m[1] + n[1] * 0.25), n, ang, bd


def _path(m, sf, cell_box_, door, nrm, road_line, wid, r):
    """worn earth path: door -> a slight jog -> the lane edge, clipped off hard surfaces."""
    q = nearest_points(Point(*door), road_line)[1]
    end = (q.x + nrm[0] * 0.7, q.y + nrm[1] * 0.7)
    mid = ((door[0] + end[0]) / 2 - nrm[1] * r.uniform(-0.9, 0.9),
           (door[1] + end[1]) / 2 + nrm[0] * r.uniform(-0.9, 0.9))
    g = LineString([door, mid, end]).buffer(wid / 2, cap_style=1, join_style=2).intersection(cell_box_)
    for k in ("building", "carriageway", "pavement", "path_paved", "tram_bed", "water"):
        if sf.get(k) is not None:
            g = g.difference(sf[k])
    if shapely.area(g) > 0.5:
        _drape(m, "soil", g, PATH_DZ, 2.5)


def _front_wall(m, sf, cell_box_, b, road_line, r):
    """low plastered wall (or wire fence) along the front plot line, gate gap at the path."""
    ring = b["ring"]
    # the plot line: through the ring corner nearest the road, along the road direction
    ctr = Point(sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring))
    near = nearest_points(ctr, road_line)[1]
    v = min(ring, key=lambda p: (p[0] - near.x) ** 2 + (p[1] - near.y) ** 2)
    dx, dy = _dir_at(road_line, ctr)
    wire = r.random() < .4
    HARD = ("building", "carriageway", "pavement", "path_paved", "water")

    def clear(a, bpt):
        """True when nothing hard stands between the two points (sampled every .6 m)."""
        n = max(2, int(math.dist(a, bpt) / .6))
        for k in range(n + 1):
            t = k / n
            x, y = a[0] + (bpt[0] - a[0]) * t, a[1] + (bpt[1] - a[1]) * t
            if _cls(sf, x, y, HARD) or R.in_lane(x, y, margin=.2):
                return False
        return True

    for s in (1, -1):
        u0, u1 = s * r.uniform(1.4, 2.0), s * r.uniform(5.5, 8.0)
        a = (v[0] + dx * u0, v[1] + dy * u0)
        bpt = (v[0] + dx * u1, v[1] + dy * u1)
        if not clear(a, bpt):
            continue
        ang = math.degrees(math.atan2(dy, dx))
        cx, cy = (a[0] + bpt[0]) / 2, (a[1] + bpt[1]) / 2
        ln = math.dist(a, bpt)
        zg = ground(cx, cy)
        if wire:
            npost = max(2, int(ln / 2.4) + 1)
            for k in range(npost):
                t = k / (npost - 1)
                px, py = a[0] + (bpt[0] - a[0]) * t, a[1] + (bpt[1] - a[1]) * t
                m.tube("metal", [(px, py, ground(px, py) - .1), (px, py, ground(px, py) + WIRE_H)], .032, 5, POST)
            for zh in (0.68, 0.98):
                m.tube("metal", [(a[0], a[1], zg + zh), (bpt[0], bpt[1], zg + zh)], .012, 4, WIRE)
        else:
            m.box("concrete", (cx, cy, zg + FENCE_H / 2 - .18), (ln, WALL_T, FENCE_H), ang, "#c2bcae")
            m.box("concrete", (cx, cy, zg + FENCE_H - .18 + COP_T / 2), (ln, WALL_T + COP_T, COP_T), ang, COP)


def _clothes(m, sf, door, road_dir, r):
    """two poles and a sagging line with a few shirts, in the side yard."""
    side = (road_dir[1], -road_dir[0])
    s = r.choice((1, -1))
    px, py = door[0] + side[0] * s * r.uniform(2.0, 3.2), door[1] + side[1] * s * r.uniform(2.0, 3.2)
    if _cls(sf, px, py, ("building", "carriageway", "pavement", "path_paved", "water")) or R.in_lane(px, py):
        return
    ang = math.degrees(math.atan2(road_dir[1], road_dir[0]))
    dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    z = ground(px, py)
    pts = []
    for t in (-2.6, 2.6):
        qx, qy = px + dx * t, py + dy * t
        if _cls(sf, qx, qy, ("building", "carriageway")) or R.in_lane(qx, qy):
            return
        m.tube("metal", [(qx, qy, ground(qx, qy) - .1), (qx, qy, ground(qx, qy) + CLOTH_H)], .035, 5, "#8f8b82")
        pts.append((qx, qy, ground(qx, qy) + CLOTH_H))
    m.tube("metal", [pts[0], ((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2,
                              (pts[0][2] + pts[1][2]) / 2 - LINE_SAG), pts[1]], .011, 4, "#9a968c")
    for t in r.sample([.22, .4, .58, .78], r.randint(2, 3)):
        lx = pts[0][0] + (pts[1][0] - pts[0][0]) * t
        ly = pts[0][1] + (pts[1][1] - pts[0][1]) * t
        lz = (pts[0][2] + pts[1][2]) / 2 - LINE_SAG * (1 - abs(2 * t - 1) ** 2) * 2 + LINE_SAG * .5
        w = r.uniform(.55, .8)
        c = r.choice(CLOTH)
        m.quad("fabric", (lx - dx * w / 2, ly - dy * w / 2, lz), (lx + dx * w / 2, ly + dy * w / 2, lz),
               (lx + dx * w / 2.4 + dy * .05, ly + dy * w / 2.4 - dx * .05, lz - r.uniform(.8, 1.1)),
               (lx - dx * w / 2.4 + dy * .05, ly - dy * w / 2.4 - dx * .05, lz - r.uniform(.8, 1.1)), c)


def _gravel_pad(m, sf, cell_box_, door, nrm, ang):
    """the trodden gravel in front of a garage / shed door."""
    cx, cy = door[0] + nrm[0] * (PAD[1] / 2 + .3), door[1] + nrm[1] * (PAD[1] / 2 + .3)
    g = shbox(-PAD[0] / 2, -PAD[1] / 2, PAD[0] / 2, PAD[1] / 2)
    g = shapely.affinity.rotate(g, ang, origin=(0, 0))
    g = shapely.affinity.translate(g, cx, cy).intersection(cell_box_)
    for k in ("building", "carriageway", "pavement", "path_paved"):
        if sf.get(k) is not None:
            g = g.difference(sf[k])
    if shapely.area(g) > 1.0:
        _drape(m, "gravel", g, 0.05, 2.0)


def build(cell, m, lod):
    if lod > 0:
        return                                     # the far view keeps the plain ground
    sf, cb, roads = _ctx(cell)
    houses, garages = [], []
    for b in D.in_cell("buildings", cell):
        (houses if b["id"] in HOUSE_X else garages).append(b)

    # worn paths from every gate to the lane
    for b in houses:
        r = rng(b["id"], "yard")
        ln, w, _ = min(roads, key=lambda t: shapely.distance(Point(b["centre"]), t[0]))
        dd = _door(b, ln)
        if dd is None or dd[3] > 26:
            continue
        door, nrm, ang, _d = dd
        _path(m, sf, cb, door, nrm, ln, r.uniform(*PATH_W), r)
        if dd[3] < 16 and r.random() < .5:
            _front_wall(m, sf, cb, b, ln, rng(b["id"], "fence"))
        if r.random() < .3:
            dx, dy = _dir_at(ln, Point(*door))
            _clothes(m, sf, door, (dx, dy), r)

    # gravel pads at the garage and shed doors
    for b in garages:
        r = rng(b["id"], "pad")
        if r.random() > .75:
            continue
        ln, w, _ = min(roads, key=lambda t: shapely.distance(Point(b["centre"]), t[0]))
        dd = _door(b, ln)
        if dd is None or dd[3] > 20:
            continue
        door, nrm, ang, _d = dd
        _gravel_pad(m, sf, cb, door, nrm, ang)

    # the trodden track from the last houses south into the wood, out to the lone shed
    track = LineString([(-2055.5, 1511.0), (-2072, 1503.5), (-2091, 1497.0), (-2113, 1490.0),
                        (-2136, 1484.5), (-2159, 1479.5), (-2179, 1476.0), (-2193.0, 1474.6)])
    g = track.buffer(TRACK_W / 2, cap_style=2, join_style=2).intersection(cb)
    for k in ("building", "carriageway", "pavement", "path_paved", "water"):
        if sf.get(k) is not None:
            g = g.difference(sf[k])
    _drape(m, "soil", g, PATH_DZ, 3.0)


# ---------------------------------------------------------------- props
def place(cell):
    sf, cb, roads = _ctx(cell)
    ln, w, kind = roads[0]
    # street lamps: concrete poles like the real h=10 ones on the neighbouring cells
    for i, road in enumerate(roads):
        ln, w, kind = road
        s = 12.0 if kind == "residential" else ln.length * .45
        while s < ln.length - 4:
            q = ln.interpolate(s)
            q2 = ln.interpolate(min(s + 1, ln.length))
            ang = math.atan2(q2.y - q.y, q2.x - q.x)
            for sgn in (1, -1):
                px = q.x - math.sin(ang) * sgn * (w / 2 + 1.0)
                py = q.y + math.cos(ang) * sgn * (w / 2 + 1.0)
                c = _cls(sf, px, py, ("pavement", "path_paved", "grass", "yard", "path_unpaved"))
                if c and not shapely.covers(sf.get("building") or shapely.GeometryCollection(), Point(px, py)):
                    if R.in_lane(px, py):
                        px, py = R.push_out(px, py, gap=.8) or (px, py)
                    yield "lights/lamp_conc", round(px, 2), round(py, 2), round(ground(px, py) + DZ.get(c, 0), 2), \
                          round(math.degrees(math.atan2(q.y - py, q.x - px)), 1), LAMP_SCALE
                    break
            s += LAMP_STEP

    # bench + bin where the wood track leaves the village
    bx, by = -2057.5, 1512.5
    yield "furniture/bench", bx, by, round(ground(bx, by) + .06, 2), 15.0, 1.0
    yield "furniture/bin_steel", bx + 1.6, by + .7, round(ground(bx + 1.6, by + .7) + .06, 2), 200.0, 1.0

    # waste point by the service road at the east end
    for k, (cx, cy, rot) in enumerate(((-2027.6, 1549.0, 90.0), (-2028.9, 1548.2, 95.0), (-2030.1, 1547.6, 88.0))):
        if not R.in_lane(cx, cy) and not shapely.covers(sf.get("building") or shapely.GeometryCollection(), Point(cx, cy)):
            yield "furniture/container_green" if k == 0 else "furniture/bin_steel", \
                  cx, cy, round(ground(cx, cy) + .06, 2), rot, 1.0

    # garden trees and shrubs around the houses
    for b in D.in_cell("buildings", cell):
        if b["id"] not in HOUSE_X:
            continue
        r = rng(b["id"], "garden")
        ln, w, _ = min(roads, key=lambda t: shapely.distance(Point(b["centre"]), t[0]))
        dd = _door(b, ln)
        if dd is None:
            continue
        door, nrm, ang, _d = dd
        if r.random() < .4:                                  # one fruit tree in the front yard
            t = r.uniform(2.2, 4.0) * r.choice((1, -1))
            tx = door[0] + nrm[1] * t + nrm[0] * r.uniform(1.0, 2.5)
            ty = door[1] - nrm[0] * t + nrm[1] * r.uniform(1.0, 2.5)
            if not shapely.covers(sf.get("building") or shapely.GeometryCollection(), Point(tx, ty)) \
               and not R.in_lane(tx, ty) and _cls(sf, tx, ty, ("grass", "yard", "wood")):
                yield "trees/fruit", round(tx, 2), round(ty, 2), round(ground(tx, ty) + .06, 2), \
                      round(r.uniform(0, 360), 1), round(r.uniform(.6, .85), 3)
        if r.random() < .45:                                 # shrubs along the front wall
            for _ in range(r.randint(1, 2)):
                t = r.uniform(-3.5, 3.5)
                sx = door[0] + nrm[1] * t + nrm[0] * r.uniform(.6, 1.2)
                sy = door[1] - nrm[0] * t + nrm[1] * r.uniform(.6, 1.2)
                if not shapely.covers(sf.get("building") or shapely.GeometryCollection(), Point(sx, sy)) \
                   and not R.in_lane(sx, sy) and _cls(sf, sx, sy, ("grass", "yard")):
                    yield r.choice(("trees/shrub", "trees/shrub_b")), round(sx, 2), round(sy, 2), \
                          round(ground(sx, sy) + .06, 2), round(r.uniform(0, 360), 1), round(r.uniform(.8, 1.3), 3)