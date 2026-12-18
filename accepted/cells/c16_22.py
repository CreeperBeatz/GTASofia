"""c16_22 - Vazrazhdane centre: the old village core between Tsar Simeon, Ovche pole and Balgarska morava.

What the generic modules leave out here:
 - worn dirt paths through the gardens and between the blocks (people cut their own shortcuts)
 - clothes lines and little fenced vegetable plots in the front gardens
 - the dusty lot by Bre gnalnits a: car ruts, a bench under the trees, a waste container
 - a transformer hut and a few benches / bins by the new blocks
Everything stands on ground(x, y); nothing in traffic lanes or inside buildings.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c16_22"
BARE_LOT = (1559, 2824, 1596, 2857)          # the dusty empty lot east of the blocks (from surfaces "bare")


def _free(x, y, pad=.8, lane=1.2):
    """True where an object may stand: inside the cell, out of the lanes, out of the buildings."""
    bx = D.cells[CELL]["bounds"]
    if not (bx[0] + 1 < x < bx[2] - 1 and bx[1] + 1 < y < bx[3] - 1): return False
    if R.in_lane(x, y, lane): return False
    for b in _blds:
        if b[0].distance(Point(x, y)) < pad: return False
    return True


_blds = None
def _buildings():
    global _blds
    if _blds is None:
        near = box(1370, 2770, 1630, 3030)
        _blds = [(b.poly().buffer(-.25), b.id) for b in D.buildings if b.poly().intersects(near)]
    return _blds


def _paths(lod):
    """Worn dirt paths: a few short wandering lines inside the yard areas, clipped to the yards."""
    out = []
    S = surfaces(CELL)
    r = rng(CELL, "paths")
    step = 2.0 if lod == 0 else 6.0
    for key in ("yard",):
        for g in shapely.get_parts(S[key]):
            if g.area < 400: continue
            g2 = g.buffer(-1.2)                       # keep off the building lines
            for p in shapely.get_parts(g2):
                if p.area < 200: continue
                n = 2 if p.area < 1500 else 3
                for k in range(n):
                    x0, y0, x1, y1 = p.bounds
                    a = (r.uniform(x0 + 3, x1 - 3), r.uniform(y0 + 3, y1 - 3))
                    ang = r.uniform(0, math.pi)
                    L = r.uniform(12, 30)
                    pts = [a]
                    for _ in range(3):
                        ang += r.uniform(-.5, .5)
                        dx, dy = math.cos(ang) * L / 3, math.sin(ang) * L / 3
                        q = (pts[-1][0] + dx, pts[-1][1] + dy)
                        if not p.contains(Point(*q)) and not p.buffer(1.0).contains(Point(*q)): break
                        pts.append(q)
                    if len(pts) < 2: continue
                    line = LineString(pts).buffer(r.uniform(.5, .8), cap_style=2).intersection(p.buffer(-.5))
                    if line.is_empty or line.area < 4: continue
                    out.append(line)
    return out


def _ruts():
    """Car ruts across the dusty lot: pairs of shallow dark strips."""
    r = rng(CELL, "ruts")
    x0, y0, x1, y1 = BARE_LOT
    out = []
    for k in range(5):
        a = (r.uniform(x0 + 2, x1 - 14), r.uniform(y0 + 2, y1 - 2))
        ang = math.radians(r.uniform(-25, 25)) + (math.pi if k % 2 else 0)
        L = r.uniform(10, min(26, x1 - x0 - 3))
        pts = [a]
        for _ in range(2):
            ang += r.uniform(-.12, .12)
            pts.append((pts[-1][0] + math.cos(ang) * L / 2, pts[-1][1] + math.sin(ang) * L / 2))
        out.append((LineString(pts), r.uniform(.28, .4)))
    return out


def _clotheslines():
    """(x, y, angle) of clothes lines in the front gardens."""
    r = rng(CELL, "lines")
    S = surfaces(CELL)
    out = []
    for key in ("yard", "grass"):
        for g in shapely.get_parts(S[key]):
            if g.area < 250: continue
            tries = 0
            got = 0
            while got < 2 and tries < 24:
                tries += 1
                x0, y0, x1, y1 = g.bounds
                x, y = r.uniform(x0 + 2, x1 - 2), r.uniform(y0 + 2, y1 - 2)
                if not g.contains(Point(x, y)) or not _free(x, y, pad=2.2, lane=1.5): continue
                ang = r.uniform(0, math.pi)
                dx, dy = math.cos(ang) * 3.0, math.sin(ang) * 3.0
                p, q = (x - dx, y - dy), (x + dx, y + dy)
                if not (g.contains(Point(*p)) and g.contains(Point(*q))): continue
                if not (_free(*p, pad=1.0, lane=1.0) and _free(*q, pad=1.0, lane=1.0)): continue
                out.append((x, y, math.degrees(ang)))
                got += 1
            if len(out) >= 8: return out
    return out


def _beds():
    """Small fenced vegetable / flower plots near a few houses."""
    r = rng(CELL, "beds")
    S = surfaces(CELL)
    out = []
    for g in shapely.get_parts(S["yard"]):
        if g.area < 800: continue
        for _ in range(2):
            x0, y0, x1, y1 = g.bounds
            x, y = r.uniform(x0 + 4, x1 - 4), r.uniform(y0 + 4, y1 - 4)
            if not g.contains(Point(x, y)): continue
            w, h = r.uniform(3.0, 4.5), r.uniform(2.2, 3.2)
            rot = r.uniform(0, 90)
            plot = shapely.affinity.rotate(box(x - w / 2, y - h / 2, x + w / 2, y + h / 2), rot, origin=(x, y))
            if not g.contains(plot): continue
            if any(b[0].intersection(plot.buffer(.4)).area > .3 for b in _buildings()): continue
            if R.in_lane(x, y, 1.5): continue
            if not all(_free(cx, cy, pad=.6, lane=1.2) for cx, cy in list(plot.exterior.coords)[:-1]): continue
            out.append((x, y, rot, w, h, r.uniform(0, 1)))
            if len(out) >= 6: return out
    return out


# ---------------------------------------------------------------- geometry
def build(cell, m, lod):
    if cell != CELL: return
    _buildings()
    # worn paths
    for line in _paths(lod):
        m.drape("soil", line, .035, step=2.0 if lod == 0 else 6.0, color="#a89877")
    if lod == 1: return
    # ruts on the dusty lot
    for line, w in _ruts():
        m.drape("soil", line.buffer(w, cap_style=2), .03, step=1.0, color="#7d715c")
    # clothes lines: two posts, sagging wire, one or two cloths
    for x, y, ang in _clotheslines():
        a = math.radians(ang)
        dx, dy = math.cos(a) * 3.0, math.sin(a) * 3.0
        z0 = ground(x, y)
        for s in (-1, 1):
            px, py = x + dx * s, y + dy * s
            gz = ground(px, py)
            m.tube("metal_dark", [(px, py, gz), (px, py, gz + 1.6)], .022, 5, color="#55504a")
        r = rng(CELL, "cloth", x, y)
        pts = []
        for t in np.linspace(0, 1, 5):
            px, py = x - dx + 2 * dx * t, y - dy + 2 * dy * t
            pts.append((px, py, z0 + 1.52 - .18 * math.sin(math.pi * t)))
        m.tube("metal_dark", pts, .012, 3, color="#494440")
        if r.random() < .8:
            for k in range(r.randint(1, 3)):
                t = .2 + .6 * r.random()
                i = min(3, int(t * 4))
                cx, cy, cz = pts[i]
                cw, ch = r.uniform(.55, .85), r.uniform(.7, 1.0)
                col = r.choice(["#d8d4c6", "#b9c2b0", "#c98f6f", "#8fa3b8", "#e0d5b8"])
                ux, uy = -dy / 3.0, dx / 3.0
                m.quad("fabric", (cx - ux * cw / 2, cy - uy * cw / 2, cz), (cx + ux * cw / 2, cy + uy * cw / 2, cz),
                       (cx + ux * cw / 2, cy + uy * cw / 2, cz - ch), (cx - ux * cw / 2, cy - uy * cw / 2, cz - ch), col)
    # fenced vegetable plots
    for x, y, rot, w, h, kind in _beds():
        z = ground(x, y)
        a = math.radians(rot)
        ca, sa = math.cos(a), math.sin(a)
        P = lambda u, v: (x + u * ca - v * sa, y + u * sa + v * ca)
        ring = [P(-w / 2, -h / 2), P(w / 2, -h / 2), P(w / 2, h / 2), P(-w / 2, h / 2)]
        gz = [ground(*p) for p in ring]
        # low plank fence, 0.85 m, gaps at one corner (the gate)
        r = rng(CELL, "bed", x, y)
        for i in range(4):
            p, q = ring[i], ring[(i + 1) % 4]
            pz, qz = gz[i], gz[(i + 1) % 4]
            n = max(2, int(math.dist(p, q) / 1.2))
            for k in range(n):
                if i == 0 and k == 0: continue                     # the gate
                t0, t1 = k / n, (k + 1) / n
                x0, y0 = p[0] + (q[0] - p[0]) * t0, p[1] + (q[1] - p[1]) * t0
                x1, y1 = p[0] + (q[0] - p[0]) * t1, p[1] + (q[1] - p[1]) * t1
                z0 = ground(x0, y0); z1 = ground(x1, y1)
                hh = .85
                m.quad("wood", (x0, y0, z0), (x1, y1, z1), (x1, y1, z1 + hh), (x0, y0, z0 + hh), r.choice(["#8a7355", "#7d6a4e", "#94805f"]))
        # inside: soil bed with rows
        m.polygon("soil", ring, z + .06, color="#6f5b45")
        rows = max(2, int(h / .7))
        for k in range(rows):
            v = -h / 2 + (k + .5) * h / rows
            p, q = P(-w / 2 + .25, v), P(w / 2 - .25, v)
            m.tube("leaf", [(p[0], p[1], z + .16), (q[0], q[1], z + .16)], .13, 4)
    # transformer hut by the garage rows
    for tx, ty in ((1444.5, 2836.5), (1523.5, 2895.0)):
        if not _free(tx, ty, pad=1.6, lane=1.0): continue
        z = ground(tx, ty)
        m.box("concrete", (tx, ty, z + 1.0), (1.7, 1.1, 2.0), rot=12, color="#b9b4a8")
        m.box("metal_dark", (tx, ty, z + 2.04), (1.8, 1.2, .08), rot=12, color="#5c5750")


# ---------------------------------------------------------------- props
def place(cell):
    if cell != CELL: return
    _buildings()
    items = []
    # benches and bins by the dusty lot and the grass pocket north of Tsar Simeon
    spots = [
        ("furniture/bench_iron", 1572.0, 2847.0, 250),      # under the trees on the lot
        ("furniture/bin_steel", 1576.5, 2844.0, 20),
        ("furniture/container", 1591.0, 2850.0, 160),       # waste containers, edge of the lot
        ("furniture/container_green", 1592.5, 2849.5, 160),
        ("furniture/bench", 1529.0, 2958.0, 200),           # grass pocket north of Tsar Simeon
        ("furniture/bin_steel", 1531.5, 2957.0, 20),
        ("furniture/bench", 1499.5, 2860.5, 90),            # courtyard between the blocks
        ("furniture/cabinet", 1464.5, 2902.0, 0),           # telecom cabinet on the pavement corner
    ]
    for n, x, y, rot in spots:
        if not _free(x, y, pad=.5, lane=.9): continue
        items.append((n, x, y, ground(x, y) + .02, rot, 1.0))
    for it in items:
        yield it