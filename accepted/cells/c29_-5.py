"""c29_-5, Vitosha North (Група-Зоопарк): a slope block between Тодор Кожухаров and 21 век.
The mapped heart of the cell is the green wedge with the old trees between the 1980s brick
blocks and the new flats: worn paths from the stair foot to the little community garden,
benches under the trees, a wire fence round the garden, clothes lines in the garage yard
to the west, the BlagoBel cafe terrace on its facade, and a hoarding fence round the
construction site. Heights from ground(); nothing in lanes or inside buildings."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces

X0, Y0, X1, Y1 = 4000, -2600, 4200, -2400          # cell box, kept as a hard margin
PAVE_DZ = 0.13
GRASS_DZ = 0.06

# worn paths people really take: stair foot -> garden -> mapped footway, + spurs to the car parks
PATHS = [
    [(4131.9, -2547.1), (4126, -2541), (4114, -2531), (4103, -2521), (4094, -2513), (4089, -2509)],
    [(4089, -2509), (4097, -2503), (4106, -2496), (4116, -2489), (4126, -2482), (4136, -2472), (4146, -2460), (4146, -2444), (4130, -2430), (4108, -2420), (4096, -2413)],
    [(4103, -2521), (4100, -2527)],
    [(4089, -2509), (4085, -2505), (4080, -2499)],
]
PATH_W = 0.8                                       # half width of a worn path

# community garden (leisure=garden) beds and the wire fence on the sides that face the paths
BEDS = [(4083.5, -2518.5, 4088.5, -2516.0), (4090.0, -2518.5, 4094.0, -2516.0), (4086.5, -2510.0, 4091.5, -2507.5)]
FENCE_SIDES = (1, 2)                               # edges of the garden ring kept as low wire fence


def _area(cell, kind):
    for a in D.in_cell("areas", cell):
        t = a.get("tags", {})
        if any(v == kind for v in t.values()) and a.get("ring"):
            return Polygon(a["ring"])
    return None


def _drape(m, mat, g, dz, step=2.0):
    if g is None or g.is_empty: return
    m.drape(mat, g, dz, step)


def _tube(m, mat, pts, r, color=None, sides=4):
    for a, b in zip(pts, pts[1:]):
        m.tube(mat, [a, b], r, sides, color)


def _fence(m, ring, dz, gap_near, post_every=3.0, rails=(2.0, 1.45, 0.95), lod=0, solid=False):
    """Fence along a ring; gap_near = a line to leave open. solid=True builds a hoarding of
    chipboard/metal sheets 2.2 m high instead of wire rails (construction sites get sheets)."""
    R = list(ring)
    if shapely.Polygon(R).exterior.is_ccw is False: R = R[::-1]
    SHEET = ["#b4b8ba", "#c6c9ca", "#a9adaf", "#cdd0d1"]
    for i in range(len(R)):
        p, q = R[i], R[(i + 1) % len(R)]
        L = math.dist(p, q)
        if L < 0.3: continue
        d = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        gap = gap_near is not None and gap_near.distance(Point((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)) < 1.2
        n = max(1, int(L / post_every)) if lod == 0 else max(1, int(L / 8.0))
        for k in range(n):
            u0, u1 = k * L / n, (k + 1) * L / n
            if gap: continue
            a = (p[0] + d[0] * u0, p[1] + d[1] * u0)
            b = (p[0] + d[0] * u1, p[1] + d[1] * u1)
            za, zb = ground(*a) + dz, ground(*b) + dz
            if lod == 0:
                if solid:
                    s = 0.03                                     # seam between sheets
                    m.quad("plaster", (a[0] + d[0] * s, a[1] + d[1] * s, za), (b[0] - d[0] * s, b[1] - d[1] * s, zb),
                           (b[0] - d[0] * s, b[1] - d[1] * s, zb + 2.2), (a[0] + d[0] * s, a[1] + d[1] * s, za + 2.2),
                           color=SHEET[k % 4])
                    _tube(m, "metal_dark", [(*a, za + 2.2), (*b, zb + 2.2)], 0.02, "#7c8083")
                else:
                    for h in rails:
                        _tube(m, "metal", [(*a, za + h), (*b, zb + h)], 0.012, "#8f9498")
                m.tube("metal_dark", [(*a, za), (*a, za + (2.2 if solid else 2.0))], 0.022, 6, "#6a6e73")
            else:
                if solid:
                    m.quad("plaster", (*a, za), (*b, zb), (*b, zb + 2.2), (*a, za + 2.2), color=SHEET[k % 4])
                else:
                    _tube(m, "metal", [(*a, za + 1.45), (*b, zb + 1.45)], 0.012, "#8f9498")


def _clothesline(m, a, b, r):
    """Two wooden poles, one wire, a few faded cloths."""
    za, zb = ground(*a), ground(*b)
    for p, z in ((a, za), (b, zb)):
        m.tube("wood", [(*p, z), (*p, z + 2.4)], 0.05, 8, "#8a6f4d")
    h = 2.25
    _tube(m, "metal_dark", [(*a, za + h), (*b, zb + h)], 0.016, "#55585c")
    L = math.dist(a, b); n = max(2, int(L / 1.4))
    CLOTH = ["#d8d4c8", "#b9c4cc", "#c9a291", "#aeb8a0"]
    for k in range(n):
        t = (k + 0.5) / n
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        z = za + (zb - za) * t + h
        w = 0.85 + 0.3 * r.random()
        hgt = 1.05 + 0.35 * r.random()
        m.quad("fabric", (x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y, z - hgt), (x - w / 2, y, z - hgt), color=CLOTH[k % 4])


def _terrace(cell, m, lod):
    """Paving and a couple of tables in front of the BlagoBel cafe (poi on edge 5 of w226696753).
    The road hugs this facade, so the terrace only appears if a probe finds room outside the lane."""
    from ks import roads as RO
    b = D.by_id.get("w226696753")
    if not b: return
    R, E = b["ring"], b["edges"]
    e = R[5], R[0]
    L = math.dist(*e)
    d = ((e[1][0] - e[0][0]) / L, (e[1][1] - e[0][1]) / L)
    n = E[5]["normal"] if E and E[5].get("normal") else (d[1], -d[0])
    c = (e[0][0] + d[0] * 14.7, e[0][1] + d[1] * 14.7)
    hs = [Polygon(x["ring"]) for x in D.buildings if x["cell"] == cell or abs(x["centre"][0] - c[0]) < 40]
    cen = None
    for off in (1.8, 2.4, 3.0, 3.6):
        cx, cy = c[0] + n[0] * off, c[1] + n[1] * off
        corners = [(cx + d[0] * u + n[0] * v, cy + d[1] * u + n[1] * v)
                   for u, v in ((-1.6, -0.9), (1.6, -0.9), (1.6, 0.9), (-1.6, 0.9))]
        if any(RO.in_lane(x, y) for x, y in corners): continue
        if any(any(h.contains(Point(x, y)) for h in hs) for x, y in corners): continue
        cen = (cx, cy)
        break
    if cen is None: return
    g = Polygon([(cen[0] + d[0] * u + n[0] * v, cen[1] + d[1] * u + n[1] * v)
                 for u, v in ((-1.8, -1.0), (1.8, -1.0), (1.8, 1.0), (-1.8, 1.0))])
    g = g.intersection(SBox(X0 + 2, Y0 + 2, X1 - 2, Y1 - 2))
    _drape(m, "paving_slab", g, PAVE_DZ - 0.03, 2.0)
    if lod > 0: return
    r = rng("c29_-5 terrace")
    for k in (-0.9, 0.9):
        x, y = cen[0] + d[0] * k, cen[1] + d[1] * k
        z = ground(x, y) + PAVE_DZ - 0.03
        m.box("metal_dark", (x, y, z + 0.36), (0.08, 0.08, 0.72))
        m.box("plastic", (x, y, z + 0.74), (0.75, 0.75, 0.04), color="#cfd3d4")
        for s in (-1, 1):
            cx, cy = x + n[0] * 0.9 * s, y + n[1] * 0.9 * s
            m.box("plastic", (cx, cy, z + 0.44), (0.42, 0.42, 0.04), color="#8f9a9c")
            m.box("plastic", (cx + n[0] * 0.19 * s, cy + n[1] * 0.19 * s, z + 0.68), (0.42, 0.05, 0.45), color="#8f9a9c")


def build(cell, m, lod):
    r = rng(cell)
    sf = surfaces(cell)
    # ---- worn paths through the green wedge (dirt, a hair above the grass)
    for pts in PATHS:
        g = LineString(pts).buffer(PATH_W, cap_style=2, join_style=2)
        _drape(m, "soil", g, 0.09, 2.0 if lod == 0 else 4.0)
    # ---- community garden: soil beds, gravel walk, low wire fence
    g = _area(cell, "garden")
    if g is not None:
        for x0, y0, x1, y1 in BEDS:
            bed = SBox(x0, y0, x1, y1).intersection(g)
            _drape(m, "soil", bed, 0.10, 2.0)
            if lod == 0:
                for k in range(3):
                    fx = x0 + 0.5 + k * (x1 - x0 - 1.0) / 2
                    m.quad("leaf", (fx - 0.35, y0 + 0.4, ground(fx, y0) + 0.55), (fx + 0.35, y0 + 0.4, ground(fx, y0) + 0.55),
                           (fx + 0.35, y0 + 0.4, ground(fx, y0) + 0.02), (fx - 0.35, y0 + 0.4, ground(fx, y0) + 0.02),
                           color=["#b0644a", "#c2a878", "#93a08e"][k], uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
        walk = LineString([(4082.0, -2513.0), (4088.0, -2512.5), (4094.5, -2513.0)]).buffer(0.7, cap_style=2)
        _drape(m, "gravel", walk.intersection(g.buffer(-0.2)), 0.09, 2.0)
        gap = LineString([(4089, -2509), (4085, -2505), (4080, -2499)]).buffer(1.2)
        ring = list(g.buffer(-0.5).exterior.coords)[:-1] if g.geom_type == "Polygon" else []
        sides = []
        for i in range(len(ring) - 1):
            p, q = ring[i], ring[i + 1]
            mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            keep = (mid[1] > -2512) or (mid[0] > 4091)          # north and east sides only
            if keep and gap.distance(Point(mid)) > 1.2: sides.append((p, q))
        for a, b in sides:
            for h in ((2.0, 1.45, 0.95) if lod == 0 else (1.45,)):
                _tube(m, "metal", [(*a, ground(*a) + 0.06 + h), (*b, ground(*b) + 0.06 + h)], 0.012, "#8f9498")
            if lod == 0:
                n = max(1, int(math.dist(a, b) / 3.0))
                for k in range(n + 1):
                    t = k / n
                    x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                    m.tube("metal_dark", [(x, y, ground(x, y) + 0.06), (x, y, ground(x, y) + 2.0)], 0.022, 5, "#6a6e73")
    # ---- clothes lines in the garage yard to the west and by the sheds to the east
    _clothesline(m, (4030.5, -2583.5), (4036.5, -2583.0), r)
    if lod == 0: _clothesline(m, (4023.0, -2588.0), (4028.0, -2587.5), r)
    _clothesline(m, (4166.0, -2442.0), (4170.0, -2441.5), r)
    # ---- hoarding fence round the construction site (w1472731834), open to the service drive
    con = None
    for a in D.in_cell("areas", cell):
        if a.get("tags", {}).get("landuse") == "construction" and a.get("ring"):
            q = Polygon(a["ring"])
            if q.centroid.x < 4100: con = q
    if con is not None:
        srv = LineString([(4085.6, -2489.24), (4068.13, -2511.77)]).buffer(3.5)
        ring = list(con.buffer(-0.6).exterior.coords)[:-1]
        _fence(m, ring, 0.0, srv, post_every=3.5 if lod == 0 else 8.0, solid=True)
    # ---- cafe terrace
    _terrace(cell, m, lod)
    return m


def place(cell):
    r = rng(cell + " place")
    spot = lambda x, y: (x, y, ground(x, y) + GRASS_DZ, 0.0, 1.0)
    # benches under the old trees of the wedge, facing the worn path
    yield "furniture/bench", 4101.5, -2489.0, ground(4101.5, -2489.0) + 0.06, 215.0, 1.0
    yield "furniture/bench_iron", 4085.5, -2482.5, ground(4085.5, -2482.5) + 0.06, 150.0, 1.0
    yield "furniture/bench", 4144.5, -2506.5, ground(4144.5, -2506.5) + 0.06, 300.0, 1.0
    yield "furniture/bench_flat", 4090.0, -2514.0, ground(4090.0, -2514.0) + 0.06, 90.0, 1.0
    yield "furniture/bin_steel", 4102.6, -2488.2, ground(4102.6, -2488.2) + 0.06, 215.0, 1.0
    yield "furniture/bin_steel", 4091.2, -2515.0, ground(4091.2, -2515.0) + 0.06, 90.0, 1.0
    yield "furniture/picnic_table", 4110.0, -2494.5, ground(4110.0, -2494.5) + 0.06, 30.0, 1.0
