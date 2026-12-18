"""c07_-9 - village houses on the sunny slope above Boyana (Prof. Iliy Yosifov street).

What a real street here has: houses with their own little yard and a concrete
driveway from the street, a fenced tennis court behind one house, two private
swimming pools, a bare construction plot with a temporary mesh fence and the
corner shop with a paved apron. None of that is in the map data, so it is
built here. The cemetery wall of the neighbouring cell is NOT rebuilt here.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces

# ------------------------------------------------------------------ sizes (m)
DRIVE_W = 3.0          # concrete driveway from the street to a house
DRIVE_DZ = 0.04        # sits just over the asphalt, never coplanar with it
YARD_DZ = 0.02         # gravel / soil aprons on the ground
FENCE_H = 2.2          # tennis court fence
FENCE_POST = 3.0       # post spacing
POST = 0.07
RAIL_R = 0.025
MESH_R = 0.018
POOL_EDGE_W = 0.55
POOL_EDGE_DZ = 0.06
SITE_H = 2.0           # construction site temporary fence
APRON_W = 3.5          # paved apron in front of the shop
APRON_DZ = 0.13
CONC = "#b6b2a8"       # dusty cast concrete
FENCE_COL = "#78808a"  # galvanised mesh, weathered
SITE_COL = "#8b9095"


def _gz(P):
    return np.asarray(ground(P[:, 0], P[:, 1]), dtype=float)


def _ds(m, mat, a, b, c, d, color=None):
    """One flat quad, visible from both sides (two windings)."""
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def _faces(m, mat, P, z, v0, v1, color=None):
    """Double-sided vertical strip along a 3D line, from z+v0 to z+v1."""
    for i in range(len(P) - 1):
        a = (P[i, 0], P[i, 1], z[i] + v0); b = (P[i + 1, 0], P[i + 1, 1], z[i] + v0)
        c = (P[i + 1, 0], P[i + 1, 1], z[i + 1] + v1); d = (P[i, 0], P[i, 1], z[i] + v1)
        _ds(m, mat, a, b, c, d, color)


def _post(m, mat, x, y, zb, h, s=POST, color=None):
    m.box(mat, (x, y, zb + h / 2), (s, s, h), color=color, bottom=False)


def _resample(pts, step):
    P = [tuple(pts[0])]
    for a, b in zip(pts[:-1], pts[1:]):
        L = math.dist(a, b); n = max(1, int(math.ceil(L / step)))
        for k in range(1, n + 1):
            t = k / n; P.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return np.array(P)


def _lane_union(cell):
    """Traffic lanes (drivable roads) within 30 m of the cell, as one geometry."""
    from ks import roads as RO
    near = sbox(*D.cells[cell]["bounds"]).buffer(30)
    gs = [RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
          for r in RO.drivable() if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
    return gs


def _fence(m, P, z, h, color, lattice=True, skip=None):
    """Posts + top rail + (optional) mesh X-lattice along a resampled line.
    A skipped point breaks the run: no post, rail or mesh stands there."""
    keep = [True] * len(P) if skip is None else [not skip(float(x), float(y)) for x, y in P]
    runs, cur = [], []
    for i, k in enumerate(keep):
        if k: cur.append(i)
        elif cur: runs.append(cur); cur = []
    if cur: runs.append(cur)
    for run in runs:
        if len(run) < 2: continue
        for i in run:
            x, y = P[i]
            _post(m, "metal", x, y, z[i] - 0.1, h + 0.1, POST, color)
        Q = P[run]; Z = z[run]
        _faces(m, "metal", Q, Z, h - 0.05, h + 0.02, color)
        if not lattice: continue
        for a, b, za, zb in zip(Q[:-1], Q[1:], Z[:-1], Z[1:]):
            m.tube("metal", [(a[0], a[1], za + 0.1), (b[0], b[1], zb + h - 0.15)], MESH_R, sides=4, color=color)
            m.tube("metal", [(b[0], b[1], zb + 0.1), (a[0], a[1], za + h - 0.15)], MESH_R, sides=4, color=color)


def build(cell, m, lod):
    r = rng(cell, "details")
    bx = D.cells[cell]["bounds"]
    lanes = _lane_union(cell)

    def in_lane(x, y):
        return any(g.contains(Point(x, y)) for g in lanes)

    # candidate roads a driveway can leave from, and the buildings they must not cross
    from ks import roads as RO
    bx2 = sbox(*bx).buffer(15)
    cand = []
    for rr in D.roads:
        if rr["kind"] not in RO.DRIVE or rr["tunnel"] or rr["bridge"]: continue
        g = LineString(rr["pts"])
        if g.intersects(bx2): cand.append(g)
    bpolys = [(b["id"], b.poly()) for b in D.buildings if b.poly().intersects(bx2)]

    def clear_of_buildings(seg, skip_id):
        return not any(poly.intersects(seg) for bid, poly in bpolys if bid != skip_id)

    import shapely
    hs = shapely.union_all([poly for _, poly in bpolys])
    cellbox = sbox(bx[0] - 1, bx[1] - 1, bx[2] + 1, bx[3] + 1)

    def blocked(x, y):
        """No fence here: traffic lane, outside this cell, or inside a building."""
        p = Point(x, y)
        return in_lane(x, y) or not cellbox.contains(p) or hs.contains(p)

    # ---- concrete driveways: street -> each house yard (only where nothing is in the way
    #      and the whole ribbon stays inside this cell)
    cellbox2 = sbox(*bx).buffer(2)
    for b in D.in_cell("buildings", cell):
        if b["id"] == "w1164058518" or b["levels"] < 1: continue   # the shop gets an apron instead
        ring = [tuple(map(float, p)) for p in b["ring"]]
        best = None
        for g in cand:
            for v in ring:
                q = g.interpolate(g.project(Point(v)))
                qy = (float(q.x), float(q.y))
                if not cellbox2.contains(Point(*qy)): continue
                seg = LineString([v, qy])
                if seg.length < 2.0 or seg.length > 45: continue
                dx, dy = qy[0] - v[0], qy[1] - v[1]
                L = math.hypot(dx, dy) or 1.0
                nx, ny = -dy / L * DRIVE_W / 2, dx / L * DRIVE_W / 2
                ok = all(cellbox2.contains(Point(v[0] + sx * nx, v[1] + sx * ny)) for sx in (1, -1)) and \
                     all(cellbox2.contains(Point(qy[0] + sx * nx, qy[1] + sx * ny)) for sx in (1, -1))
                if not ok: continue
                if not clear_of_buildings(seg, b["id"]): continue
                if best is None or seg.length < best[0]: best = (seg.length, v, qy)
        if best is None: continue
        _, v, qy = best
        mid = ((v[0] + qy[0]) / 2, (v[1] + qy[1]) / 2)
        m.ribbon("concrete", [qy, mid, v], DRIVE_W, z=lambda xs, ys: ground(xs, ys) + DRIVE_DZ, color=CONC)
        if not lod:                                   # gravel apron where it meets the yard
            m.drape("gravel", Point(v).buffer(2.0, 8).intersection(cellbox2), dz=YARD_DZ, step=2.0)

    # ---- tennis court: low mesh fence around the private pitch
    court = next((a for a in D.areas if a["id"] == "w402535372"), None)
    if court is not None:
        ring = list(court["ring"]) + [court["ring"][0]]
        P = _resample(ring, FENCE_POST)
        z = _gz(P)
        _fence(m, P, z, FENCE_H, FENCE_COL, lattice=not lod, skip=blocked)

    # ---- the two private pools: concrete edging
    for aid in ("w1485469980", "w1485469981"):
        a = next((q for q in D.areas if q["id"] == aid), None)
        if a is None: continue
        ring = list(a["ring"]) + [a["ring"][0]]
        m.ribbon("concrete", ring, POOL_EDGE_W, z=lambda xs, ys: ground(xs, ys) + POOL_EDGE_DZ, color="#c2beb4")

    # ---- construction plot: temporary mesh fence, two soil heaps
    site = next((a for a in D.areas if a["id"] == "w1164058519"), None)
    if site is not None and not lod:
        ring = list(site["ring"]) + [site["ring"][0]]
        spoly = Polygon(ring)
        P = _resample(ring, FENCE_POST)
        z = _gz(P)
        _fence(m, P, z, SITE_H, SITE_COL, lattice=True, skip=blocked)
        # heaps: inside the plot, never inside a building, on the open (south) side
        spots = [(x, y) for x in (-238, -230, -222, -214) for y in (-3246, -3241, -3236)]
        spots = [(x, y) for x, y in spots if spoly.contains(Point(x, y)) and not hs.contains(Point(x, y))]
        for k, (x, y) in enumerate(spots[::3][:2]):
            rad, h = 2.4 - .4 * k, 1.0 - .2 * k
            m.revolve("soil", [(rad, -0.1), (rad * .75, h * .6), (rad * .3, h * .95), (0.0, h)],
                      (x, y, ground(x, y)), sides=10)

    # ---- corner shop: paved apron along the street-facing edge
    shop = next((b for b in D.in_cell("buildings", cell) if b["id"] == "w1164058518"), None)
    road = next((rr for rr in D.roads if rr["id"] == "w507004911"), None)
    if shop is not None and road is not None:
        rl = LineString(road["pts"])
        ring = shop["ring"]
        segs = [(ring[i], ring[(i + 1) % len(ring)], LineString([ring[i], ring[(i + 1) % len(ring)]]))
                for i in range(len(ring))]
        i = int(np.argmin([s[2].distance(rl) for s in segs]))
        (ax, ay), (bxp, byp), g = segs[i]
        d = np.array([bxp - ax, byp - ay]); d /= np.linalg.norm(d)
        n = np.array([d[1], -d[0]])                        # outward normal (ring is ccw)
        if n[0] * (rl.centroid.x - ax) + n[1] * (rl.centroid.y - ay) < 0: n = -n
        off = np.array([ax, ay]) + n * (APRON_W / 2 + .3)
        off2 = np.array([bxp, byp]) + n * (APRON_W / 2 + .3)
        m.ribbon("paving_slab", [tuple(off), tuple(off2)], APRON_W,
                 z=lambda xs, ys: ground(xs, ys) + APRON_DZ)
    m.cover("w1164058518", "w402535372", "w1485469980", "w1485469981", "w1164058519")


def place(cell):
    """A few things a props module would place from data: bollards and a bin on the
    shop apron, a bench by the tennis court. All off the traffic lanes."""
    shop = next((b for b in D.in_cell("buildings", cell) if b["id"] == "w1164058518"), None)
    road = next((rr for rr in D.roads if rr["id"] == "w507004911"), None)
    if shop is not None and road is not None:
        rl = LineString(road["pts"])
        ring = shop["ring"]
        segs = [(ring[i], ring[(i + 1) % len(ring)], LineString([ring[i], ring[(i + 1) % len(ring)]]))
                for i in range(len(ring))]
        i = int(np.argmin([s[2].distance(rl) for s in segs]))
        (ax, ay), (bxp, byp), g = segs[i]
        d = np.array([bxp - ax, byp - ay]); d /= np.linalg.norm(d)
        n = np.array([d[1], -d[0]])                        # outward normal (ring is ccw)
        if n[0] * (rl.centroid.x - ax) + n[1] * (rl.centroid.y - ay) < 0: n = -n
        off = np.array([ax, ay]) + n * (APRON_W / 2 + .3)
        off2 = np.array([bxp, byp]) + n * (APRON_W / 2 + .3)
        for e in (off, off2):                              # bollards at the apron ends
            yield "furniture/bollard", float(e[0]), float(e[1]), ground(e[0], e[1]) + APRON_DZ, 0.0, 1.0
        mid = (off + off2) / 2 + n * 0.9                   # bin stands on the apron, facing the shop
        ang = math.degrees(math.atan2(-n[1], -n[0]))
        yield "furniture/bin_steel", float(mid[0]), float(mid[1]), ground(mid[0], mid[1]) + APRON_DZ, ang, 1.0
    yield "furniture/bench_iron", -320.0, -3362.0, ground(-320.0, -3362.0), 20.0, 1.0