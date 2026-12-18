"""c06_-8 - the village cemetery on the slope below Boyana.

What is in the map data: the cemetery area, the footway paths inside it, the
church, the hall, two sheds, the parking and the service road, 135 trees, two
fountains and four light poles.  What a real cemetery has but the data does
not, so it is built here: the entrance gate in the wall gap (the wall itself
belongs to the neighbouring cell and is drawn by the shared barriers module),
the rows of grave stones in the three grave blocks between the footways, two
round flower beds, benches and park lamps on the church plaza, and a gravel
apron around each fountain.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng

# ------------------------------------------------------------------ sizes (m)
POST_S = 0.5           # gate pier
POST_H = 2.3
CAP_S = 0.62
CAP_T = 0.08
SIGN_L, SIGN_H, SIGN_T = 1.8, 1.1, 0.22   # plain name board by the gate
ROW_P = 2.6            # grave row pitch, north-south
ST_P = 1.35            # grave stone pitch, east-west
STONE_S = (0.78, 0.16, 0.65)
SINK = 0.08            # stones sink a little into the soil
CROSS_P = 0.25         # share of grave plots with a cross
EMPTY_P = 0.12         # share of empty plots
TREE_CLEAR = 1.5       # keep stones this far from a tree trunk
FW_CLEAR = 1.7         # ... and from a footway centre line
BED_CLEAR = 2.6
BED_R = 1.9
PAVE_Z = 0.13          # the shared paths module lays paving this high
PLASTER = "#cfc9ba"
CAP_COL = "#a4a096"
CURB = "#a8a49a"
STONES = ("#c9c5bb", "#b8b4aa", "#d0ccc2", "#a8a49a", "#9b978d")
WOOD_COL = "#7b6a52"

G1 = (-509.2, -3086.9)   # the wall gap: west end of the entrance
G2 = (-499.2, -3062.8)   # ... east end
_GV = (G2[0] - G1[0], G2[1] - G1[1])
_GVL = math.hypot(*_GV)
GAP_D = (_GV[0] / _GVL, _GV[1] / _GVL)
BEDS = ((-470.0, -3092.0), (-434.0, -3090.0))
BENCHES = ((-460.0, -3096.0), (-468.0, -3088.0), (-460.0, -3102.0), (-466.0, -3080.0))
LAMPS = ((-505.0, -3088.0), (-500.0, -3092.0), (-496.0, -3098.0),
         (-492.0, -3104.0), (-480.0, -3106.0), (-460.0, -3100.0))
BINS = ((-497.0, -3090.0), (-458.0, -3100.0))
FOUNTAINS = ((-482.5, -3092.5), (-492.5, -3121.2))


def _gate(m):
    """Two plaster piers with concrete caps in the wall gap, and a plain
    framed name board standing on the plaza beside the entrance."""
    for (x, y) in (G1, G2):
        g = ground(x, y)
        m.box("plaster", (x, y, g - 0.1 + (POST_H + 0.2) / 2), (POST_S, POST_S, POST_H + 0.2), color=PLASTER)
        m.box("concrete", (x, y, g + POST_H + CAP_T / 2), (CAP_S, CAP_S, CAP_T), color=CAP_COL)
    ang = math.degrees(math.atan2(GAP_D[1], GAP_D[0]))
    bx = G1[0] + GAP_D[0] * 3.0 + GAP_D[1] * 1.6        # 1.6 m into the cemetery side
    by = G1[1] + GAP_D[1] * 3.0 - GAP_D[0] * 1.6
    g = ground(bx, by)
    m.box("plaster", (bx, by, g + 0.10 + SIGN_H / 2), (SIGN_L, SIGN_T, SIGN_H), rot=ang, color=PLASTER)
    m.box("concrete", (bx, by, g + 0.10 + SIGN_H + 0.03), (SIGN_L + 0.12, SIGN_T + 0.10, 0.06), rot=ang, color=CAP_COL)


def build(cell, m, lod):
    r = rng(cell, "details")
    _gate(m)
    if lod:
        return

    bx = D.cells[cell]["bounds"]
    cem = Polygon(next(a for a in D.areas if a["id"] == "w507004903")["ring"])
    plaza = Polygon(next(a for a in D.areas if a["id"] == "w413870470")["ring"])
    fws = [LineString(q["pts"]) for q in D.roads if q["kind"] == "footway" and q.get("cell") == cell]
    trees = [(p["x"], p["y"]) for p in D.points["tree"]
             if bx[0] - 2 <= p["x"] <= bx[2] + 2 and bx[1] - 2 <= p["y"] <= bx[3] + 2]

    # ---- grave stones: rows of little headstones in the three blocks
    for (x0, x1, y0, y1) in ((-434, -406, -3134, -3106), (-462, -416, -3158, -3141),
                             (-434, -402, -3099, -3060)):
        nx, ny = int((x1 - x0) / ST_P), int((y1 - y0) / ROW_P)
        for iy in range(ny):
            y = y0 + ROW_P * (iy + 0.5)
            for ix in range(nx):
                x = x0 + ST_P * (ix + 0.5)
                p = Point(x, y)
                if not cem.contains(p) or plaza.contains(p): continue
                if any(f.distance(p) < FW_CLEAR for f in fws): continue
                if any(math.hypot(x - tx, y - ty) < TREE_CLEAR for tx, ty in trees): continue
                if any(math.hypot(x - cx, y - cy) < BED_CLEAR for cx, cy in BEDS): continue
                if r.random() < EMPTY_P: continue
                g = ground(x, y)
                rot = r.uniform(-0.05, 0.05)
                col = r.choice(STONES)
                if r.random() < CROSS_P:
                    m.box("concrete", (x, y, g - SINK + 0.50), (0.14, 0.14, 1.00), rot=rot, color=col)
                    m.box("concrete", (x, y, g - SINK + 0.68), (0.50, 0.12, 0.12), rot=rot, color=col)
                else:
                    m.box("concrete", (x, y, g - SINK + STONE_S[2] / 2), STONE_S, rot=rot, color=col)

    # ---- round flower beds: soil, a ring of curb stones
    for (cx, cy) in BEDS:
        g = ground(cx, cy)
        dz = PAVE_Z + 0.03 if plaza.contains(Point(cx, cy)) else 0.05
        m.drape("soil", Point(cx, cy).buffer(BED_R - 0.1, 12), dz=dz, step=2.0)
        for i in range(16):
            a = 2 * math.pi * i / 16
            m.box("stone", (cx + BED_R * math.cos(a), cy + BED_R * math.sin(a), g + dz + 0.13),
                  (0.75, 0.20, 0.42), rot=math.degrees(a) + 90, color=CURB)

    # ---- gravel apron around each fountain
    for (fx, fy) in FOUNTAINS:
        dz = PAVE_Z + 0.03 if plaza.contains(Point(fx, fy)) else 0.02
        m.drape("gravel", Point(fx, fy).buffer(2.0, 10), dz=dz, step=2.0)


def place(cell):
    """Benches, park lamps and bins on the church plaza, all on the paving."""
    for (x, y) in BENCHES:
        ang = math.degrees(math.atan2(-3089.0 - y, -455.0 - x)) + 90
        yield "furniture/bench_iron", x, y, ground(x, y) + PAVE_Z, ang, 1.0
    for (x, y) in LAMPS:
        yield "lights/lamp_park", x, y, ground(x, y) + PAVE_Z, 0.0, 1.0
    for (x, y) in BINS:
        yield "furniture/bin_steel", x, y, ground(x, y) + PAVE_Z, 40.0, 1.0