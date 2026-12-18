"""c35_-21 - the Omnicar Auto Sofia dealership (shop=car, "Автосалон и сервиз").

One-storey showroom box on the wooded slope below the Ring Road, with its own
parking and a service road passing behind. What the generic modules leave empty:
the roadside pylon with the dealer's name in block letters, the mapped Renault
charging post by the showroom glass, a bin by the door, and the wheel-chocks /
bollards that make a forecourt read as a forecourt.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, kit
from ks import roads as R

CELL = "c35_-21"
X0, Y0, X1, Y1 = D.cells[CELL]["bounds"]
DEALER = "w596178424"

# ------------------------------------------------------------------ helpers (copied, this file stands alone)
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_ALLB = shapely.union_all([b.poly() for b in D.buildings if b.cell == CELL])


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and g.contains(p): return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and g.contains(p): return k
    return None


def _free(sf, x, y, margin=1.2):
    """True on open ground: not a road/building, out of the lanes, clear of every wall."""
    if _cls(sf, x, y) in (None, "building", "cut", "carriageway", "tram_bed", "water"): return False
    if R.in_lane(x, y, .5): return False
    if _ALLB.distance(Point(x, y)) < margin: return False
    return True


# ------------------------------------------------------------------ stroke lettering (Cyrillic, cap height 1)
# Polylines in units of the cap height; each consecutive pair is one stroke.
GLYPHS = {
    "А": [[(0, 0), (.31, .93), (.62, 0)], [(.14, .34), (.48, .34)]],
    "В": [[(0, 0), (0, .93)], [(0, .93), (.4, .93), (.5, .72), (.4, .52), (0, .52)],
          [(0, .52), (.44, .52), (.54, .26), (.44, 0), (0, 0)]],
    "И": [[(0, 0), (0, .93)], [(0, .93), (.55, 0)], [(.55, 0), (.55, .93)]],
    "К": [[(0, 0), (0, .93)], [(.58, .93), (.06, .42)], [(.14, .5), (.6, 0)]],
    "М": [[(0, 0), (0, .93)], [(0, .93), (.33, .35), (.66, .93)], [(.66, .93), (.66, 0)]],
    "Н": [[(0, 0), (0, .93)], [(.55, 0), (.55, .93)], [(0, .5), (.55, .5)]],
    "О": [[(.28, 0), (.5, .12), (.56, .46), (.5, .8), (.28, .93), (.06, .8), (0, .46), (.06, .12), (.28, 0)]],
    "Р": [[(0, 0), (0, .93)], [(0, .93), (.4, .93), (.52, .72), (.4, .5), (0, .5)]],
    "С": [[(.52, .78), (.28, .93), (.06, .78), (0, .46), (.06, .14), (.28, 0), (.52, .12)]],
    "Т": [[(0, .93), (.6, .93)], [(.3, .93), (.3, 0)]],
    "Ф": [[(.31, -.05), (.31, 1.0)],
          [(.58, .62), (.5, .84), (.31, .9), (.12, .84), (.04, .62), (.04, .34), (.12, .12), (.31, .06), (.5, .12), (.58, .34), (.58, .62)]],
    "Я": [[(.55, 0), (.55, .93)], [(.55, .93), (.2, .93), (.06, .78), (.06, .6), (.2, .5), (.4, .48)],
          [(.2, .48), (.02, 0)]],
}
ADV = .74


def _adv(c):
    return .36 if c == " " else ADV


def _text_width(s, h):
    return sum(_adv(c) * h for c in s)


def sign_text(m, org, adv, h, s, color, t):
    """Block letters standing on a panel face.  org = (x, y, z) of the first
    glyph's baseline-left corner; the glyphs advance along `adv` (the reader's
    right on that face); every quad faces outward (CCW seen from the reader);
    t = stroke width.  Winding a-, b-, b+, a+ faces (adv_y, -adv_x, 0)."""
    x = 0.0
    for ch in s:
        if ch == " ":
            x += _adv(ch) * h
            continue
        for pl in GLYPHS.get(ch, GLYPHS["О"]):
            for a, b in zip(pl, pl[1:]):
                ax, ay = x + a[0] * h, a[1] * h
                bx, by = x + b[0] * h, b[1] * h
                dx, dy = bx - ax, by - ay
                L = math.hypot(dx, dy) or 1.0
                px, py = -dy / L * t / 2, dx / L * t / 2
                m.quad("plastic",
                       (org[0] + adv[0] * (ax - px), org[1] + adv[1] * (ax - px), org[2] + ay - py),
                       (org[0] + adv[0] * (bx - px), org[1] + adv[1] * (bx - px), org[2] + by - py),
                       (org[0] + adv[0] * (bx + px), org[1] + adv[1] * (bx + px), org[2] + by + py),
                       (org[0] + adv[0] * (ax + px), org[1] + adv[1] * (ax + px), org[2] + ay + py),
                       color)
        x += _adv(ch) * h


# ------------------------------------------------------------------ pieces
def _pylon(m, x, y, rot, r, lod):
    """Roadside name pylon: steel legs, blue double-sided panel with a white
    frame, the dealer's name in white Cyrillic block letters on both faces.
    The name comes from the OSM data ("Омникар ауто София")."""
    z = float(ground(x, y))
    a = math.radians(rot)
    Rt = (math.cos(a), math.sin(a))            # panel right (along the face)
    Nrm = (-Rt[1], Rt[0])                      # panel normal, points at the road
    ca, sa = Rt
    # two legs
    for s in (-1, 1):
        px, py = x + ca * 1.55 * s, y + sa * 1.55 * s
        pz = float(ground(px, py))
        m.tube("metal_dark", [(px, py, pz - .05), (px, py, z + 2.6)], .07, 6, "#4a4f54")
    # frame + face (the white frame is shallower, so the blue face reads on both sides)
    cz = z + 3.35
    m.box("plastic", (x, y, cz), (3.35, .16, 2.00), rot, "#e8e6df")
    m.box("plastic", (x, y, cz), (3.15, .20, 1.80), rot, "#31588c")
    if lod > 0: return
    # letters on both faces: "ОМНИКАР" over "АВТО СОФИЯ"
    h1, h2 = .52, .30
    w1 = _text_width("ОМНИКАР", h1)
    w2 = _text_width("АВТО СОФИЯ", h2)
    for sgn in (1, -1):
        adv = (-Rt[0] * sgn, -Rt[1] * sgn)     # the reader's right on this face
        n = sgn * .135                         # 3.5 cm clear of the .10-deep face box
        ox, oy = x + Nrm[0] * n, y + Nrm[1] * n
        sign_text(m, (ox - adv[0] * w1 / 2, oy - adv[1] * w1 / 2, cz - .05), adv, h1, "ОМНИКАР", "#f0efe9", .068)
        sign_text(m, (ox - adv[0] * w2 / 2, oy - adv[1] * w2 / 2, cz - .47), adv, h2, "АВТО СОФИЯ", "#f0efe9", .039)


def _charge_post(m, x, y, rot, r, lod):
    """The mapped charging_station POI: a dark pedestal with a screen and a cable."""
    z = float(ground(x, y))
    m.box("metal", (x, y, z + .62), (.42, .34, 1.24), rot, "#3c464e")
    m.box("plastic", (x, y, z + 1.28), (.46, .38, .10), rot, "#2c343a")
    a = math.radians(rot)
    nx, ny = -math.sin(a), math.cos(a)
    # screen facing the forecourt
    sx, sy = x + nx * .18, y + ny * .18
    m.quad("flat", (sx - math.cos(a) * .13, sy - math.sin(a) * .13, z + 1.05),
           (sx + math.cos(a) * .13, sy + math.sin(a) * .13, z + 1.05),
           (sx + math.cos(a) * .13, sy + math.sin(a) * .13, z + .72),
           (sx - math.cos(a) * .13, sy - math.sin(a) * .13, z + .72), "#12181d")
    m.tube("metal_dark", [(sx, sy, z + .70), (sx + nx * .05, sy + ny * .05, z + .55)], .02, 5, "#1d2226")  # cable stub
    # status LED
    m.quad("flat", (sx - .03, sy - .03, z + 1.20), (sx + .03, sy + .03, z + 1.20),
           (sx + .03, sy + .03, z + 1.16), (sx - .03, sy - .03, z + 1.16), "#3f9e4e")


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if cell != CELL: return
    sf = surfaces(cell)
    r = rng(cell, "dealer")
    b = D.by_id[DEALER]
    ring = [tuple(p[:2]) for p in b["ring"]]
    cx = sum(p[0] for p in ring) / len(ring)
    cy = sum(p[1] for p in ring) / len(ring)

    # ---- the roadside pylon: near the parking entrance, facing the ring-road link
    # (parking_entrance maps at 5203.7,-5793.6; the road runs SE of the lot)
    pylon = None
    for cand in ((5208.0, -5762.0), (5210.0, -5766.0), (5204.0, -5748.0), (5207.0, -5751.0)):
        x, y = cand
        if _free(sf, x, y, 2.6) and X0 - 1.5 < x < X1 + 1.5 and Y0 - 1.5 < y < Y1 + 1.5:
            pylon = (x, y); break
    if pylon:
        x, y = pylon
        # face the nearest road so drivers see it
        near = min(D.in_cell("roads", CELL), key=lambda rr: LineString(rr["pts"]).distance(Point(x, y)))
        q = nearest_points(Point(x, y), LineString(near["pts"]))[1]
        rot = math.degrees(math.atan2(y - q.y, x - q.x)) + 90     # panel normal points at the road
        _pylon(m, x, y, rot, rng(x, y, "pylon"), lod)

    # ---- the mapped charging post beside the showroom glass (edge 1, at 18.5)
    e = b.edges[1]
    p, q = ring[1], ring[2]
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    wx, wy = p[0] + ux * 18.5, p[1] + uy * 18.5
    nx, ny = uy, -ux                                   # outward = away from the centroid
    if (wx + nx - cx) ** 2 + (wy + ny - cy) ** 2 < (wx - cx) ** 2 + (wy - cy) ** 2:
        nx, ny = -nx, -ny
    px, py = wx + nx * 1.9, wy + ny * 1.9
    if _free(sf, px, py, 1.0):
        _charge_post(m, px, py, math.degrees(math.atan2(ny, nx)) + 90, rng(px, py, "ev"), lod)

    # ---- wheel chocks at the front row: the cars park nose-in against them
    if lod < 2:
        front = [(ring[i], ring[(i + 1) % len(ring)]) for i in range(len(ring))]
        # the showroom front (edge 1) and the west side (edge 2): chock lines 6.5 m out
        for i, kind in ((1, "front"),):
            (ax, ay), (bx, by) = front[i]
            Ls = math.hypot(bx - ax, by - ay)
            ux, uy = (bx - ax) / Ls, (by - ay) / Ls
            nx, ny = uy, -ux
            if ((ax + bx) / 2 + nx - cx) ** 2 + ((ay + by) / 2 + ny - cy) ** 2 < \
               ((ax + bx) / 2 - cx) ** 2 + ((ay + by) / 2 - cy) ** 2:
                nx, ny = -nx, -ny
            n = max(1, int(Ls // 9))
            for k in range(n):
                u = (k + .5) * Ls / n
                sx_, sy_ = ax + ux * u + nx * 6.5, ay + uy * u + ny * 6.5
                if not _free(sf, sx_, sy_, .8) or R.in_lane(sx_, sy_, .8): continue
                z = float(ground(sx_, sy_))
                rot = math.degrees(math.atan2(uy, ux))
                m.box("concrete", (sx_, sy_, z + .09), (1.6, .22, .18), rot, "#9a968c")


# ------------------------------------------------------------------ place
def place(cell):
    if cell != CELL: return
    sf = surfaces(cell)
    b = D.by_id[DEALER]
    ring = [tuple(p[:2]) for p in b["ring"]]
    p, q = ring[1], ring[2]
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    # a bin by the showroom door, on the open forecourt
    for u in (L * .5 + 3.2, L * .5 - 3.4):
        ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        bx, by = p[0] + ux * u + uy * 2.6, p[1] + uy * u - ux * 2.6
        if _free(sf, bx, by, .9) and not R.in_lane(bx, by, .6):
            yield "furniture/bin_steel", bx, by, float(ground(bx, by)) + .02, math.degrees(math.atan2(-ux, -uy)), 1.0
            break