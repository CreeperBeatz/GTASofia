"""Cell c09_07 (Krasno Selo: Doiran / Haidushka gora / Voring / Bulgaria Blvd corner).

What the shared modules leave empty, filled here from how these courtyards really are:
  - worn dirt paths from every entrance to the pavement / parking / playground
    (people take the shortest line, not the designed one),
  - clotheslines on poles in the courtyard gaps between the blocks,
  - kitchen gardens of the old houses fenced with low wire posts,
  - cafe tables in front of the cafe on Doiran 10A, a bin at the bus stop,
  - bollards edging the footpath by the tower green (survey boulevard__side_s0690).
lod 1 draws only the worn paths; everything else is lod 0.
"""
import math
import numpy as np
import shapely
import shapely.ops
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as RO

CELL = "c09_07"
PATH_W = 1.35          # worn path width
PATH_DZ = 0.04         # lies on the terrain, just above the yard surface
POLE_H = 2.35          # clothesline pole height
FENCE_H = 0.95         # garden wire fence height
WIRE_Z = (0.42, 0.82)
CLOTH = ["#b9b4a9", "#c8c5ba", "#93a09e", "#c9b896", "#a68f7f", "#8d9aa5"]
GARDENS = ("w166216232", "w338631642", "w1121008183")      # old houses with a real garden plot
CLOTHES = ((104.6, -50.9), (37.4, -52.7), (12.4, -137.5), (189.3, -64.1), (62.5, -107.3))
BENCHES = ((30.0, -90.0, 200), (118.0, -176.0, 315), (26.0, -131.0, 90), (58.0, -112.0, 20))
CAFE = ("w252187135", 7, 12.0)                            # building, edge, metres along: cafe "Fresh Mo"
BUS_BIN = (53.0, -121.0)


def _geoms(cell):
    """lane / building / walkable union geometries for this cell."""
    bx = D.cells[cell]["bounds"]
    near = shapely.box(*bx).buffer(30)
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in RO.drivable() if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
                             or [shapely.Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.cell == cell] or [shapely.Point(1e7, 1e7)])
    sf = surfaces(cell)
    walk = shapely.union_all([sf[k] for k in ("pavement", "path_paved", "parking", "playground") if k in sf and sf[k] is not None])
    return lane, hs, walk


def _entrance_pts(b):
    """(door point, outward normal) for every entrance of b."""
    R, out = b.ring, []
    E = {e["i"]: e for e in b.edges}
    for en in b.entrances:
        e = E.get(en.get("edge"))
        if e is None or en.get("at") is None:
            continue
        p, q = np.asarray(R[e["i"]], float), np.asarray(R[(e["i"] + 1) % len(R)], float)
        d = q - p
        L = float(np.hypot(*d))
        if L < 1.2:
            continue
        at = max(0.4, min(float(en["at"]), L - 0.4))
        n = np.asarray(e["normal"], float)
        out.append((p + d / L * at, n / np.hypot(*n)))
    return out


def _fence(m, ring, gate):
    """low wire fence: wood posts + two wire runs, one gap at the gate point."""
    pts = [tuple(c)[:2] for c in list(ring.coords)[:-1]]
    n = len(pts)
    if n < 4:
        return
    gp = shapely.Point(gate)
    S = {i for i in range(n) if shapely.Point(*pts[i]).distance(gp) <= 1.6}
    if len(S) >= n - 2:
        S = set()                                       # gate anywhere: fence the whole ring

    def wire(run):
        run = [p for k, p in enumerate(run) if k == 0 or p != run[k - 1]]
        if len(run) < 2:
            return
        zz = [float(ground(x, y)) for x, y in run]
        for wz in WIRE_Z:
            m.tube("metal_dark", [(x, y, z + wz) for (x, y), z in zip(run, zz)], .012, 4, "#6e6a64")

    runs, cur = [], []                                 # chain the edges away from the gate
    for i in range(n):
        j = (i + 1) % n
        if i not in S and j not in S:
            if not cur:
                cur = [pts[i], pts[j]]
            elif cur[-1] == pts[i]:
                cur.append(pts[j])
        elif cur:
            runs.append(cur); cur = []
    if cur:
        runs.append(cur)
    for run in runs:
        wire(run)
    if not S:
        wire(pts + [pts[0]])
    for i, (x, y) in enumerate(pts):
        if i in S:
            continue
        z = float(ground(x, y))
        m.tube("wood", [(x, y, z - .05), (x, y, z + FENCE_H)], .045, 4, "#7d6a54")


def _walk_target(door, n, walk, lane, hs, box):
    """Where a worn path from this door ends: straight out of the door until it hits
    pavement / parking / playground, trying a few splayed directions first."""
    for ang_deg in (0, 30, -30, 60, -60, 100, -100):
        a = math.radians(ang_deg)
        ca, sa = math.cos(a), math.sin(a)
        dx, dy = n[0] * ca - n[1] * sa, n[0] * sa + n[1] * ca
        t = .5
        while t <= 26:
            px, py = door[0] + dx * t, door[1] + dy * t
            p = Point(px, py)
            if not box.contains(p):
                break
            if walk.covers(p) and not lane.covers(p):
                tail = LineString([(door[0] + dx * 1.0, door[1] + dy * 1.0), (px, py)])
                if tail.buffer(.45).disjoint(hs) and tail.disjoint(lane):
                    return (px, py)
                break
            t += .5
    return None


def _garden_plot(hid, box):
    """the yard plot left around a house once lanes and other buildings are taken out"""
    b = D.by_id.get(hid)
    if b is None:
        return None, None
    lane, hs, _ = _geoms_cache()
    plot = b.poly().buffer(4.5, join_style=2).intersection(box).difference(lane).difference(hs)
    parts = [plot] if plot.geom_type == "Polygon" else list(getattr(plot, "geoms", []))
    parts = [g for g in parts if g.geom_type == "Polygon" and g.area >= 25]
    if not parts:
        return b, None
    gate = b.centre
    E = {e["i"]: e for e in b.edges}
    for en in b.entrances:
        e = E.get(en.get("edge"))
        if e:
            R = b.ring
            p, q = np.asarray(R[e["i"]], float), np.asarray(R[(e["i"] + 1) % len(R)], float)
            dd = q - p; L = float(np.hypot(*dd))
            gate = tuple(p + dd / L * max(0.4, min(float(en.get("at") or 0), L - .4)))
            break
    return b, (max(parts, key=lambda g: g.area), gate)


_C = {}
def _geoms_cache():
    if "g" not in _C:
        _C["g"] = _geoms(CELL)
    return _C["g"]


def build(cell, m, lod):
    r = rng(cell, "cell")
    lane, hs, walk = _geoms(cell)
    box = shapely.box(*D.cells[cell]["bounds"]).buffer(-1.0)
    # ---- worn paths from the doors: shortest line people actually walk
    if walk is not None and not walk.is_empty:
        for b in D.in_cell("buildings", cell):
            if b.kind not in ("apartments", "residential", "house", "semidetached_house", "detached", "retail", "commercial", "yes"):
                continue
            for door, n in _entrance_pts(b):
                tgt = _walk_target(door, n, walk, lane, hs, box)
                if tgt is None:
                    continue
                d0 = (door[0] + n[0] * .5, door[1] + n[1] * .5)
                mid = ((d0[0] + tgt[0]) / 2 + r.gauss(0, .35), (d0[1] + tgt[1]) / 2 + r.gauss(0, .35))
                line = LineString([d0, mid, tgt])
                if line.intersects(lane):
                    continue
                m.ribbon("soil", [d0, mid, tgt], PATH_W,
                         lambda xs, ys: ground(xs, ys) + PATH_DZ, "#b7ab97")
    if lod:
        return
    # ---- clotheslines in the courtyard gaps
    for x, y in CLOTHES:
        z = float(ground(x, y))
        ang = math.radians(r.choice((0.0, 90.0)))
        ca, sa = math.cos(ang), math.sin(ang)
        a = (x - 2.2 * ca, y - 2.2 * sa)
        bpt = (x + 2.2 * ca, y + 2.2 * sa)
        for p in (a, bpt):
            m.tube("wood", [(p[0], p[1], z - .05), (p[0], p[1], z + POLE_H)], .05, 6, "#7d6a54")
        for wz in (1.55, 2.1):
            mid = (x - sa * .12, y + ca * .12, z + wz - .1)
            m.tube("metal_dark", [(a[0], a[1], z + wz), mid, (bpt[0], bpt[1], z + wz)], .01, 4, "#8a8781")
        for k in range(3):
            t = .25 + .25 * k
            cx = a[0] + (bpt[0] - a[0]) * t
            cy = a[1] + (bpt[1] - a[1]) * t
            h = 1.1 + r.random() * .5
            m.quad("fabric", (cx - .35 * ca, cy - .35 * sa, z + 1.55), (cx + .35 * ca, cy + .35 * sa, z + 1.55),
                   (cx + .3 * ca, cy + .3 * sa, z + 1.55 - h), (cx - .3 * ca, cy - .3 * sa, z + 1.55 - h), r.choice(CLOTH))
    # ---- kitchen gardens of the old houses, low wire fence
    for hid in GARDENS:
        b, plot = _garden_plot(hid, box)
        if plot is None:
            continue
        g, gate = plot
        # fence line stands inside the plot: keeps posts and wires clear of lanes and walls
        g = g.buffer(-.7, join_style=2)
        for part in ([g] if g.geom_type == "Polygon" else list(getattr(g, "geoms", []))):
            if part.geom_type == "Polygon" and part.area >= 20:
                _fence(m, part.exterior, gate)


def place(cell):
    lane, hs, walk = _geoms(cell)

    def ok(x, y):
        p = Point(x, y)
        return not lane.contains(p) and not hs.contains(p)

    def z_of(x, y):
        return float(ground(x, y)) + (.13 if walk is not None and not walk.is_empty and walk.covers(Point(x, y)) else .02)

    # bollards edging the footpath by the tower green
    for i in range(6):
        x, y = 7.0, -106.5 - i * 2.0
        if ok(x, y):
            yield "furniture/bollard", x, y, z_of(x, y), 0, 1.0
    # private parking entrances: one bollard each
    for x, y in ((152.0, -32.5), (156.0, -35.5), (70.0, -105.5), (75.0, -110.5)):
        if ok(x, y):
            yield "furniture/bollard", x, y, z_of(x, y), 0, 1.0
    for x, y, rot in BENCHES:
        if ok(x, y):
            yield "furniture/bench", x, y, z_of(x, y), rot, 1.0
    if ok(*BUS_BIN):
        yield "furniture/bin_steel", BUS_BIN[0], BUS_BIN[1], z_of(*BUS_BIN), 30, 1.0
    # cafe tables on the courtyard side of Doiran 10A
    b = D.by_id[CAFE[0]]
    E = {e["i"]: e for e in b.edges}
    e = E[CAFE[1]]
    R = b.ring
    p, q = np.asarray(R[e["i"]], float), np.asarray(R[(e["i"] + 1) % len(R)], float)
    d = q - p; L = float(np.hypot(*d)); n = np.asarray(e["normal"], float); n = n / np.hypot(*n)
    fp = p + d / L * CAFE[2]
    for off in (1.6, 3.0):
        x, y = fp[0] + n[0] * off, fp[1] + n[1] * off
        if ok(x, y):
            yield "furniture/picnic_table", x, y, z_of(x, y), math.degrees(math.atan2(fp[1] - y, fp[0] - x)), 1.0
    # shrubs in the kitchen gardens
    for hid in GARDENS:
        b, plot = _garden_plot(hid, shapely.box(*D.cells[cell]["bounds"]).buffer(-1.0))
        if plot is None:
            continue
        g, _ = plot
        rr = rng(hid, "garden")
        for k in range(2):
            p = g.representative_point()
            sx, sy = p.x + rr.gauss(0, 1.8), p.y + rr.gauss(0, 1.8)
            if g.contains(Point(sx, sy)) and ok(sx, sy):
                yield "trees/shrub", sx, sy, float(ground(sx, sy)) + .02, rr.uniform(0, 360), rr.uniform(.8, 1.2)