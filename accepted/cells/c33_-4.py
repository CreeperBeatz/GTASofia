"""c33_-4 — south-east Diyanabad: the UTP campus (Висше училище по телекомуникации
и пощи) on the north-west, dorm бл. 30 at the north-east, rows of 5-8 floor blocks
along Стоян Камбарев and Никола Габровски, a substation at the south edge.
Details of this file: the campus gravel walks and bike racks, a parking booth at
the service-road gates, clotheslines and a low fence in the dorm yard."""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks.data import D, ground, rng, surfaces

# ---------------------------------------------------------------- helpers
# This file stands alone: the small helpers are copied into every cell file.

_DZF = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
        "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
        "pitch": 0.06, "flowerbed": 0.06}
_SURF = {}


def _surf_z(cell, x, y):
    """ground + the dz of the topmost mapped surface here (same stack as gen/props)"""
    sf = _SURF.get(cell)
    if sf is None:
        sf = _SURF[cell] = surfaces(cell)
    pt = Point(x, y)
    dz = 0.0
    for k, g in sf.items():
        if g is not None and k in _DZF and shapely.covers(g, pt):
            dz = max(dz, _DZF[k])
    return float(ground(x, y)) + dz


def _post(m, x, y, h, r=0.035, mat="metal_dark", sink=0.05, color=None):
    z = ground(x, y)
    m.tube(mat, [(x, y, z - sink), (x, y, z + h)], r, 5, color)


def _clothesline(m, x0, y0, x1, y1, h=1.7, sag=0.10, n_cloth=2, seed="cl", colour=None):
    """A clothes line: two steel posts, one sagging wire, a few cloths."""
    r = rng(x0, y0, seed)
    za, zb = ground(x0, y0), ground(x1, y1)
    _post(m, x0, y0, h)
    _post(m, x1, y1, h)
    n = 7
    pts = [(x0 + (x1 - x0) * i / (n - 1), y0 + (y1 - y0) * i / (n - 1),
            za + (zb - za) * i / (n - 1) + h - sag * math.sin(math.pi * i / (n - 1))) for i in range(n)]
    m.tube("metal", pts, 0.008, 4)
    ux, uy = x1 - x0, y1 - y0
    L = math.hypot(ux, uy) or 1.0
    ux, uy = ux / L, uy / L
    cols = ["#e9e5db", "#ccd5da", "#d9cfbc", "#b7c2ca", "#e0d6c4", "#c9b8a8", "#d4c9d2"]
    for i in range(n_cloth):
        t = min(max((i + 1) / (n_cloth + 1) + r.uniform(-0.07, 0.07), 0.1), 0.9)
        wx, wy = x0 + ux * L * t, y0 + uy * L * t
        wz = za + (zb - za) * t + h - sag * math.sin(math.pi * t)
        w, hl = r.uniform(0.45, 0.85), r.uniform(0.55, 0.95)   # a shirt / a towel, not a blanket
        col = colour or cols[r.randrange(len(cols))]
        # laundry draped over the wire: two panels a little either side of the
        # line, each cut into three strips with different hem heights so the
        # silhouette waves like fabric instead of reading as a flat board
        nx, ny = -uy, ux
        for sgn in (0.035, -0.035):
            ax0 = wx - ux * w / 2 + nx * sgn
            ay0 = wy - uy * w / 2 + ny * sgn
            for k, hk in enumerate((1.0, 0.86, 1.07)):
                t0, t1 = k / 3.0, (k + 1) / 3.0
                ax, ay = ax0 + ux * w * t0, ay0 + uy * w * t0
                bx, by = ax0 + ux * w * t1, ay0 + uy * w * t1
                h1 = hl * hk * r.uniform(0.92, 1.08)
                h2 = hl * hk * r.uniform(0.92, 1.08)
                p = [(ax, ay, wz), (bx, by, wz), (bx, by, wz - h2), (ax, ay, wz - h1)]
                m.quad("fabric", p[0], p[1], p[2], p[3], color=col)
                m.quad("fabric", p[3], p[2], p[1], p[0], color=col)


def _wire_fence(m, pts, h=1.05, step=2.6, wire_h=(0.4, 0.72, 1.0)):
    """Low yard fence: concrete posts + three thin wires along a polyline."""
    seen = set()
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        n = max(1, round(math.hypot(x1 - x0, y1 - y0) / step))
        for k in range(n + 1):
            t = k / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            key = (round(x, 1), round(y, 1))
            if key in seen:
                continue
            seen.add(key)
            z = ground(x, y)
            m.box("concrete", (x, y, z + h / 2 - 0.03), (0.09, 0.09, h), color="#b3afa2")
    for f in wire_h:
        m.tube("metal_dark", [(x, y, ground(x, y) + h * f) for x, y in pts], 0.006, 4)


def _worn_path(m, pts, w=1.5, mat="soil", dz=0.09, step=2):
    """A worn-down dirt path: a thin strip of soil laid above the terrain.
    dz 0.09 clears the yard/grass drapes (<= 0.06) and the gate road (0.006),
    and stays under any paved path (0.13), so it never flickers.  The campus
    gravel walks use 0.10: they run close to the walls, and 0.10 clears the
    0.08 concrete apron by the required 2 cm."""
    m.drape(mat, LineString(pts).buffer(w / 2, cap_style=2), dz=dz, step=step)


def _booth(m, x, y, rot, z=None, wall="#cfc8b8"):
    """Parking booth: concrete base, plaster hut, glazing on the two road-side
    faces only (a band round all four reads as a glass lantern), a door on a
    third face, flat roof with an overhang.  rot in degrees about the centre."""
    if z is None:
        z = ground(x, y)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def P(dx, dy):
        return (x + dx * c - dy * s, y + dx * s + dy * c)

    m.box("concrete", (x, y, z + 0.08), (2.9, 2.5, 0.16), rot=rot, color="#b0aca0")
    m.box("plaster", (x, y, z + 1.31), (2.2, 1.8, 2.3), rot=rot, color=wall)
    # one glazing pane on the road side only (a band round more than one face
    # reads as a glass lantern from most angles), 2.5 cm clear of the wall
    for dx, dy, w, d in ((0.0, 0.95, 2.0, 0.05),):
        px, py = P(dx, dy)
        m.box("glass_shop", (px, py, z + 1.72), (w, d, 0.85), rot=rot, color="#5d6a70")
    # door on the west face
    px, py = P(-1.15, 0.35)
    m.box("wood", (px, py, z + 1.135), (0.05, 0.85, 1.95), rot=rot, color="#6b5a48")
    # corner pilasters: without them the blank side reads as a plaster monolith
    for sx in (1.10, -1.10):
        for sy in (0.90, -0.90):
            px, py = P(sx, sy)
            m.box("concrete", (px, py, z + 1.31), (0.09, 0.09, 2.3), rot=rot, color="#8f897b")
    m.box("metal_dark", (x, y, z + 2.53), (2.6, 2.2, 0.14), rot=rot, color="#4a4a48")


# ---------------------------------------------------------------- the cell

def build(cell, m, lod):
    if lod:                                   # far view: only the wide paths
        _paths(m)
        return

    # --- parking booth at the service-road gates (4843.7,-2255.3 / 4832.2,-2260.7
    #     on road w1482447501).  The old spot was 0.9 m from the open gate leaf;
    #     this one is 8 m away, footprint probed clear, on the parking surface.
    _booth(m, 4848.0, -2262.0, 25, z=_surf_z(cell, 4848.0, -2262.0))

    # --- clotheslines in the yard between dorm бл. 30 (4952,-2395) and the
    #     social-security office, west of the dorm road
    _clothesline(m, 4922.0, -2379.0, 4931.0, -2378.0, seed="cl1", n_cloth=3)
    _clothesline(m, 4920.0, -2375.0, 4930.0, -2376.0, seed="cl2", n_cloth=2)
    # --- low fence along the dorm's south side
    _wire_fence(m, [(4921.0, -2383.0), (4929.0, -2382.0)], h=0.95, wire_h=(0.45, 0.9))

    _paths(m)


def _paths(m):
    # UTP campus: the gravel walk along the building and the entrance walk from
    # the street down to the hall door.  Both stop short of the 0.7 m apron.
    _worn_path(m, [(4812.0, -2354.0), (4846.0, -2352.0), (4860.0, -2351.5)], w=2.0, mat="gravel", dz=0.10)
    _worn_path(m, [(4846.0, -2350.5), (4846.0, -2368.0)], w=2.0, mat="gravel", dz=0.10)
    # worn dirt from the gates towards the parking (crosses the entrance road;
    # a flat strip over asphalt is what a real gate track looks like)
    _worn_path(m, [(4843.7, -2255.3), (4850.0, -2262.0), (4857.0, -2267.0)], w=1.4)


def place(cell):
    out = []
    # UTP entrance: bike racks and benches standing on the gravel walk (dz 0.10)
    out.append(("furniture/bike_rack", 4841.0, -2352.0, ground(4841.0, -2352.0) + 0.10, 0.0, 1.0))
    out.append(("furniture/bike_rack", 4842.2, -2352.0, ground(4842.2, -2352.0) + 0.10, 0.0, 1.0))
    out.append(("furniture/bike_rack", 4843.4, -2352.0, ground(4843.4, -2352.0) + 0.10, 0.0, 1.0))
    out.append(("furniture/bench", 4836.0, -2353.0, ground(4836.0, -2353.0) + 0.10, 0.0, 1.0))
    out.append(("furniture/bench", 4850.0, -2351.0, ground(4850.0, -2351.0) + 0.10, 180.0, 1.0))
    return out