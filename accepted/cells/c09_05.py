"""c09_05: the slab-block quarter between Pirinski prohod, Rodopski izvor and Gramada.

Courtyard life the generic modules leave empty: worn desire lines from the stair doors,
benches and bike racks at the stairwells, playground edges, small fenced house gardens
with clothes lines, parking barriers at the three entrances, a table-tennis table on the
recreation ground.
"""
import math
import shapely
from shapely.geometry import Polygon, Point, LineString, MultiPoint, box
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box

BLOCK = ("carriageway", "pavement", "building", "parking", "playground", "steps", "tram_bed")

SLABS = ("w166218060", "w166218141", "w166218204", "w166218263", "w166218399", "w166215394", "w307153153", "w1324610858")
HOUSES = ("w313320283", "w313320287", "w313321451", "w313321456", "w313321459")
LAUNDRY = ["#d8d2c2", "#b9c3c8", "#c8a99a", "#a9b5a0", "#cfc4a8", "#8f9aa5", "#c9b8b0"]


def _sf(cell):
    return surfaces(cell)


def _blocked(sf, x, y, pad=0.0):
    p = Point(x, y) if pad <= 0 else Point(x, y).buffer(pad, quad_segs=8)
    for k in BLOCK:
        g = sf.get(k)
        if g is not None and (g.covers(Point(x, y)) if pad <= 0 else g.intersects(p)):
            return True
    return False


def _road_dir(cell, x, y):
    """direction (deg) of the nearest vehicle road at (x, y)"""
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


def _stair_xy(b, e):
    """(x, y, outward normal deg) of a doorway at edge e['edge'], e['at'] metres along it"""
    R = b.ring
    i = e["edge"]
    p, q = R[i], R[(i + 1) % len(R)]
    L = math.dist(p, q)
    if L < 0.2:
        return None
    d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    n = (d[1], -d[0])                       # ring is ccw -> n points out
    x, y = p[0] + d[0] * e["at"], p[1] + d[1] * e["at"]
    return x, y, math.degrees(math.atan2(n[1], n[0]))


def build(cell, m, lod):
    if lod > 0:
        return
    sf = _sf(cell)
    B = box(*D.cells[cell]["bounds"])

    # ---- worn desire lines: dirt ribbons from every stair door across the grass
    for b in D.buildings:
        if b.cell != cell or b.id not in SLABS:
            continue
        r = rng(b.id, "paths")
        for e in b.entrances:
            if e.get("kind") != "staircase":
                continue
            s = _stair_xy(b, e)
            if not s:
                continue
            x, y, ang = s
            a = math.radians(ang + r.uniform(-25, 25))
            pts, ok = [(x + 0.5 * math.cos(a), y + 0.5 * math.sin(a))], True
            for k in range(11):
                x += 1.3 * math.cos(a)
                y += 1.3 * math.sin(a)
                a += math.radians(r.uniform(-14, 14))
                if not (B.bounds[0] + 1 <= x <= B.bounds[2] - 1 and B.bounds[1] + 1 <= y <= B.bounds[3] - 1):
                    ok = False
                    break
                if _blocked(sf, x, y, 0.8):
                    break
                pts.append((x, y))
            if ok and len(pts) > 3:
                m.ribbon("soil", pts, 1.0 + r.uniform(-0.15, 0.3),
                         lambda xs, ys: ground(xs, ys) + 0.03, color="#a89877")

    # ---- small fenced house gardens: low wire fence, clothes line, sometimes a sandbox
    for b in D.buildings:
        if b.cell != cell or b.id not in HOUSES:
            continue
        r = rng(b.id, "garden")
        fp = Polygon(b.ring)
        c = fp.centroid
        ang = _road_dir(cell, c.x, c.y) or 0.0
        # plot: footprint pushed 4-5.5 m out, but never onto road / pavement / paths
        plot = fp.buffer(r.uniform(4.0, 5.5)).intersection(B)
        for k in ("carriageway", "pavement", "building", "path_paved", "path_unpaved", "parking", "playground"):
            g = sf.get(k)
            if g is not None:
                plot = plot.difference(g.buffer(0.6))
        if plot.is_empty or plot.area < 25:
            continue
        if plot.geom_type != "Polygon":
            plot = max(plot.geoms, key=lambda g: g.area)
        ring = list(plot.exterior.coords)[:-1]
        n = max(8, len(ring))
        # fence: posts every ~2.2 m, wire between the ones that are clear of road/pavement
        L = LineString(ring + [ring[0]]).length
        step = 2.2
        cnt = max(6, int(L / step))
        posts, gaps = [], []
        for k in range(cnt):
            q = shapely.line_interpolate_point(LineString(ring + [ring[0]]), L * k / cnt)
            near_road = any(sf.get(kk) is not None and sf[kk].buffer(0.3).covers(q)
                            for kk in ("carriageway", "pavement", "path_paved", "path_unpaved", "parking", "building", "playground"))
            posts.append((q.x, q.y, not near_road))
        z0 = {i: float(ground(x, y)) for i, (x, y, _) in enumerate(posts)}
        run = []
        for i in range(cnt):
            x, y, okp = posts[i]
            if okp:
                run.append(i)
            else:
                if len(run) > 1:
                    _fence_run(m, posts, run)
                run = []
        if len(run) > 1:
            _fence_run(m, posts, run)

        # clothes line on the side away from the road
        back = ang + 180.0
        ca, sa = math.cos(math.radians(back)), math.sin(math.radians(back))
        side = (-sa, ca)
        pa = (c.x + ca * 3.0, c.y + sa * 3.0)
        if plot.contains(Point(pa)) and not _blocked(sf, pa[0], pa[1]):
            p1 = (pa[0] - side[0] * 2.8, pa[1] - side[1] * 2.8)
            p2 = (pa[0] + side[0] * 2.8, pa[1] + side[1] * 2.8)
            _clothesline(m, p1, p2, r)
        # a sandbox in the bigger gardens
        if plot.area > 60 and r.random() < 0.7:
            sb = plot.representative_point()
            sx = sb.x + side[0] * 2.0
            sy = sb.y + side[1] * 2.0
            if plot.contains(Point(sx, sy)) and not _blocked(sf, sx, sy):
                _sandbox(m, sx, sy, 2.4, r.uniform(0, 40))

    # ---- parking barriers at the three entrances, set beside the lane, never through a building
    for p in D.points.get("parking_entrance", ()):
        if p.get("cell") != cell:
            continue
        x, y = p["x"], p["y"]
        if not B.covers(Point(x, y)) or _blocked(sf, x, y, 0.3):
            continue
        ang = _road_dir(cell, x, y)
        if ang is None:
            continue
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        # stand the box just to one side of the entrance
        px = py = None
        for sgn in (1, -1):
            bx, by = x - sa * sgn * 2.6, y + ca * sgn * 2.6
            if not _blocked(sf, bx, by, 0.3):
                px, py = bx, by
                break
        if px is None:
            continue
        z = float(ground(px, py))
        m.box("concrete", (px, py, z + 0.5), (0.35, 0.35, 1.0), rot=ang, color="#b8b4aa")     # pedestal
        arm = 3.4
        for k in range(1, 9):                                      # shorten before a building
            if _blocked(sf, px + ca * arm * k / 8, py + sa * arm * k / 8):
                arm = arm * (k - 1) / 8
                break
        if arm > 1.0:
            m.box("metal", (px + ca * arm / 2, py + sa * arm / 2, z + 1.02), (arm, 0.1, 0.1), rot=ang, color="#d9d5cc")
            m.box("metal", (px + ca * (arm - 0.3), py + sa * (arm - 0.3), z + 1.02), (0.5, 0.11, 0.11), rot=ang, color="#b04a3a")
        for s in (-1.3, 1.3):
            bx, by = px - sa * s * 1.2, py + ca * s * 1.2
            if not _blocked(sf, bx, by, 0.2):
                m.tube("metal", [(bx, by, float(ground(bx, by)) - 0.1), (bx, by, float(ground(bx, by)) + 0.85)], 0.06, color="#8a8f93")

    # ---- table-tennis table on the recreation ground by the Gramada benches
    for a in D.in_cell("areas", cell):
        if a["kind"] != "landuse=recreation_ground":
            continue
        poly = Polygon(a["ring"], a.get("holes") or ())
        c = poly.centroid
        if not poly.covers(c):
            continue
        z = float(ground(c.x, c.y))
        ang = 25.0
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        m.box("concrete", (c.x, c.y, z + 0.72), (2.74, 1.525, 0.08), rot=ang, color="#7f8c90")   # top
        for s in (-0.9, 0.9):
            lx, ly = c.x - sa * s, c.y + ca * s
            m.box("concrete", (lx, ly, z + 0.36), (0.15, 1.2, 0.72), rot=ang, color="#9a968c")   # legs
        m.box("metal", (c.x, c.y, z + 0.91), (0.02, 1.525, 0.16), rot=ang, color="#3f4a4e")      # net


def _fence_run(m, posts, run):
    """posts: [(x, y, ok)], run: indices -> wooden posts + two thin wires"""
    pts = [(posts[i][0], posts[i][1]) for i in run]
    for (x, y) in pts:
        z = float(ground(x, y))
        m.tube("wood", [(x, y, z - 0.15), (x, y, z + 1.05)], 0.035, sides=5, color="#7a6a52")
    for h in (0.5, 0.95):
        zs = [float(ground(x, y)) + h for (x, y) in pts]
        m.tube("metal", [(x, y, zz) for (x, y), zz in zip(pts, zs)], 0.02, sides=4, color="#6e6a62", caps=False)


def _clothesline(m, p1, p2, r):
    """two steel poles, a sagging wire, a few muted sheets of laundry"""
    for (x, y) in (p1, p2):
        z = float(ground(x, y))
        m.tube("metal", [(x, y, z - 0.1), (x, y, z + 2.3)], 0.035, color="#9aa0a4")
    z1, z2 = float(ground(*p1)) + 2.25, float(ground(*p2)) + 2.25
    n = 6
    pts = [(p1[0] + (p2[0] - p1[0]) * t / n, p1[1] + (p2[1] - p1[1]) * t / n,
            z1 + (z2 - z1) * t / n - 0.12 * math.sin(math.pi * t / n)) for t in range(n + 1)]
    m.tube("metal", pts, 0.006, sides=4, color="#777", caps=False)
    for k in range(r.randint(2, 4)):
        t = r.uniform(0.15, 0.85)
        x = p1[0] + (p2[0] - p1[0]) * t
        y = p1[1] + (p2[1] - p1[1]) * t
        z = z1 + (z2 - z1) * t - 0.12 * math.sin(math.pi * t)
        w, h = r.uniform(0.5, 0.75), r.uniform(0.6, 0.85)
        a = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
        ca, sa = math.cos(a + math.pi / 2), math.sin(a + math.pi / 2)
        col = r.choice(LAUNDRY)
        m.quad("fabric",
               (x - ca * w / 2, y - sa * w / 2, z), (x + ca * w / 2, y + sa * w / 2, z),
               (x + ca * w / 2, y + sa * w / 2, z - h), (x - ca * w / 2, y - sa * w / 2, z - h), col)


def _sandbox(m, x, y, size, ang):
    """wooden frame with sand inside, sitting on the ground"""
    z = float(ground(x, y))
    s = size / 2
    r = math.radians(ang)
    ca, sa = math.cos(r), math.sin(r)
    cor = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in ((-s, -s), (s, -s), (s, s), (-s, s))]
    for i in range(4):
        p, q = cor[i], cor[(i + 1) % 4]
        m.box("wood", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z + 0.16),
              (math.dist(p, q), 0.06, 0.32), rot=math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), color="#8a6f4e")
    m.polygon("sand", cor, z + 0.05)


def place(cell):
    sf = _sf(cell)
    z = lambda x, y, dz=0.06: float(ground(x, y)) + dz

    def ok(x, y):
        return not _blocked(sf, x, y)

    # benches facing the big east playground (between bl. 17 and bl. 16)
    for (x, y, rot) in ((97.0, -477.0, 250), (103.5, -475.5, 275), (94.5, -488.5, 120), (108.0, -490.0, 90)):
        if ok(x, y):
            yield "furniture/bench", x, y, z(x, y), rot, 1.0
    # bike racks + a bench at the busiest stairwells of the slabs
    B = box(*D.cells[cell]["bounds"])
    for bid in SLABS[:3]:
        b = D.by_id[bid]
        for e in b.entrances:
            s = _stair_xy(b, e)
            if not s:
                continue
            x, y, ang = s
            bx, by = x + 2.2 * math.cos(math.radians(ang)), y + 2.2 * math.sin(math.radians(ang))
            if B.covers(Point(bx, by).buffer(1.5)) and ok(bx, by):
                yield "furniture/bike_rack", bx, by, z(bx, by), ang, 1.0
                break
    # two bins by the west playground
    for (x, y) in ((14.5, -481.0), (4.0, -490.5)):
        if ok(x, y):
            yield "furniture/bin_steel", x, y, z(x, y), 0, 1.0