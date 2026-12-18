"""c05_23 (rows of 1956-60 blocks, ул. Найчо Цанов / Сава Михайлов side): worn dirt footpaths
between the rows, clothes lines in the yards, benches and bins at the facades."""
import math
import shapely
from ks import D, ground, rng, surfaces
from ks import roads as R

# worn footpaths across the courtyards between the rows: (x, y_from, y_to)
PATHS = [(-754.0, 3022.0, 3060.0), (-713.0, 3022.0, 3060.0), (-669.0, 3020.0, 3035.0), (-669.0, 3048.0, 3062.0), (-635.0, 3022.0, 3060.0),
         (-755.0, 3100.0, 3118.0),
         (-740.0, 3148.0, 3166.0), (-665.0, 3148.0, 3166.0), (-630.0, 3148.0, 3166.0)]
PATH_W = 2.4
# clothes lines: (x, y, direction deg, length m)
LINES = [(-673.0, 3050.0, 90.0, 7.0), (-713.0, 3048.0, 90.0, 7.0), (-755.0, 3104.0, 90.0, 7.0), (-665.0, 3152.0, 90.0, 7.0)]
CLOTH = ["#c8c2b4", "#b7c3cc", "#d7c99c", "#a8b0a0", "#c9b2ae"]


def _drape_paths(m):
    for x, y0, y1 in PATHS:
        g = shapely.LineString([(x, y0), (x, y1)]).buffer(PATH_W / 2, cap_style=1, join_style=1)
        m.drape("soil", g, 0.085, step=3.0, color="#c6b795")


def _clothes_line(m, x, y, ang, ln, r):
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    p0 = (x, y); p1 = (x + ca * ln, y + sa * ln)
    z0, z1 = ground(*p0), ground(*p1)
    for (px, py), gz in (p0, z0), (p1, z1):
        m.tube("wood", [(px, py, gz - 0.05), (px, py, gz + 2.25)], 0.045, 6, color="#8a7a62")
    for h in (1.55, 2.1):
        m.tube("rail", [(p0[0], p0[1], z0 + h), (p1[0], p1[1], z1 + h)], 0.012, 4, color="#77716a")
    for i in range(2 + int(r.random() * 2)):
        t = 0.15 + 0.7 * r.random(); h = 2.1 if r.random() < 0.5 else 1.55
        px, py = p0[0] + ca * ln * t, p0[1] + sa * ln * t
        gz = z0 + (z1 - z0) * t + h; w = 0.7 + 0.6 * r.random(); hh = 0.8 + 0.5 * r.random()
        nx, ny = -sa * w / 2, ca * w / 2
        col = CLOTH[int(r.random() * len(CLOTH))]
        m.quad("fabric", (px - nx, py - ny, gz), (px + nx, py + ny, gz),
               (px + nx * 0.6, py + ny * 0.6, gz - hh), (px - nx * 0.6, py - ny * 0.6, gz - hh), color=col)


def build(cell, m, lod):
    _drape_paths(m)
    m.drape("sand", shapely.Point(-669.0, 3041.3).buffer(4.2, resolution=12), 0.09, step=4.0)   # sand pad under the set
    if lod > 0:
        return
    for x, y, ang, ln in LINES:
        _clothes_line(m, x, y, ang, ln, rng(int(x * 10 + y), "line"))


def _walls(b):
    """(mid, outward normal angle deg, wall angle deg) of the best facade wall (faces a road, longest)."""
    Rn = b.ring; E = {e["i"]: e for e in b.edges}
    best = None
    for i in range(len(Rn)):
        e = E.get(i) or {}
        if (e.get("party") or 0) > 0.5: continue
        p, q = Rn[i], Rn[(i + 1) % len(Rn)]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if L < 4: continue
        score = L + (30 if e.get("road") else 0)
        if best is None or score > best[0]:
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L
            best = (score, mx, my, math.degrees(math.atan2(ny, nx)), math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), nx, ny)
    return best


def place(cell):
    sf = None
    def z_at(x, y):
        nonlocal sf
        if sf is None:
            try: sf = surfaces(cell)
            except Exception: sf = {}
        for k in ("pavement", "path_paved", "cycleway", "steps"):
            g = sf.get(k)
            if g is not None and not g.is_empty and g.contains(shapely.Point(x, y)):
                return ground(x, y) + 0.13
        return ground(x, y) + 0.07

    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("apartments",): continue
        w = _walls(b)
        if not w: continue
        _s, mx, my, rot, wang, nx, ny = w
        r = rng(b["id"], "cell23")
        x, y = mx + nx * 2.6, my + ny * 2.6
        if R.in_lane(x, y, 0.3):
            q = R.push_out(x, y, 0.9)
            if q is None: continue
            x, y = q
        yield "furniture/bench", x, y, z_at(x, y), rot + r.uniform(-6, 6), 1.0
        a = math.radians(wang); ca, sa = math.cos(a), math.sin(a)
        off = r.uniform(3.0, 6.0) * r.choice((1, -1))
        x, y = mx + nx * 1.6 + ca * off, my + ny * 1.6 + sa * off
        if R.in_lane(x, y, 0.3):
            q = R.push_out(x, y, 0.9)
            if q is None: continue
            x, y = q
        yield "furniture/bin_steel" if r.random() < 0.6 else "furniture/bin_stone", x, y, z_at(x, y), r.uniform(0, 360), 1.0

    # one pair of benches by the playground and the pitch side of the courts
    for x, y, rot in ((-666.0, 3046.0, 0.0), (-672.0, 3046.0, 0.0)):
        if not R.in_lane(x, y, 0.4):
            yield "furniture/bench_iron", x, y, ground(x, y) + 0.07, rot, 1.0

    # the mapped playground point gets a sand pad and a small set (no area is mapped for it)
    for x, y in ((-669.0, 3041.3),):
        r = rng(int(x * 10), int(y * 10), "play23")
        yield "furniture/swing", x - 1.6, y + 0.4, ground(x, y) + 0.09, 90.0 + r.uniform(-8, 8), 0.85
        yield "furniture/slide", x + 1.7, y - 0.6, ground(x, y) + 0.09, 265.0 + r.uniform(-8, 8), 0.85
        yield "furniture/spring_rider", x + 0.2, y + 2.2, ground(x, y) + 0.09, 170.0 + r.uniform(-10, 10), 0.85