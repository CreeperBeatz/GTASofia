"""c08_36 — the old low neighbourhood west of Танкист: 1-2 floor houses, the garage
row, the car wash, the two shops with their big customer parking, the little park
and playground at the north-west.

From the photos: trodden earth paths between the house gardens and the parking,
the park with benches and a notice board, the playground on sand, cabinets by the
ATMs, bollards along the lot. The houses and shops speak for themselves.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces


# ---------- helpers (this file stands alone) ----------

def _near(g, p):
    return nearest_points(Point(p), g)[1].coords[0]


def _strip(m, mat, a, b, w, dz=0.04, color=None):
    m.drape(mat, LineString([a, b]).buffer(w / 2, cap_style=2), dz=dz, step=2.0, color=color)


def _pad(m, mat, cx, cy, w, h, rot=0.0, dz=0.05, color=None):
    r = math.radians(rot)
    ca, sa = math.cos(r), math.sin(r)
    pts = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        x, y = sx * w / 2, sy * h / 2
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    m.drape(mat, Polygon(pts), dz=dz, step=2.0, color=color)


# ---------- the cell ----------

def build(cell, m, lod):
    if lod >= 1:
        return
    sf = surfaces(cell)
    pav = sf.get("pavement")
    pp = sf.get("path_paved")

    # ---- earth paths: from the house lane to the parking and the playground ----
    routes = [
        ((-95, 5704), (-120, 5730)),       # house lane -> toward the park
        ((-120, 5730), (-146, 5744)),      # -> the playground
        ((-146, 5744), (-160, 5762)),      # through the park
        ((-160, 5762), (-178, 5772)),      # -> the ATMs by the west edge
        ((-86, 5700), (-84, 5676)),        # house lane -> toward the garages
        ((-34, 5761), (-30, 5753.5)),      # service road -> the shop front
    ]
    for a, b in routes:
        _strip(m, "soil", a, b, 1.6, color="#8a7a63")

    # ---- a worn cross-track in the park where people cut the corner ----
    _strip(m, "grass_dry", (-150, 5750), (-168, 5768), 3.0, dz=0.02)
    # ---- trodden path from the kiosk door to the shop parking ----
    _strip(m, "soil", (-17.5, 5784.5), (-23.0, 5777.0), 1.4, color="#8a7a63")

    # ---- the playground: sand ----
    _pad(m, "sand", -146.2, 5748.5, 12, 10, rot=8, dz=0.05)

    # ---- gravel apron in front of the shops and the car wash ----
    _pad(m, "gravel", -21.5, 5752.0, 14, 6, dz=0.03)


def place(cell):
    g = ground
    # ---- playground equipment ----
    cx, cy = -146.2, 5748.5
    yield "furniture/swing", cx - 2.5, cy + 1.5, g(cx - 2.5, cy + 1.5) + 0.05, 200, 1.0
    yield "furniture/slide", cx + 2.5, cy + 1.0, g(cx + 2.5, cy + 1.0) + 0.05, 10, 1.0
    yield "furniture/climbing_frame", cx - 1.0, cy - 2.5, g(cx - 1.0, cy - 2.5) + 0.05, 90, 1.0
    yield "furniture/seesaw", cx + 3.0, cy - 2.5, g(cx + 3.0, cy - 2.5) + 0.05, 170, 1.0
    yield "furniture/spring_rider", cx + 0.5, cy + 3.0, g(cx + 0.5, cy + 3.0) + 0.05, 320, 1.0
    # ---- the park: benches facing the playground, picnic tables, a notice board ----
    for x, y, rot in ((-147.5, 5757.5, 180), (-152.0, 5760.5, 215), (-156.5, 5762.5, 240), (-144.5, 5759.0, 120)):
        yield "furniture/bench", x, y, g(x, y) + 0.13, rot, 1.0
    for x, y, rot in ((-160.0, 5763.5, 30), (-166.0, 5763.0, 60)):
        yield "furniture/picnic_table", x, y, g(x, y), rot, 1.0
    yield "furniture/info_board", -156.5, 5755.0, g(-156.5, 5755.0), 250, 1.0
    # ---- bins: playground, park, the shop front, the kiosk ----
    for x, y in ((-148.5, 5752.0), (-157.0, 5761.0), (-13.5, 5753.0), (-24.0, 5750.5), (-10.5, 5786.0)):
        yield "furniture/bin_steel", x, y, g(x, y), rng(x, y, "bin").uniform(0, 360), 1.0
    # ---- cabinets by the coffee machines (the two mapped ATM points fall inside the
    #      neighbouring block, so the cabinets stand beside the vending machines) ----
    yield "furniture/cabinet_s", -185.2, 5657.8, g(-185.2, 5657.8), 250, 1.0
    yield "furniture/cabinet", -183.3, 5657.4, g(-183.3, 5657.4), 250, 1.2
    yield "furniture/cabinet_s", -181.8, 5656.2, g(-181.8, 5656.2), 250, 1.0
    # ---- bollards: along the shop front, and closing the park entry from the lot ----
    for i in range(6):
        x, y = -28.0 + i * 2.0, 5751.0
        yield "furniture/bollard", x, y, g(x, y), 0, 1.0
    for i in range(3):
        x, y = -139.5, 5748.0 + i * 2.0
        yield "furniture/bollard", x, y, g(x, y), 0, 1.0