"""c28_20 - Centre / Oborishte NW: small sett streets of 1930s-60s apartment blocks,
a pocket park at Chataldja x Panayot Volov, and dense back-yards between the blocks.
The generic modules leave the yards bare; this file fills them with what people really
put there: worn footpaths (clipped where a building stands), benches, clothes lines,
a low metal-tube fence round the old shed and the villa garden on Dondukov, flower
beds in the park. All coordinates are inside the cell box; heights from ground(x, y).
"""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

X0, Y0, X1, Y1 = 3800.0, 2400.0, 4000.0, 2600.0     # cell box

# ---------------------------------------------------------------- helpers (standalone)

_B = None
def _blocked():
    """Buildings + carriageway: where nothing of mine may stand."""
    global _B
    s = surfaces("c28_20")
    gs = [s[k] for k in ("building", "carriageway") if k in s and s[k] is not None and not s[k].is_empty]
    _B = shapely.union_all(gs) if gs else None
    return _B


def _free(x, y, m=0.0):
    """True when (x, y) is open ground: not in a building, not in a traffic lane, inside the cell."""
    if _B is None:
        _blocked()
    if _B is not None and _B.contains(Point(x, y)):
        return False
    if R.in_lane(x, y, m):
        return False
    return X0 + 0.8 < x < X1 - 0.8 and Y0 + 0.8 < y < Y1 - 0.8


def _strip(m, mat, pts, w, dz=0.03, color=None):
    """A worn path along polyline pts: draped strip of width w, segment by segment,
    skipping any part that runs into a building or a lane (real paths do stop at walls)."""
    L = LineString(pts)
    if L.length < 0.5:
        return
    half = w / 2.0
    step = 0.8
    n = max(2, int(L.length / step))
    prev = None
    for i in range(n + 1):
        s = L.length * i / n
        p = L.interpolate(s)
        a = L.interpolate(max(s - 0.4, 0.0)).coords[0]
        b = L.interpolate(min(s + 0.4, L.length)).coords[0]
        tx, ty = b[0] - a[0], b[1] - a[1]
        l = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / l, tx / l
        q = (p.coords[0][0], p.coords[0][1], nx * half, ny * half)
        if prev is not None and _free((q[0] + prev[0]) / 2, (q[1] + prev[1]) / 2, 0.1):
            poly = Polygon([(prev[0] + prev[2], prev[1] + prev[3]), (q[0] + q[2], q[1] + q[3]),
                            (q[0] - q[2], q[1] - q[3]), (prev[0] - prev[2], prev[1] - prev[3])])
            m.drape(mat, poly, dz, step=2.0, color=color)
        prev = q


def _post(m, x, y, h, r=0.03, color="#9a9c9a"):
    z = ground(x, y)
    m.prism("metal", [(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)], z, z + h, color=color)


def _bar(m, a, b, za, zb, t=0.045, color="#a7abaa"):
    """Thin horizontal bar (quad ribbon) from (a, za) to (b, zb)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    l = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / l * t / 2, dx / l * t / 2
    m.quad("metal", (a[0] + nx, a[1] + ny, za), (b[0] + nx, b[1] + ny, zb),
           (b[0] - nx, b[1] - ny, zb), (a[0] - nx, a[1] - ny, za), color=color)


def _clothesline(m, x1, y1, x2, y2, h=2.3, n_cloth=3, seed=""):
    """Two steel poles, two wires, a few hung cloths - every yard has one."""
    if not (_free(x1, y1, .25) and _free(x2, y2, .25)):
        return
    r = rng(round(x1 * 7), round(y1 * 7), "cl" + seed)
    z1, z2 = ground(x1, y1), ground(x2, y2)
    for (x, y, z) in ((x1, y1, z1), (x2, y2, z2)):
        _post(m, x, y, h)
    dx, dy = x2 - x1, y2 - y1
    l = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / l, dx / l
    for dz in (0.0, 0.45):
        _bar(m, (x1, y1), (x2, y2), z1 + h - dz, z2 + h - dz, t=0.02, color="#6a6c6c")
    CLOTH = ["#d8d4c8", "#c9c2b2", "#b8c4cc", "#cbb8a0", "#aeb6a4", "#d0cabc"]
    for i in range(n_cloth):
        t = (i + 0.5 + r.uniform(-0.25, 0.25)) / n_cloth
        t = min(0.92, max(0.08, t))
        cx, cy = x1 + dx * t, y1 + dy * t
        cz = z1 + (z2 - z1) * t + h - (0.45 if i % 2 else 0.0)
        w = 0.55 + 0.35 * r.random()
        hgt = 0.7 + 0.4 * r.random()
        m.quad("fabric", (cx - nx * w / 2, cy - ny * w / 2, cz), (cx + nx * w / 2, cy + ny * w / 2, cz),
               (cx + nx * w / 2, cy + ny * w / 2, cz - hgt), (cx - nx * w / 2, cy - ny * w / 2, cz - hgt),
               color=r.choice(CLOTH))


def _tube_fence(m, pts, h=1.1, gate=None):
    """Galvanised tube fence: posts every ~2.4 m, two rails; gate = segment index left open."""
    P = list(pts) + [pts[0]]
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        L = math.dist(a, b)
        za, zb = ground(*a), ground(*b)
        if gate != i:
            for dz in (0.35, h - 0.08):
                _bar(m, a, b, za + dz, zb + dz, t=0.045)
        n = max(1, int(L / 2.4))
        for k in range(n + 1):
            t = k / n
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if _free(x, y, .12):
                _post(m, x, y, h, r=0.024, color="#a7abaa")


def _flowerbed(m, cx, cy, rx, ry, seed="fb"):
    """Oval bed: soil, hedge balls on the rim, faded flower dots inside."""
    if not _free(cx, cy, .15):
        return
    r = rng(round(cx * 3), round(cy * 3), "fb" + seed)
    ring = [(cx + rx * math.cos(a), cy + ry * math.sin(a)) for a in [i * math.pi / 9 for i in range(18)]]
    z = ground(cx, cy)
    m.drape("soil", Polygon(ring), 0.10, step=1.0)
    FLOW = ["#a86070", "#c08a58", "#c9b070", "#8a94a8", "#b06a5a", "#9a78a0"]
    for i in range(44):
        a = r.random() * 2 * math.pi
        rr = math.sqrt(r.random()) * 0.8
        x, y = cx + rx * rr * math.cos(a), cy + ry * rr * math.sin(a)
        s = 0.13 + 0.10 * r.random()
        zz = z + 0.22 + 0.10 * r.random()
        m.quad("leaf", (x - s, y - s, zz), (x + s, y - s, zz), (x + s, y + s, zz), (x - s, y + s, zz),
               color=r.choice(FLOW))
    for i in range(7):
        a = (i + 0.5) / 7 * 2 * math.pi + r.uniform(-0.2, 0.2)
        x, y = cx + rx * 1.05 * math.cos(a), cy + ry * 1.05 * math.sin(a)
        s = 0.26 + 0.12 * r.random()
        zz = ground(x, y)
        m.prism("hedge", [(x - s, y - s * 0.7), (x + s, y - s * 0.7), (x + s, y + s * 0.7), (x - s, y + s * 0.7)],
                zz, zz + 0.32 + 0.14 * r.random(), color="#5f7a52")


def _park():
    for a in D.in_cell("areas", "c28_20"):
        if a.get("kind") == "leisure=park":
            return Polygon(a["ring"])
    return None


# ---------------------------------------------------------------- the build

def build(cell, m, lod):
    if lod > 0:
        return

    # ---- pocket park at Chataldja x Panayot Volov: gravel walks, beds, entry pads
    if _park() is not None:
        _strip(m, "gravel", [(3908.5, 2476.5), (3917.0, 2472.5), (3926.0, 2469.5), (3934.0, 2468.0), (3941.0, 2469.0)], 2.0, dz=0.10)
        _strip(m, "gravel", [(3926.0, 2469.5), (3926.5, 2476.0), (3926.0, 2482.0)], 1.4, dz=0.10)
        _strip(m, "gravel", [(3917.0, 2472.5), (3913.0, 2465.0), (3910.5, 2458.5)], 1.2, dz=0.10)
        for (x, y) in ((3909.0, 2476.3), (3940.8, 2469.0), (3926.0, 2481.8)):
            if _free(x, y, .1):
                m.polygon("paving_slab", [(x - 1.0, y - 1.0), (x + 1.0, y - 1.0), (x + 1.0, y + 1.0), (x - 1.0, y + 1.0)],
                          ground(x, y) + 0.12)
        _flowerbed(m, 3915.5, 2467.5, 2.0, 1.4, "a")
        _flowerbed(m, 3931.0, 2475.5, 2.2, 1.5, "b")
        _flowerbed(m, 3936.5, 2462.5, 1.7, 1.2, "c")

    # ---- back-yards between Chataldja and Stara Planina (west): worn walks, shed fence
    _strip(m, "soil", [(3850.0, 2463.0), (3850.0, 2470.0), (3848.0, 2478.0)], 1.2, dz=0.03)
    _strip(m, "soil", [(3848.0, 2478.0), (3852.0, 2484.0)], 1.0, dz=0.03)
    _tube_fence(m, [(3821.5, 2465.3), (3830.8, 2465.3), (3830.8, 2474.8), (3821.5, 2474.8)], h=1.0, gate=3)

    # ---- the corridor north between Stara Planina 23 and Kovachev 3/1
    _strip(m, "soil", [(3838.0, 2512.0), (3838.5, 2530.0), (3838.5, 2545.0), (3836.5, 2556.0), (3834.5, 2563.0)], 1.3, dz=0.03)

    # ---- rear strip east of the Volov houses (nor east yard)
    _strip(m, "soil", [(3956.0, 2560.0), (3962.0, 2570.0), (3967.0, 2578.0)], 1.2, dz=0.03)

    # ---- yard strip between the synagogue row and Stara Planina 37
    _strip(m, "soil", [(3934.0, 2521.0), (3945.0, 2522.0), (3956.0, 2524.0), (3966.0, 2525.0), (3976.0, 2524.0)], 1.2, dz=0.03)

    # ---- south strip behind the Dondukov row: walk to the villa gate, garage apron
    _strip(m, "soil", [(3812.0, 2406.0), (3820.0, 2412.0), (3830.0, 2417.0), (3842.0, 2420.0), (3852.0, 2421.5)], 1.6, dz=0.03)
    _strip(m, "gravel", [(3936.5, 2419.0), (3941.0, 2418.0), (3946.0, 2419.0)], 3.0, dz=0.04)
    # bin point at the end of the walk: small slab so bins do not stand on dirt
    for (px, py) in ((3852.0, 2421.0), (3898.0, 2417.0)):
        if _free(px, py, .2):
            m.polygon("paving_slab", [(px - 1.1, py - 0.8), (px + 1.1, py - 0.8), (px + 1.1, py + 0.8), (px - 1.1, py + 0.8)],
                      ground(px, py) + 0.13)
    # stray shrubs along the yard edges
    for (sx, sy) in ((3826.5, 2414.0), (3838.0, 2414.5), (3847.0, 2416.0), (3905.0, 2417.5), (3912.0, 2416.0), (3948.0, 2416.5)):
        if _free(sx, sy, .25):
            rr = rng(round(sx * 5), round(sy * 5), "shrub")
            s = 0.30 + 0.16 * rr.random()
            zz = ground(sx, sy)
            m.prism("hedge", [(sx - s, sy - s * 0.7), (sx + s, sy - s * 0.7), (sx + s, sy + s * 0.7), (sx - s, sy + s * 0.7)],
                    zz, zz + 0.42 + 0.25 * rr.random(), color="#5f7a52")

    # ---- villa garden on Dondukov 75: low tube fence, open to the south
    _tube_fence(m, [(3960.5, 2412.0), (3960.5, 2419.0), (3977.0, 2419.0), (3977.0, 2412.0)], h=1.05, gate=1)

    # ---- clothes lines in the yards that have them
    _clothesline(m, 3848.0, 2468.0, 3855.0, 2467.0, seed="a")
    _clothesline(m, 3837.0, 2556.5, 3843.0, 2557.5, seed="b")
    _clothesline(m, 3952.0, 2586.0, 3958.0, 2585.0, seed="c")
    _clothesline(m, 3962.0, 2522.0, 3968.0, 2523.0, seed="d")
    _clothesline(m, 3822.0, 2412.0, 3828.0, 2412.5, seed="e")
    _clothesline(m, 3835.0, 2417.0, 3841.0, 2417.6, seed="f")

    m.cover("c28_20")


# ---------------------------------------------------------------- props

def place(cell):
    """Benches and bins: only on open ground, never in a traffic lane."""
    pad = surfaces("c28_20").get("pavement")
    out = [
        # pocket park: benches under the big tree and by the east steps
        ("bench_iron", 3932.0, 2465.8, 90.0),
        ("bench_iron", 3939.3, 2471.5, 180.0),
        ("bench", 3924.2, 2478.5, 45.0),
        ("bin_steel", 3940.0, 2466.5, 0.0),
        # west back-yards
        ("bench", 3856.0, 2472.0, 180.0),
        ("bin_steel", 3833.0, 2466.0, 0.0),
        # corridor north of Stara Planina 23
        ("bin_steel", 3838.0, 2550.0, 0.0),
        # north-east rear strip
        ("bench", 3961.0, 2571.0, 135.0),
        ("bin_steel", 3957.0, 2562.0, 0.0),
        # synagogue yard
        ("bin_steel", 3970.0, 2530.0, 0.0),
        # bin points on the two slabs of the south walk
        ("bin_steel", 3851.3, 2420.6, 0.0),
        ("bin_steel", 3852.7, 2421.2, 0.0),
        ("bin_steel", 3897.3, 2416.6, 0.0),
        ("bin_steel", 3898.7, 2417.2, 0.0),
        # bench by the villa gate
        ("bench", 3957.0, 2415.0, 90.0),
    ]
    for name, x, y, rot in out:
        if not _free(x, y, .25):
            q = R.push_out(x, y, .55)
            if q is None or not _free(q[0], q[1], .25):
                continue
            x, y = q
        z = ground(x, y) + (0.13 if pad is not None and pad.contains(Point(x, y)) else 0.06)
        yield "furniture/" + name, x, y, z, rot, 1.0