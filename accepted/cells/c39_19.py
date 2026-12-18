"""c39_19 - Poduyane east half: the 1962 slab (w166205667) with its empty back yard
towards Златоструй street, the fuel station north of the kiosk, the little playground
in the yard, the fenced construction plot and the garage row.

build(): paved forecourt strip along the slab + footpaths down to the street,
         sand bed under the playground equipment, fuel canopy with pump islands,
         hoarding fence round the construction plot.
place(): benches / bins / bike racks on the forecourt, playground equipment,
         parent bench, shrubs on the grass plot by the fuel station.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces

# ----------------------------------------------------------------- the slab face
# w166205667 south face: A -> B, outward normal n (points to the street, south)
SA = (6094.6, 2304.9)
SDIR = (0.96884, 0.24755)              # along the face, towards B
SNO = (0.24755, -0.96884)              # outward (away from the wall)
STRIP = (1.0, 104.0, 0.8, 3.3)         # t0, t1, offset0, offset1 of the forecourt
PATHS = (20.0, 55.0, 90.0)             # t of the three footpaths to the street
BENCH_T = (8.0, 38.0, 72.0, 100.0)     # benches between the paths
BIKE_T = (48.0, 82.0)

# ----------------------------------------------------------------- the fuel站 canopy
FZ = None                              # reference ground, set in build
FC = (6006.0, 2306.5)                  # canopy centre (north of the kiosk)
F_ROOF = (9.6, 6.1, 0.30)              # w, d, thickness
F_BAND = (9.95, 6.45, 0.22)
F_COLS = ((6002.6, 2304.9), (6009.4, 2304.9), (6002.6, 2308.1), (6009.4, 2308.1))
F_ISLES = (2305.4, 2307.6)             # pump island centre lines
F_PUMPS = (6003.9, 6008.1)

# ----------------------------------------------------------------- the playground
PLAY = (6189.0, 2312.5)
PLAY_R = 4.5

# ----------------------------------------------------------------- the construction plot
PLOT = ((6107.5, 2236.7), (6108.0, 2259.8), (6117.9, 2260.2))   # W edge, N edge; east = garage wall
PLOT_S = ((6118.3, 2233.7), (6107.5, 2236.7))                   # south edge, gate in the middle

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "yard": 0.06, "wood": 0.06,
       "playground": 0.06, "flowerbed": 0.06}
GRASS_PLOT = ((6017.0, 2320.1), (6025.7, 2286.7), (6054.4, 2291.1), (6056.9, 2292.1),
              (6058.5, 2294.2), (6055.4, 2300.2), (6049.6, 2308.8), (6042.4, 2316.0),
              (6035.5, 2322.3), (6028.2, 2325.3), (6023.1, 2325.5), (6019.1, 2322.9))


def _fp(t, off):
    """point on the slab face frame: t along the face, off metres out from the wall"""
    return (SA[0] + SDIR[0] * t + SNO[0] * off, SA[1] + SDIR[1] * t + SNO[1] * off)


def _z(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt):
            return float(ground(x, y)) + _DZ.get(k, 0.0)
    return float(ground(x, y))


# ----------------------------------------------------------------- build
def build(cell, m, lod):
    if cell != "c39_19":
        return
    global FZ
    FZ = float(ground(*FC))
    sf = surfaces(cell)
    r = rng("c39_19", "yard")

    # ---- forecourt strip along the slab (paving, 7 cm above the yard)
    t0, t1, o0, o1 = STRIP
    strip = LineString([_fp(t0, o0), _fp(t1, o0), _fp(t1, o1), _fp(t0, o1), _fp(t0, o0)])
    m.drape("paving_slab", shapely.Polygon(strip.coords), 0.13, step=2.0)

    # ---- footpaths from the strip down to the pavement by the street
    pav = sf.get("pavement")
    for t in PATHS:
        S = _fp(t, o1 - 0.02)
        E = (S[0], S[1] - 30.0)                       # probe south for the pavement edge
        for yy in [S[1] - 3.6 - 0.25 * k for k in range(120)]:
            pt = Point(S[0], yy)
            if pav is not None and shapely.covers(pav, pt):
                E = (S[0], yy + 0.45)
                break
        conn = LineString([S, E]).buffer(1.1, cap_style="flat")
        if pav is not None:
            conn = conn.difference(pav.buffer(0.15))
        m.drape("paving_slab", conn, 0.13, step=1.6)

    # ---- playground sand bed (4 cm above the yard, like a raked sand plot)
    m.drape("sand", Point(*PLAY).buffer(PLAY_R, 18), 0.10, step=1.2)

    # ---- fuel canopy north of the kiosk: layered flat roof, 4 posts, 2 island rows
    gz = FZ
    m.box("metal", (FC[0], FC[1], gz + 4.78), F_BAND, color="#cfd1cf")               # fascia band, light soffit
    m.box("metal", (FC[0], FC[1], gz + 4.95), F_ROOF, color="#d9d7d0")               # roof slab
    m.box("metal", (FC[0], FC[1], gz + 5.13), (9.0, 5.5, 0.10), color="#c9c7c1")     # top plate
    for x, y in F_COLS:
        m.box("metal", (x, y, gz + 2.35), (0.35, 0.35, 5.3), color="#b4b7b9")
    for iy in F_ISLES:
        m.box("concrete", (FC[0], iy, gz + 0.07), (5.6, 0.7, 0.14), color="#a19d92")  # island kerb
        for px in F_PUMPS:
            m.box("metal", (px, iy, gz + 0.79), (0.42, 0.34, 1.30), color="#cfccc3")  # pump body
            m.box("metal", (px, iy, gz + 1.58), (0.50, 0.42, 0.28), color="#8d9093")  # pump head

    # ---- hoarding fence round the construction plot (east side = the garage wall)
    _fence(m, *PLOT[0], *PLOT[1])                     # west
    _fence(m, *PLOT[1], *PLOT[2])                     # north
    _fence(m, *PLOT_S[0], *PLOT_S[1], gate=True)      # south, gate gap in the middle


def _fence(m, x0, y0, x1, y1, gate=False):
    """concrete base + posts + grey hoarding panels along one plot edge"""
    r = rng((x0 * 10 + y0), "fence")
    L = math.dist((x0, y0), (x1, y1))
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    gz = float(ground((x0 + x1) / 2, (y0 + y1) / 2))
    n = max(2, round(L / 2.5))
    seg = L / n
    m.box("concrete", (x0 + ca * L / 2, y0 + sa * L / 2, gz + 0.05), (L, 0.14, 0.40), rot=ang, color="#a5a196")
    for i in range(n + 1):
        u = i * seg
        m.box("metal", (x0 + ca * u, y0 + sa * u, gz + 1.30), (0.10, 0.10, 3.0), rot=ang, color="#7c8183")
    tones = ("#787e80", "#828886", "#6f7577")
    for i in range(n):
        u = (i + 0.5) * seg
        if gate and 0.32 * L < u < 0.52 * L:      # one panel-wide gate gap
            continue
        m.box("metal", (x0 + ca * u, y0 + sa * u, gz + 1.25), (seg - 0.14, 0.05, 2.15),
              rot=ang, color=tones[r.randrange(len(tones))])


# ----------------------------------------------------------------- place
def place(cell):
    if cell != "c39_19":
        return
    sf = surfaces(cell)
    r = rng("c39_19", "forecourt")

    # ---- benches, bins, bike racks along the slab
    for t in BENCH_T:
        x, y = _fp(t, 2.2)
        yield "furniture/bench", x, y, _z(sf, x, y), 104.3 + r.uniform(-4, 4), 1.0
    for t in (t_ + 3.0 for t_ in BENCH_T):
        x, y = _fp(t, 3.9)
        yield "furniture/bin_steel", x, y, _z(sf, x, y), r.uniform(0, 360), 1.0
    for t in BIKE_T:
        x, y = _fp(t, 2.0)
        yield "furniture/bike_rack", x, y, _z(sf, x, y), -75.7, 1.0

    # ---- the playground in the yard
    zp = float(ground(*PLAY)) + 0.10
    yield "furniture/slide", 6186.3, 2312.8, zp, 20.0, 1.0
    yield "furniture/swing", 6190.8, 2310.4, zp, 70.0, 1.0
    yield "furniture/climbing_frame", 6189.5, 2314.8, zp, 0.0, 0.9
    yield "furniture/spring_rider", 6187.0, 2310.3, zp, 200.0, 1.0
    yield "furniture/spring_rider", 6192.4, 2312.9, zp, 120.0, 1.0
    # parent bench and bin at the edge of the sand, facing the set
    yield "furniture/bench", 6184.8, 2316.2, zp, -41.0, 1.0
    yield "furniture/bin_stone", 6186.2, 2317.2, zp, 0.0, 1.0

    # ---- site container by the construction gate
    yield "furniture/container_green", 6113.5, 2237.6, float(ground(6113.5, 2237.6)), -15.5, 1.0

    # ---- shrubs on the grass plot between the fuel站 and the street
    poly = shapely.Polygon(GRASS_PLOT).buffer(-2.0)
    pts = []
    x0, y0, x1, y1 = poly.bounds
    for yy in range(int(y0) + 1, int(y1), 3):
        for xx in range(int(x0) + 1, int(x1), 4):
            if poly.contains(Point(xx + r.uniform(0, 3), yy + r.uniform(0, 3))) and len(pts) < 9:
                pts.append((xx, yy))
    for i, (x, y) in enumerate(pts[:8]):
        yield ("trees/shrub", "trees/shrub_b")[i % 2], x, y, float(ground(x, y)) + 0.06, r.uniform(0, 360), 0.55