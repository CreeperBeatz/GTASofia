"""c14_-10: the edge-of-Sofia strip between the Околовръстен frontage and the trunk ramp.

What the generic modules leave empty, and what is really here:
- a parking row of cars in front of shop 79 (Околовръстен 79, "Sky-R") on the paved plaza,
- a concrete apron, containers, trash bags and a van in the garage cluster,
- small fenced house gardens with clothes lines (four houses along the frontage),
- benches and a worn spur at the pond's north bank,
- two bollards marking the yard gate at the west cell edge.
Everything is placed off the traffic lanes and off the building footprints.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces

GARAGES = ("w1416891564", "w1416891565", "w1285888175", "w1285888191", "w1285888184",
           "w1285888180", "w1285888182", "w1285888179", "w444010653", "w1285888176",
           "w1285888183", "w1285888181")
HOUSES = ("m2101316590", "w1285888173", "w1285888172", "w1285888174")
SHOP79 = "w426583567"
LAUNDRY = ["#d8d2c2", "#b9c3c8", "#c8a99a", "#a9b5a0", "#cfc4a8", "#8f9aa5"]
KEEP_CLEAR = ("carriageway", "pavement", "building", "path_paved", "water")


def _sf(cell):
    return surfaces(cell)


def _z_of(sf, x, y, over=None):
    """standing height: on the plaza pavement, on the yard, or on grass"""
    if over is not None:
        return float(ground(x, y)) + over
    for k, dz in (("pavement", 0.13), ("path_paved", 0.13), ("yard", 0.08), ("industrial", 0.10)):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)):
            return float(ground(x, y)) + dz
    return float(ground(x, y)) + 0.06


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
    m.tube("metal", pts, 0.006, sides=4, color="#777777", caps=False)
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


def _away_from_road(x, y):
    """direction (deg) from the nearest vehicle road point towards (x, y), i.e. the garden side"""
    best, bd = 0.0, 1e18
    for r in D.in_cell("roads", "c14_-10"):
        if r["kind"] not in ("residential", "service", "unclassified") or len(r["pts"]) < 2:
            continue
        q = nearest_points(Point(x, y), LineString(r["pts"]))[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd:
            bd = d
            best = math.degrees(math.atan2(y - q.y, x - q.x))
    return best


def build(cell, m, lod):
    if lod > 1:
        return
    sf = _sf(cell)
    B = box(*D.cells[cell]["bounds"])

    # ---- concrete apron around the garage cluster (2 cm over the terrain's yard coat)
    apron = shapely.union_all([Polygon(D.by_id[i].ring).buffer(2.2, quad_segs=6) for i in GARAGES])
    apron = apron.intersection(B)
    for k in ("carriageway", "pavement", "path_paved", "water"):
        g = sf.get(k)
        if g is not None:
            apron = apron.difference(g.buffer(0.2))
    if not apron.is_empty:
        m.drape("concrete", apron, 0.10, 4, color="#b5b1a7")

    # ---- worn spur from the bank path down to the pond edge
    m.ribbon("soil", [(1090.3, -3564.3), (1094.0, -3567.5), (1098.0, -3571.0)], 1.0,
             lambda xs, ys: ground(xs, ys) + 0.10, color="#a89877")

    if lod > 0:
        return

    # ---- house gardens: low wire fence + clothes line on the side away from the road
    for bid in HOUSES:
        b = D.by_id[bid]
        rr = rng(bid, "garden")
        fp = Polygon(b.ring)
        c = fp.centroid
        plot = fp.buffer(rr.uniform(4.0, 5.5)).intersection(B)
        for k in ("carriageway", "pavement", "building", "path_paved", "water"):
            g = sf.get(k)
            if g is not None:
                plot = plot.difference(g.buffer(0.6))
        if plot.is_empty or plot.area < 25:
            continue
        if plot.geom_type != "Polygon":
            plot = max(plot.geoms, key=lambda g: g.area)
        ring = list(plot.exterior.coords)[:-1]
        L = LineString(ring + [ring[0]]).length
        cnt = max(6, int(L / 2.2))
        ringl = LineString(ring + [ring[0]])
        posts = []
        for k in range(cnt):
            q = shapely.line_interpolate_point(ringl, L * k / cnt)
            near_road = any(sf.get(kk) is not None and sf[kk].buffer(0.5).covers(q)
                            for kk in ("carriageway", "pavement", "path_paved", "building", "water"))
            posts.append((q.x, q.y, not near_road))
        run = []
        for i in range(cnt):
            if posts[i][2]:
                run.append(i)
            else:
                if len(run) > 1:
                    _fence_run(m, posts, run)
                run = []
        if len(run) > 1:
            _fence_run(m, posts, run)

        back = _away_from_road(c.x, c.y)
        ca, sa = math.cos(math.radians(back)), math.sin(math.radians(back))
        side = (-sa, ca)
        # push the line past the back wall of the house, into the garden
        ray = LineString([(c.x, c.y), (c.x + ca * 40, c.y + sa * 40)])
        hit = ray.intersection(fp)
        d = hit.length if hit.geom_type in ("LineString", "MultiLineString") else 0.0
        pa = (c.x + ca * (d + 1.8), c.y + sa * (d + 1.8))
        p1 = (pa[0] - side[0] * 2.4, pa[1] - side[1] * 2.4)
        p2 = (pa[0] + side[0] * 2.4, pa[1] + side[1] * 2.4)
        if (plot.contains(Point(pa)) and plot.contains(Point(p1)) and plot.contains(Point(p2))
                and not any(sf.get(k) is not None and sf[k].covers(Point(pa)) for k in KEEP_CLEAR)):
            _clothesline(m, p1, p2, rr)

    # ---- a few trash bags and a broken pallet corner by the biggest garages
    for (x, y) in ((1186.0, -3512.5), (1180.5, -3503.0), (1191.0, -3499.0)):
        if not any(sf.get(k) is not None and sf[k].covers(Point(x, y)) for k in ("carriageway", "pavement", "building", "water")):
            z = float(ground(x, y)) + 0.10
            m.revolve("plastic", [(0.05, 0.0), (0.28, 0.05), (0.34, 0.35), (0.2, 0.62), (0.05, 0.66)],
                      (x, y, z), sides=8, color="#3a3d40")


def place(cell):
    sf = _sf(cell)
    b = D.by_id[SHOP79]
    R = b.ring
    p0, p1 = R[0], R[1]                                    # the 40 m facade edge, facing the frontage road
    L = math.dist(p0, p1)
    u = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)
    n = (u[1], -u[0])                                      # ring is ccw -> n points out, to the road side
    if n[0] * -1 < 0:                                      # make sure n points south-west, toward the road
        n = (-n[0], -n[1])
    rot = math.degrees(math.atan2(u[1], u[0]))
    # parallel parking row on the plaza, 6.2 m out from the wall
    for t in (4.0, 8.8, 13.6, 18.4, 23.2, 28.0, 32.8, 37.0):
        x, y = p0[0] + u[0] * t + n[0] * 6.2, p0[1] + u[1] * t + n[1] * 6.2
        if 1002 < x < 1198 and -3598 < y < -3402:
            yield "vehicles/hatch", x, y, _z_of(sf, x, y), rot + 180, 1.0
    # shop 81: a short row of cars in front, on the yard side
    b8 = D.by_id["w426583568"]
    q0, q1 = b8.ring[5], b8.ring[6]
    L8 = math.dist(q0, q1)
    v = ((q1[0] - q0[0]) / L8, (q1[1] - q0[1]) / L8)
    nv = (v[1], -v[0])
    if nv[1] > 0:
        nv = (-nv[0], -nv[1])
    rot8 = math.degrees(math.atan2(v[1], v[0]))
    for t in (5.0, 10.0, 15.0, 20.0):
        x, y = q0[0] + v[0] * t + nv[0] * 5.0, q0[1] + v[1] * t + nv[1] * 5.0
        if not any(sf.get(k) is not None and sf[k].covers(Point(x, y)) for k in ("carriageway", "pavement", "building", "water")):
            yield "vehicles/logan", x, y, _z_of(sf, x, y, over=0.08), rot8, 1.0
    # garage yard: a van between two boxes, containers and bins at the cluster
    yield "vehicles/minivan", 1193.5, -3514.5, float(ground(1193.5, -3514.5)) + 0.10, 57.0, 1.0
    for (x, y, rot) in ((1183.0, -3508.0, 60.0), (1170.5, -3517.0, -30.0)):
        if not any(sf.get(k) is not None and sf[k].covers(Point(x, y)) for k in ("carriageway", "building", "water")):
            yield "furniture/container", x, y, _z_of(sf, x, y, over=0.10), rot, 1.0
    for (x, y) in ((1188.0, -3516.0), (1177.0, -3497.5), (1195.0, -3503.0)):
        if not any(sf.get(k) is not None and sf[k].covers(Point(x, y)) for k in ("carriageway", "pavement", "building", "water")):
            yield "furniture/bin_steel", x, y, _z_of(sf, x, y, over=0.10), 0, 1.0
    # bins at the two shop doors, 1.8 m out from the wall
    for bid, e0, e1, at in ((SHOP79, 0, 1, 17.3), ("w426583568", 5, 6, 16.0)):
        bb = D.by_id[bid]
        a, c2 = bb.ring[e0], bb.ring[e1]
        LL = math.dist(a, c2)
        uu = ((c2[0] - a[0]) / LL, (c2[1] - a[1]) / LL)
        nn = (uu[1], -uu[0])
        if nn[0] > 0 or nn[1] > 0:
            nn = (-nn[0], -nn[1])
        x, y = a[0] + uu[0] * at + nn[0] * 1.8, a[1] + uu[1] * at + nn[1] * 1.8
        yield "furniture/bin_steel", x, y, _z_of(sf, x, y), 0, 1.0
    # benches at the pond bank
    for (x, y, rot) in ((1092.0, -3565.5, 190.0), (1104.0, -3564.0, 205.0)):
        if not any(sf.get(k) is not None and sf[k].covers(Point(x, y)) for k in ("carriageway", "building", "water")):
            yield "furniture/bench_iron", x, y, _z_of(sf, x, y), rot, 1.0
    # yard gate at the west edge: two bollards beside the entrance, off the lane
    for (x, y) in ((997.3, -3473.5), (1003.2, -3473.5)):
        yield "furniture/bollard", x, y, float(ground(x, y)) + 0.06, 0, 1.0