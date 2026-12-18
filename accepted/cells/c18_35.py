"""c18_35 - Lev Tolsty towers 44/45, blk 48, the Пазар Толстой market row,
bul. Рожен and the tram line on the east.

Worn paths from the entrances, market stalls with fabric canopies on the
market yard, bins and benches by the towers and the tram stop, a small
fenced garden with a clothes line by the old house at 1997, 5545.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
       "wood": .06, "playground": .06, "pitch": .06, "flowerbed": .06, "path_unpaved": .02,
       "parking": .0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
PAVE = ("pavement", "path_paved", "cycleway")


def _cls(sf, x, y):
    p = Point(x, y)
    for k, g in sf.items():
        if g is not None and not g.is_empty and g.contains(p):
            return k
    return None


def _z(x, y, c):
    return float(ground(x, y)) + _DZ.get(c, 0.0)


WORN_TINTS = ("#c9c2b2", "#c2bba9", "#cec7b6", "#bfb8a6", "#d0c9b8")


def entrance_paths(m, cell, sf, ids=None):
    r = rng(cell, "worn")
    bx0, by0, bx1, by1 = cell_box(cell).bounds
    for b in D.in_cell("buildings", cell):
        if ids and b["id"] not in ids:
            continue
        E = {e["i"]: e for e in b["edges"]}
        for e in b["entrances"]:
            ed = E.get(e["edge"])
            if ed is None or ed.get("party", 0) > .5:
                continue
            ring = b["ring"]
            p0, p1 = ring[e["edge"]], ring[(e["edge"] + 1) % len(ring)]
            L = math.dist(p0, p1)
            if L < 1:
                continue
            ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
            x, y = p0[0] + ux * e["at"], p0[1] + uy * e["at"]
            nx, ny = ed["normal"]
            pts = [(x, y)]
            d = 0.0
            while d < 42:
                d += 1.6
                lat = r.uniform(-.8, .8)
                px, py = x + nx * d - ny * lat, y + ny * d + nx * lat
                if not (bx0 - 1 < px < bx1 + 1 and by0 - 1 < py < by1 + 1):
                    break
                c = _cls(sf, px, py)
                if c in _BLOCK and c != "parking":
                    break
                pts.append((px, py))
                if c == "carriageway" or c in PAVE:
                    break
            if len(pts) < 3:
                continue
            g = LineString(pts).buffer(r.uniform(.65, .95), cap_style=1, join_style=1)
            if g.is_empty:
                continue
            g = g.intersection(cell_box(cell))
            if g.is_empty or g.area < 1:
                continue
            m.drape("gravel", g, .095, step=2, color=rng((cell, x, y), "wt").choice(WORN_TINTS))


def stall(m, x, y, rot, r, cloth):
    """Open market stall: four poles, a sagging fabric top, a plank table on four
    legs with crates standing on it."""
    z = float(ground(x, y)) + .08
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    P = lambda u, v: (x + u * ca - v * sa, y + u * sa + v * ca)
    for u, v in ((-1.4, -1.1), (1.4, -1.1), (1.4, 1.1), (-1.4, 1.1)):
        px, py = P(u, v)
        m.tube("metal", [(px, py, z), (px, py, z + 2.15 + (.18 if v > 0 else 0))], .03, 5, "#7c8185")
    # fabric top: two panels meeting at a low ridge, sagging towards the front (-v)
    zc, ze, zf = z + 2.34, z + 2.30, z + 2.12          # ridge centre, ridge ends, front edge
    q0, q1 = P(-1.5, -1.25), P(1.5, -1.25)
    q2, q3 = P(1.5, 1.25), P(-1.5, 1.25)
    r0, r1 = P(-1.5, .1), P(1.5, .1)
    m.quad("fabric", (*q2, z + 2.30), (*q3, z + 2.30), (*r1, zc), (*r0, zc), color=cloth)
    m.quad("fabric", (*r0, zc), (*r1, zc), (*q1, ze), (*q0, ze), color=cloth)
    # thin valance hanging off the front edge
    m.quad("fabric", (*q0, ze), (*q1, ze), (*q1, ze - .14), (*q0, ze - .14), color=cloth)
    # plank table on four corner legs
    tc = P(0, -.55)
    m.box("wood", (tc[0], tc[1], z + .74), (2.2, .75, .05), rot=rot, color="#9a7c50")
    for u, v in ((-1.0, -.85), (1.0, -.85), (1.0, -.25), (-1.0, -.25)):
        px, py = P(u, v)
        m.box("wood", (px, py, z + .37), (.06, .06, .74), rot=rot, color="#8a6e46")
    # crates standing ON the table top
    for i in range(r.randint(2, 4)):
        u = r.uniform(-.85, .85)
        px, py = P(u, -.55 + r.uniform(-.15, .15))
        m.box("plastic", (px, py, z + .765 + .13), (.42, .32, .26), rot=rot + r.uniform(-15, 15),
              color=r.choice(("#a5573f", "#6b92ad", "#c2a355", "#5f7d4e", "#b8b4aa")))


def clothesline(m, x, y, rot, length, r):
    z = float(ground(x, y)) + .06
    a = math.radians(rot)
    dx, dy = math.cos(a), math.sin(a)
    for s in (-1, 1):
        px, py = x + dx * length / 2 * s, y + dy * length / 2 * s
        m.tube("metal", [(px, py, z), (px, py, z + 2.0)], .025, 5, "#82868a")
    pts = []
    for i in range(7):
        t = i / 6
        pts.append((x + dx * length * (t - .5), y + dy * length * (t - .5),
                    z + 1.86 - .16 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, .006, 4, "#4c4f52")
    CLOTH = ("#b9c4c9", "#c9bfa8", "#a8b0b9", "#c4a9a0", "#9aa792", "#d3cfc2", "#8f9aa5")
    for i in range(r.randint(2, 4)):
        t = r.uniform(.12, .85)
        cx, cy = x + dx * length * (t - .5), y + dy * length * (t - .5)
        cz = z + 1.86 - .16 * math.sin(math.pi * t)
        w, h = r.uniform(.45, .75), r.uniform(.55, .85)
        sway = r.uniform(-.06, .06)
        m.quad("fabric", (cx - dx * w / 2, cy - dy * w / 2, cz),
               (cx + dx * w / 2, cy + dy * w / 2, cz),
               (cx + dx * w / 2 + sway, cy + dy * w / 2 + sway, cz - h),
               (cx - dx * w / 2 + sway, cy - dy * w / 2 + sway, cz - h), color=r.choice(CLOTH))


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    r = rng(cell, "c18")
    entrance_paths(m, cell, sf)

    # ---- market yard: worn paths between the rows, stalls in the gaps, a bin
    m.drape("gravel", LineString([(1846.5, 5505), (1846, 5515), (1845.5, 5524), (1845, 5530)]).buffer(.8, cap_style=1),
            .095, step=2, color=r.choice(WORN_TINTS))
    m.drape("gravel", LineString([(1828, 5502), (1842, 5501.5), (1858, 5501), (1872, 5503), (1880, 5505)]).buffer(.8, cap_style=1),
            .095, step=2, color=r.choice(WORN_TINTS))
    CLOTH = ("#8f4f3e", "#5f7d8c", "#b08a2e", "#6a7d5a", "#9a6a8a", "#7d8a92")
    for i, (x, y, rot) in enumerate(((1846.5, 5510, 90), (1846.5, 5517.5, 90), (1835, 5503.5, 90),
                                     (1856.5, 5500, 90), (1879, 5514, 350), (1879.5, 5523, 350))):
        stall(m, x, y, rot, r, CLOTH[i % len(CLOTH)])
    # bin container by the market path, out of any traffic lane
    bx, by = 1831, 5526.5
    if R.in_lane(bx, by, .3):
        q = R.push_out(bx, by, .55)
        if q: bx, by = q
    m.box("metal_dark", (bx, by, float(ground(bx, by)) + .63), (1.1, 2.3, 1.1), rot=8, color="#5d6266")

    # ---- small fenced garden + clothes line north of the old house (1993..2002, 5540..5551)
    g = Polygon([(1988, 5552.5), (1999.5, 5552), (1999.5, 5559.5), (1988, 5560)])
    m.drape("grass", g, .10, step=2, color="#8fae62")     # a slightly tended lawn
    ring = list(g.exterior.coords)[:-1]
    for i in range(len(ring)):
        a, b = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(a, b)
        n = max(1, int(L / 2.2))
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            x0, y0 = a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0
            x1, y1 = a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1
            za, zb = float(ground(x0, y0)) + .06, float(ground(x1, y1)) + .06
            m.tube("wood", [(x0, y0, za), (x0, y0, za + 1.0)], .04, 4, "#7d6248")
            m.tube("wood", [(x0, y0, za + .85), (x1, y1, zb + .85)], .03, 4, "#8a6e52")
    clothesline(m, 1994, 5556, 100, 5.0, r)


# benches: x, y, facing (deg), kind
BENCHES = [
    (1918, 5512, 180, "bench"),          # by tower 44, west side
    (1902, 5497, 0, "bench_iron"),       # tower 44 south, under trees
    (1893, 5432, 90, "bench"),           # tower 45 entrance side
    (1935, 5495, 270, "bench_iron"),     # by the tram platform
    (1930, 5520, 200, "bench"),          # crossing corner, by the footway
    (1830, 5445, 90, "bench"),           # blk 48, by the footway
    (1875, 5560, 180, "bench"),          # by the north pitch
]


def place(cell):
    sf = surfaces(cell)
    for x, y, rot, kind in BENCHES:
        c = _cls(sf, x, y)
        if c is None or c in _BLOCK:
            continue
        yield "furniture/" + kind, x, y, _z(x, y, c), rot + rng(x, y, "br").uniform(-5, 5), 1.0