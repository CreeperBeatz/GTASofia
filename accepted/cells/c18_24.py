"""c18_24 (Krasno Selo, Враня / Яворова чука / Козлодуй): street-level details.

The mapped ground already has roads, pavements, the parking lot and the
playground. What is missing is the worn-in layer of a real quarter:
  * the dirt track behind the Враня apartment row (back alley to the
    Яворова чука blocks, past the old garage shed),
  * the standard Sofia yard fence (metal bars on a concrete base) behind
    the row, closing the alley side of the plots,
  * clothes lines and a stray trash bag or two in that strip,
  * a transformer cabin by the Козлодуй service road,
  * a corrugated-sheet site fence closing the open east side of the
    construction plot (the west side is already buildings),
  * two small kerbed flowerbeds: one at the playground entrance, one by
    the cafe at the north-west corner.
All heights from ground(x, y); nothing in a traffic lane, nothing inside a
building footprint, everything inside the cell box.
"""
import math
import numpy as np
import shapely
from ks import D, ground, rng

# ------------------------------------------------------------------ constants
TRACK_DZ = 0.08          # the alley floor is class "yard" (0.06): sit on top of it
GRAVEL_DZ = 0.105        # worn centre, 2 cm+ above the soil
FENCE_H = 1.7            # yard fence height
FENCE_PITCH = 0.34        # bar spacing (the dense Sofia yard fence)
POST_STEP = 2.5          # fence posts
SITE_H = 2.0             # corrugated site fence
SITE_PANEL = 2.4
CABIN = (1906.0, 3351.0)     # site office container
TRANSF = (1960.5, 3360.0)    # transformer cabin by the service road
BEDS = ((1976.0, 3382.5, 2.6, 1.4), (1836.0, 3394.0, 2.2, 1.2))

# back-alley track: hugs the north walls of the row, steps around the shed
TRACK = [(1831.0, 3279.9), (1850.0, 3279.9), (1852.0, 3277.8), (1866.0, 3277.8),
         (1868.0, 3276.1), (1884.0, 3276.1), (1886.0, 3274.0), (1894.0, 3274.0),
         (1896.0, 3272.7), (1912.0, 3272.7)]
# yard fences: north wall of each block of the row + 0.5 m, plus the
# south side of the Яворова чука block that closes the alley east end
FENCES = [(1830.7, 3277.8, 1851.1), (1849.7, 3275.7, 1866.9), (1865.5, 3274.0, 1884.1),
          (1883.0, 3271.9, 1894.7), (1893.6, 3270.6, 1906.0), (1892.0, 3281.9, 1909.0)]
CLOTHES = [((1852.5, 3276.3), (1858.5, 3276.3)), ((1897.0, 3271.2), (1903.0, 3271.2))]
SITE_FENCE = [((1912.6, 3329.6), (1912.6, 3356.4)),
              ((1900.6, 3356.4), (1912.6, 3356.4)),
              ((1893.6, 3329.6), (1912.6, 3329.6))]
# the row of the Враня back: id, x0, x1, y of the north wall. Its north face
# is a 60 m blank wall; rainwater pipes at the corners and stair axes give it
# the rhythm of a real block back
ROW = [("w493458076", 1830.4, 1851.4, 3277.3), ("w493458249", 1849.4, 1867.2, 3275.2),
       ("w493458465", 1865.2, 1884.4, 3273.5), ("w439071614", 1882.7, 1895.0, 3271.4),
       ("w439071599", 1893.3, 1906.3, 3270.1)]

CONCRETE = "#b2aea5"
METAL_D = "#666c72"
METAL = "#7d8388"
WOOD = "#8b765e"
SHEET = ("#8f979d", "#848c92", "#98a0a6", "#8a9298")     # dusty galvanised blues
CLOTH = ("#d8d2c4", "#8fa3b8", "#a4564c", "#b9b3a4")     # sheets, shirts on the line
FLOWER = ("#9c4a3c", "#c2a13c", "#b8b0a4", "#7a4a62")
LEAF_G = "#66744a"           # leaf tufts among the flower heads


# ------------------------------------------------------------------ helpers
def _ds(m, mat, a, b, c, d, color=None):
    """One flat quad, visible from both sides."""
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def _bar_fence(m, a, b, r, h=FENCE_H):
    """The standard Sofia yard fence: metal bars on a low concrete base."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d)); d /= L
    n = np.array([-d[1], d[0]])
    ang = math.degrees(math.atan2(d[1], d[0]))
    zs = np.array([ground(a[0], a[1]), ground(b[0], b[1])])
    # concrete base: 0.35 m plinth
    p0 = (a[0], a[1], zs[0] - 0.05); p1 = (b[0], b[1], zs[1] - 0.05)
    p2 = (b[0], b[1], zs[1] + 0.30); p3 = (a[0], a[1], zs[0] + 0.30)
    _ds(m, "concrete", p0, p1, p2, p3, CONCRETE)
    # top rail
    pts = [(a[0] + d[0] * s, a[1] + d[1] * s) for s in np.arange(0, L + 0.1, 2.0)]
    if (pts[-1][0] - a[0]) ** 2 + (pts[-1][1] - a[1]) ** 2 < 0.5: pts[-1] = (b[0], b[1])
    m.tube("rail", [(x, y, ground(x, y) + h) for x, y in pts], 0.025, sides=4, color=METAL_D)
    # bars
    k = max(1, int(round(L / FENCE_PITCH)))
    for i in range(1, k):
        t = i / k
        x, y = a[0] + d[0] * L * t, a[1] + d[1] * L * t
        zb = ground(x, y)
        m.box("metal", (x, y, zb + (0.30 + h) / 2), (0.035, 0.035, h - 0.30), rot=ang,
              color=METAL, bottom=False)
    # posts
    k = max(1, int(round(L / POST_STEP)))
    for i in range(k + 1):
        t = i / k
        x, y = a[0] + d[0] * L * t, a[1] + d[1] * L * t
        m.box("metal_dark", (x, y, ground(x, y) + (h + 0.1) / 2), (0.09, 0.09, h + 0.1),
              rot=ang, color=METAL_D, bottom=False)


def _clothes(m, p, q, r, h=2.4, sag=0.28):
    """Two posts, a sagging wire and a couple of things hanging on it."""
    p = np.asarray(p, float); q = np.asarray(q, float)
    d = q - p; L = float(np.hypot(*d)); u = d / L
    for e in (p, q):
        m.tube("wood", [(e[0], e[1], ground(e[0], e[1]) - 0.05),
                        (e[0], e[1], ground(e[0], e[1]) + h)], 0.05, sides=5, color=WOOD)
    mid = (p + q) / 2
    zm = ground(mid[0], mid[1]) + h - sag
    zp = ground(p[0], p[1]) + h; zq = ground(q[0], q[1]) + h
    m.tube("metal_dark", [(p[0], p[1], zp), (mid[0], mid[1], zm), (q[0], q[1], zq)],
           0.012, sides=4, color=METAL_D)
    for i, t in enumerate((0.3, 0.55)):
        c = p + u * L * t
        zt = zp + (zq - zp) * t - sag * math.sin(math.pi * t)
        w = 0.65 + 0.25 * r.random()
        a = (c[0] - u[0] * w / 2, c[1] - u[1] * w / 2, zt)
        b = (c[0] + u[0] * w / 2, c[1] + u[1] * w / 2, zt)
        _ds(m, "fabric", a, b, (b[0], b[1], zt - 1.05), (a[0], a[1], zt - 1.05),
            CLOTH[(i + int(r.random() * 4)) % 4])


def _site_fence(m, a, b, r):
    """Corrugated sheet on posts: one dusty panel band per 2.4 m."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d)); u = d / L
    ang = math.degrees(math.atan2(u[1], u[0]))
    n = max(1, int(round(L / SITE_PANEL)))
    for i in range(n):
        p = a + u * L * i / n; q = a + u * L * (i + 1) / n
        z0, z1 = ground(p[0], p[1]), ground(q[0], q[1])
        col = SHEET[i % 4] if r.random() < 0.8 else "#8d7f6d"   # the odd rusty panel
        _ds(m, "metal", (p[0], p[1], z0 - 0.05), (q[0], q[1], z1 - 0.05),
            (q[0], q[1], z1 + SITE_H), (p[0], p[1], z0 + SITE_H), col)
    for i in range(n + 1):
        t = i / n
        x, y = a[0] + u[0] * L * t, a[1] + u[1] * L * t
        m.box("metal_dark", (x, y, ground(x, y) + (SITE_H + 0.15) / 2),
              (0.09, 0.09, SITE_H + 0.15), rot=ang, color=METAL_D, bottom=False)


def _flowerbed(m, cx, cy, w, h, r):
    """Kerbed rectangle: soil, a low green groundcover mass, small flowers in drifts."""
    zb = ground(cx, cy)
    outer = [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]
    wi, hi = w / 2 - 0.12, h / 2 - 0.12
    inner = [(cx - wi, cy - hi), (cx + wi, cy - hi), (cx + wi, cy + hi), (cx - wi, cy + hi)]
    m.prism("kerb", outer, zb - 0.06, zb + 0.20, holes=[inner], color=CONCRETE)
    m.polygon("soil", inner, z=lambda xs, ys: ground(xs, ys) + 0.12)
    # low groundcover blob so the bed is not loose cubes floating on bare soil
    cover = [(cx + (x - cx) * 0.86 + r.uniform(-0.15, 0.15),
              cy + (y - cy) * 0.86 + r.uniform(-0.15, 0.15)) for x, y in inner]
    # untinted: a colour tint multiplied by the texture reads near-black
    m.prism("grass", cover, zb + 0.02, zb + 0.22)
    # flowers in a few drifts, mostly small heads above the green mass
    for _ in range(5):
        fx = cx + r.uniform(-wi, wi) * 0.75; fy = cy + r.uniform(-hi, hi) * 0.7
        for j in range(r.randrange(5, 9)):
            x = fx + r.uniform(-0.22, 0.22); y = fy + r.uniform(-0.16, 0.16)
            z = ground(x, y) + 0.22
            s = 0.07 + 0.05 * r.random()
            hgt = s * (1.7 + 1.1 * r.random())
            col = LEAF_G if r.random() < 0.35 else FLOWER[r.randrange(len(FLOWER))]
            if j % 2:
                _ds(m, "flat", (x, y - s, z), (x, y + s, z),
                    (x, y + s, z + hgt), (x, y - s, z + hgt), col)
            else:
                _ds(m, "flat", (x - s, y, z), (x + s, y, z),
                    (x + s, y, z + hgt), (x - s, y, z + hgt), col)


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    r = rng(cell, "details")
    if lod >= 2:
        return
    # --- dirt back-alley track (and at lod 1 the track is all that is left)
    line = shapely.LineString(TRACK)
    g = line.buffer(1.05, quad_segs=6)
    for x, y, rr in ((1843.0, 3280.2, 1.5), (1862.0, 3277.6, 1.6), (1876.0, 3276.0, 1.4),
                     (1891.0, 3273.6, 1.5), (1905.0, 3272.6, 1.3)):
        g = g.union(shapely.buffer(shapely.Point(x, y), rr, quad_segs=8))
    m.drape("soil", g, TRACK_DZ, 2.0)
    for x, y in ((1850.0, 3279.6), (1870.0, 3276.2), (1896.0, 3273.2)):
        m.drape("gravel", shapely.buffer(shapely.Point(x, y), 1.1, quad_segs=8), GRAVEL_DZ, 2.0)
    if lod >= 1:
        return
    # --- yard fences behind the row + the alley closing fence
    for x0, y, x1 in FENCES:
        _bar_fence(m, (x0, y), (x1, y), r)
    # --- rainwater pipes on the blank north faces of the row
    for bid, x0, x1, yn in ROW:
        z1 = D.by_id[bid].z1 - 0.4
        for x in (x0 + 0.35, (x0 + x1) / 2, x1 - 0.35):
            y = yn + 0.07
            m.tube("metal_dark", [(x, y, ground(x, y) + 0.1), (x, y, z1)], 0.06,
                   sides=5, color="#8e8e88")
    # --- clothes lines in the strip between fence and track
    for p, q in CLOTHES:
        _clothes(m, p, q, r)
    # --- a couple of trash bags where the track bends
    for x, y in ((1868.5, 3275.4), (1894.5, 3273.4)):
        m.box("plastic", (x, y, ground(x, y) + 0.18), (0.55, 0.42, 0.36),
              rot=r.uniform(0, 180), color="#3a3835")
    # --- transformer cabin by the Козлодуй service road
    x, y = TRANSF
    zb = ground(x, y)
    m.box("concrete", (x, y, zb + 0.08), (1.8, 1.2, 0.16), color=CONCRETE)
    m.box("metal", (x, y, zb + 0.16 + 0.85), (1.6, 1.0, 1.7), color="#7f8a80")
    _ds(m, "metal_dark", (x - 0.55, y - 0.501, zb + 0.2), (x + 0.55, y - 0.501, zb + 0.2),
        (x + 0.55, y - 0.501, zb + 1.7), (x - 0.55, y - 0.501, zb + 1.7), "#6e7a72")
    for v in range(3):
        _ds(m, "metal_dark", (x - 0.5, y - 0.502, zb + 1.75 - v * 0.09),
            (x + 0.5, y - 0.502, zb + 1.75 - v * 0.09),
            (x + 0.5, y - 0.502, zb + 1.79 - v * 0.09),
            (x - 0.5, y - 0.502, zb + 1.79 - v * 0.09), METAL_D)
    # --- construction plot: corrugated fence on the open east side + stubs
    for a, b in SITE_FENCE:
        _site_fence(m, a, b, r)
    # --- site office container
    x, y = CABIN
    zb = ground(x, y)
    m.box("metal", (x, y, zb + 1.3), (2.9, 2.4, 2.6), color="#5b7488")
    _ds(m, "door", (x - 1.451, y - 0.5, zb + 0.05), (x - 1.451, y + 0.4, zb + 0.05),
        (x - 1.451, y + 0.4, zb + 2.05), (x - 1.451, y - 0.5, zb + 2.05), "#4a5f70")
    _ds(m, "glass_shop", (x - 1.451, y + 0.6, zb + 1.0), (x - 1.451, y + 1.1, zb + 1.0),
        (x - 1.451, y + 1.1, zb + 1.9), (x - 1.451, y + 0.6, zb + 1.9), "#5d707c")
    # --- two kerbed flowerbeds
    for cx, cy, w, h in BEDS:
        _flowerbed(m, cx, cy, w, h, r)


# ------------------------------------------------------------------ place
def place(cell):
    """Props the auto-placers do not know about: seating at the playground,
    bins by the track, parking-lot lighting, a bike rack by the cafe."""
    g = ground
    yield "furniture/bench", 1976.0, 3391.0, g(1976.0, 3391.0) + 0.06, 0.0, 1.0
    yield "furniture/bin_steel", 1980.0, 3386.0, g(1980.0, 3386.0) + 0.06, 20.0, 1.0
    yield "furniture/trashbag", 1890.5, 3276.5, g(1890.5, 3276.5) + 0.06, 35.0, 1.0
    yield "furniture/trashbag", 1852.5, 3279.2, g(1852.5, 3279.2) + 0.06, 120.0, 1.0
    yield "furniture/trashbag", 1900.9, 3250.6, g(1900.9, 3250.6) + 0.06, 260.0, 1.0
    yield "furniture/bike_rack", 1836.0, 3396.0, g(1836.0, 3396.0) + 0.06, 90.0, 1.0
    yield "lights/lamp_park", 1871.5, 3191.5, g(1871.5, 3191.5), 45.0, 1.0
    yield "lights/lamp_park", 1900.0, 3238.0, g(1900.0, 3238.0), 225.0, 1.0