"""c11_06 - Belite brezi, the Nishava / Solun corner: courtyards between the 1980s blocks.

What the generic modules leave empty, filled here:
  - worn dirt paths the residents actually walk (playground -> pitches -> parking -> block doors)
  - clothes lines in the gaps between the 8-floor blocks (bl. 15/16/17/18)
  - small fenced gardens with tyre-low wire fencing beside those blocks
  - a sand box in the central playground
  - the cafe terrace of "Al Kris" (Nishava 76) on the pavement
  - round flower beds by the plaza, the fountain and the block entrances
  - a few picnic tables by the volleyball court
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, Point, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes (m) --------------------------------------------------------------------
WALK_W = 1.7           # worn path width
WALK_DZ = 0.075        # above terrain: just over the 0.06 grass drape
POST_H = 2.3           # clothes-line post
WIRE_Z = 2.05          # clothes wire height
GARD_H = 1.0           # garden fence post height
SAND_W = 3.0           # sand box side
SAND_H = 0.35          # sand box wall height
BED_R = (1.1, 1.9)     # flower bed radius range
PARASOL_R = 1.35       # cafe parasol radius
PARASOL_H = 2.45

CLOTH = ["#ddd8cd", "#b9c4cc", "#c8b8a2", "#93a2ad", "#d4c9b4", "#a8503f", "#7d8a94", "#c2cdd6"]   # sun-faded laundry
SOIL_C = "#a2937d"           # light tint over the soil texture: trodden bare earth


def _zones(cell):
    sf = surfaces(cell)
    def uni(*keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        g = shapely.union_all(gs) if gs else Polygon()
        shapely.prepare(g)
        return g
    return sf, uni("grass", "yard"), uni("grass", "yard", "playground", "path_paved", "pavement")


def _free(sf, x, y):
    """True where nothing stands: not a road, not a building."""
    pt = Point(x, y)
    for k in ("building", "carriageway", "tram_bed", "water", "cycleway", "steps"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt):
            return False
    return True


def _path(m, sf, open_, pts, w=WALK_W, r=None):
    """One worn path: dirt strip clipped to the open ground it crosses."""
    line = LineString(pts)
    piece = line.buffer(w / 2, cap_style=2).intersection(open_)
    for g in getattr(piece, "geoms", [piece]):
        if g.is_empty or g.geom_type != "Polygon" or g.area < 3.0:
            continue
        m.drape("soil", g, WALK_DZ, 2.0, color=SOIL_C)
        # a darker trodden centre
        c = line.buffer(w * 0.22, cap_style=2).intersection(g)
        for g2 in getattr(c, "geoms", [c]):
            if not g2.is_empty and g2.geom_type == "Polygon" and g2.area > 2.0:
                m.drape("soil", g2, WALK_DZ + 0.012, 2.0, color="#8d7f6a")


def _tube_post(m, x, y, z, h, rad, mat="wood", color=None):
    m.tube(mat, [(x, y, z - 0.1), (x, y, z + h)], rad, 6, color)


def _clothesline(m, x0, y0, x1, y1, zg, r):
    """Two posts, a sagging wire, a few pieces of laundry."""
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 3.0 or L > 14.0:
        return
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    for (px, py) in ((x0, y0), (x1, y1)):
        _tube_post(m, px, py, zg, POST_H, 0.045, "wood", "#6b5138")
    n = 5
    wire = []
    for i in range(n):
        t = i / (n - 1)
        x = x0 + (x1 - x0) * t; y = y0 + (y1 - y0) * t
        z = zg + WIRE_Z - 0.12 * math.sin(math.pi * t)
        wire.append((x, y, z))
    m.tube("metal_dark", wire, 0.012, 4, "#4a4642")
    k = r.randrange(2, 5)
    for i in range(k):
        t = r.uniform(0.12, 0.88)
        x = x0 + (x1 - x0) * t; y = y0 + (y1 - y0) * t
        z = zg + WIRE_Z - 0.12 * math.sin(math.pi * t)
        wd = r.uniform(0.7, 1.3); ln = r.uniform(0.9, 1.35)
        sag = r.uniform(-0.06, 0.06)
        col = r.choice(CLOTH)
        dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        nx, ny = -dy, dx
        a = (x - dx * wd / 2, y - dy * wd / 2, z)
        b = (x + dx * wd / 2, y + dy * wd / 2, z)
        for sgn in (1, -1):
            m.quad("fabric", (a[0], a[1], a[2]), (b[0], b[1], b[2]),
                   (b[0] + nx * 0.02 * sgn, b[1] + ny * 0.02 * sgn, b[2] - ln + sag),
                   (a[0] + nx * 0.02 * sgn, a[1] + ny * 0.02 * sgn, a[2] - ln + sag), col)


def _garden(m, x, y, w, h, rot, zg, r):
    """A small plot: low wire fence on wooden posts, tilled soil, a few rows."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def P(u, v):
        return (x + u * ca - v * sa, y + u * sa + v * ca)
    ring = [P(-w / 2, -h / 2), P(w / 2, -h / 2), P(w / 2, h / 2), P(-w / 2, h / 2)]
    n = max(3, round(max(w, h) / 2.0))
    for i in range(4):
        p0, p1 = ring[i], ring[(i + 1) % 4]
        seg = math.dist(p0, p1)
        for j in range(int(seg / 2.0) + 1):
            t = min(1.0, j * 2.0 / seg)
            px, py = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            _tube_post(m, px, py, zg, GARD_H, 0.035, "wood", "#75593d")
    for hz in (0.45, 0.85):
        m.tube("metal_dark", [(px, py, zg + hz) for px, py in ring + [ring[0]]], 0.008, 4, "#5a544c")
    bed = Polygon(ring).buffer(-0.15)
    m.drape("soil", bed, 0.10, 2.0, color="#8f7a5e")
    rows = max(2, int(h / 1.1))
    for i in range(rows):
        v = -h / 2 + 0.55 + i * (h - 1.1) / max(1, rows - 1)
        a, b = P(-w / 2 + 0.5, v), P(w / 2 - 0.5, v)
        m.box("hedge", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, zg + 0.10 + 0.14),
              (math.dist(a, b), 0.3, 0.28), rot, "#66744a")


def _sandbox(m, x, y, zg, r):
    h = SAND_H / 2
    for (dx, dy, sx, sy) in ((0, -SAND_W / 2, SAND_W + 0.24, 0.12), (0, SAND_W / 2, SAND_W + 0.24, 0.12),
                             (-SAND_W / 2, 0, 0.12, SAND_W), (SAND_W / 2, 0, 0.12, SAND_W)):
        m.box("wood", (x + dx, y + dy, zg + h - 0.05), (sx, sy, SAND_H + 0.1), 0, "#8a6f4e")
    m.drape("sand", sbox(x - SAND_W / 2, y - SAND_W / 2, x + SAND_W / 2, y + SAND_W / 2), 0.05, 1.0)


def _flowerbed(m, x, y, rad, zg, r):
    """Low concrete kerb ring, soil, a few dusty-green shrubs."""
    ring = [(x + rad * math.cos(t), y + rad * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 14)]
    m.prism("kerb", ring, zg, zg + 0.22, holes=[[(x + (rad - 0.12) * math.cos(t), y + (rad - 0.12) * math.sin(t))
             for t in np.linspace(0, 2 * math.pi, 14)][::-1]], color="#a9a396")
    m.drape("soil", Point(x, y).buffer(rad - 0.1, 10), 0.08, 2.0, color="#7d6a52")
    for i in range(r.randrange(5, 9)):
        t = r.uniform(0, 2 * math.pi); rr = r.uniform(0, rad - 0.45)
        sx, sy = x + rr * math.cos(t), y + rr * math.sin(t)
        m.box("hedge", (sx, sy, zg + 0.08 + r.uniform(0.15, 0.3)),
              (r.uniform(0.35, 0.6), r.uniform(0.35, 0.6), r.uniform(0.3, 0.6)),
              r.uniform(0, 180), r.choice(["#5f6e46", "#6d7a4e", "#57653f"]))


def _cafe_table(m, x, y, zg, r):
    m.tube("metal_dark", [(x, y, zg), (x, y, zg + 0.72)], 0.035, 6, "#4c4a46")
    m.revolve("plastic", [(0.0, 0.72), (0.42, 0.74), (0.42, 0.78), (0.0, 0.76)], (x, y, zg), 10, "#c9c2b2")
    for i in range(r.randrange(2, 4)):
        a = r.uniform(0, 2 * math.pi)
        cx, cy = x + 0.75 * math.cos(a), y + 0.75 * math.sin(a)
        m.box("plastic", (cx, cy, zg + 0.42), (0.42, 0.42, 0.05), math.degrees(a), "#8b94a0")
        m.box("plastic", (cx + 0.2 * math.cos(a), cy + 0.2 * math.sin(a), zg + 0.62),
              (0.05, 0.42, 0.4), math.degrees(a), "#8b94a0")


def _parasol(m, x, y, zg, r):
    m.tube("wood", [(x, y, zg), (x, y, zg + PARASOL_H)], 0.03, 6, "#7a6a52")
    m.revolve("fabric", [(0.0, PARASOL_H + 0.18), (PARASOL_R * 0.55, PARASOL_H - 0.05),
                         (PARASOL_R, PARASOL_H - 0.42), (PARASOL_R, PARASOL_H - 0.46),
                         (0.0, PARASOL_H + 0.14)], (x, y, zg), 10, r.choice(["#a3543c", "#b06a4a", "#8f9a86"]))


# ------------------------------------------------------------------- the cell
def build(cell, m, lod):
    if lod > 0:
        return
    sf, open_, hard = _zones(cell)
    r = rng(cell, "yard")

    # ---- worn paths: the routes people really take ------------------------------
    paths = [
        # central playground -> volleyball court -> big car park
        [(489, -266), (497, -274), (505, -283)],
        [(505, -285), (512, -297), (517, -310)],
        # playground -> towards TP V and the Solun-side doors
        [(492, -262), (505, -258), (517, -255), (528, -252)],
        # playground -> bl. 22 / west side
        [(483, -262), (472, -258), (462, -255)],
        # from the 8-floor blocks up to the parking and the pitches
        [(515, -320), (511, -338), (508, -356), (506, -372)],
        [(517, -318), (528, -330), (538, -344)],
        # fountain park: along the grass to the north benches
        [(419, -315), (417, -300), (419, -285), (423, -272)],
    ]
    for pts in paths:
        _path(m, sf, open_, pts, WALK_W * r.uniform(0.9, 1.15), r)

    # ---- clothes lines in the gaps between bl. 15/16/17/18 ----------------------
    lines = [(531, -352, 536, -347), (512, -352, 517, -357), (543, -338, 549, -336),
             (528, -374, 533, -371), (503, -366, 499, -371)]
    for x0, y0, x1, y1 in lines:
        if not all(_free(sf, x, y) for (x, y) in ((x0, y0), (x1, y1))):
            continue
        zg = ground(x0, y0)
        if not R.in_lane((x0 + x1) / 2, (y0 + y1) / 2):
            _clothesline(m, x0, y0, x1, y1, zg, rng(x0, y0, "cl"))

    # ---- small fenced gardens by the 8-floor blocks -----------------------------
    gardens = [(530, -358, 5.0, 3.0, 20), (536, -364, 4.0, 3.0, -15), (526, -371, 5.5, 3.0, 8),
               (497, -352, 4.5, 3.0, 65), (546, -344, 4.0, 2.6, 30), (509, -379, 5.0, 3.0, -10)]
    for x, y, w, h, rot in gardens:
        corners = []
        ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
            corners.append((x + u * ca - v * sa, y + u * sa + v * ca))
        if not all(_free(sf, px, py) for px, py in corners):
            continue
        if R.in_lane(x, y):
            x, y = R.push_out(x, y)
            if x is None:
                continue
        _garden(m, x, y, w, h, rot, ground(x, y), rng(x, y, "gd"))

    # ---- sand box in the central playground -------------------------------------
    if _free(sf, 490, -260) and not R.in_lane(490, -260):
        _sandbox(m, 490, -260, ground(490, -260), r)

    # ---- cafe terrace of Al Kris, Nishava 76 ------------------------------------
    # the cafe door is at the SW corner of the building (edge 0); terrace on the
    # pavement just past that corner, deck turned to face the facade (38 deg)
    tx, ty, ang = 529.5, -256.0, 38.0
    if _free(sf, tx, ty) and not R.in_lane(tx, ty):
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        deck = []
        for u, v in ((-2.25, -1.3), (2.25, -1.3), (2.25, 1.3), (-2.25, 1.3)):
            deck.append((tx + u * ca - v * sa, ty + u * sa + v * ca))
        m.drape("paving_slab", Polygon(deck), 0.145, 2.0, color="#b6ac97")
        zg = ground(tx, ty)
        for (u, v) in ((-1.1, 0.0), (1.1, 0.15)):
            px, py = tx + u * ca - v * sa, ty + u * sa + v * ca
            _cafe_table(m, px, py, zg, rng(px, py, "tb"))
        _parasol(m, tx - 1.1 * ca, ty - 1.1 * sa, zg, rng(tx, ty, "p1"))
        _parasol(m, tx + 1.1 * ca + 0.15 * -sa, ty + 1.1 * sa + 0.15 * ca, zg, rng(tx, ty, "p2"))
        for i in (-1, 1):     # planters at the ends of the deck
            px, py = tx + i * 2.0 * ca, ty + i * 2.0 * sa
            m.box("concrete", (px, py, zg + 0.32), (0.7, 0.7, 0.6), ang, "#a49b8b")

    # ---- round flower beds ------------------------------------------------------
    beds = [(498, -256, None), (417, -313, None), (534, -263, None), (490, -226, None),
            (556, -300, None), (462, -300, None)]
    for x, y, rad in beds:
        rad = rad or r.uniform(*BED_R)
        if not _free(sf, x, y) or R.in_lane(x, y) or not shapely.covers(hard, Point(x, y)):
            continue
        _flowerbed(m, x, y, rad, ground(x, y), rng(x, y, "fb"))


def place(cell):
    """A few picnic tables by the volleyball court and the big car park."""
    sf, open_, hard = _zones(cell)
    spots = [(497, -289, 20), (502, -292, -35), (511, -312, 80), (494, -271, 60), (423, -319, 0)]
    for x, y, rot in spots:
        if not _free(sf, x, y) or R.in_lane(x, y):
            continue
        if not shapely.covers(hard, Point(x, y)):
            continue
        yield "furniture/picnic_table", x, y, ground(x, y) + 0.02, rot, 1.0