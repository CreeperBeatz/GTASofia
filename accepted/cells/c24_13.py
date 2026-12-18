"""c24_13 - "ul. Karavelov & bul. Vasil Levski" (Centre / Sredets West, Sofia).

Four blocks cut by bul. Васил Левски and ул. Хан Крум, with ул. Данте on the
east edge.  Everything here is 1920s-50s low co-op housing (the brick
archetypes, the four villas on 6-ти септември) plus shop rows on the
boulevards.  What the blocks miss between them is the yard furniture the
shared modules do not know about:

  * worn gravel footpaths across the five courts, following the old
    gate-to-gate lines (1.4 m wide, clipped so they never run through a
    building or onto a carriageway);
  * a few fenced vegetable beds in the long lawns, as in every Sofia
    co-op yard;
  * clothes-lines strung between wooden posts, with sheets on some spans;
  * the car-park entrance at Хан Крум: booth, red/white barrier arm and a
    blue P sign (the survey has the parking_entrance point, nothing else);
  * the cafe "369" terrace under the windows on Данте: tables, chairs,
    parasols and planters between the facade and the kerb.

build(cell, m, lod) - lod 0 all of the above; lod 1 only the paths.
place(cell)         - two benches by the south-court path, one in the east
                      court and a picnic table in the SW court; every other
                      seat, bin and the memorial already come from the
                      survey points via props/furniture.py.

Sizes measured on the survey: courts 5774 m2 (NW, the villa garden), 3203 m2
(S), 1867 m2 (E), 1659 m2 (middle, with the car park), 1624 m2 (SW).  Paths
0.09 m above the yard (yard itself is at 0.06), beds 0.18 m (raised soil).
"""

import math

import shapely
from shapely.geometry import LineString, Polygon, box as sbox

from ks import D, ground, rng, kit
from signs import sign_uv

CELL = "c24_13"

# --------------------------------------------------------------------------
# the courts (survey yard+grass polygons, cell coordinates)
# --------------------------------------------------------------------------
NW = [(3000, 1062), (3000, 1188), (3044, 1194), (3058, 1194), (3080, 1194),
      (3080, 1160), (3062, 1150), (3062, 1130), (3080, 1120), (3080, 1094),
      (3052, 1094), (3052, 1062)]
S = [(3098, 1002), (3198, 1002), (3198, 1034), (3168, 1034), (3168, 1046),
     (3198, 1046), (3198, 1078), (3154, 1078), (3154, 1060), (3126, 1060),
     (3126, 1078), (3110, 1078), (3110, 1058), (3098, 1058)]
E = [(3152, 1100), (3198, 1100), (3198, 1182), (3160, 1182), (3160, 1140),
     (3152, 1140)]
MID = [(3092, 1098), (3138, 1098), (3138, 1140), (3138, 1156), (3138, 1190),
       (3094, 1190), (3094, 1160), (3088, 1150), (3088, 1128), (3092, 1118)]
SW = [(3026, 1002), (3098, 1002), (3098, 1050), (3062, 1050), (3062, 1030),
      (3026, 1030)]
COURTS = [NW, S, E, MID, SW]

# worn paths, gate to gate (clipped to court - buildings - carriageway)
PATHS = [
    [(3012, 1088), (3036, 1094), (3052, 1104), (3060, 1120), (3062, 1140),
     (3062, 1160), (3052, 1180)],                                   # NW
    [(3100, 1036), (3126, 1040), (3152, 1044), (3178, 1042)],       # S
    [(3152, 1108), (3154, 1122), (3156, 1136), (3162, 1148)],       # E
    [(3062, 1002), (3062, 1024), (3062, 1046)],                     # SW
    [(3096, 1104), (3112, 1106), (3128, 1112), (3134, 1128),
     (3134, 1150), (3126, 1170), (3110, 1180), (3098, 1170)],       # middle
]
PATH_W = 1.4

# clothes lines: post to post (posts checked against lanes and buildings)
LINES = [
    [(3120, 1028), (3132, 1028), (3144, 1028), (3156, 1028)],       # S court
    [(3164, 1104), (3176, 1104)],                                   # E court
    [(3030, 1154), (3040, 1154), (3050, 1154)],                     # NW court
]
POST_H = 2.2

# fenced beds (x0, y0, x1, y1), all inside a court and off lanes/buildings
BEDS = [
    (3166, 1050, 3176, 1060),   # S court
    (3165, 1150, 3175, 1160),   # E court
    (3032, 1166, 3044, 1176),   # NW court
    (3093, 1107, 3103, 1117),   # middle court
    (3046, 1006, 3056, 1016),   # SW court
]

# car park entrance (survey point 3092.19, 1143.26; the lane runs N-S at x~3089)
BOOTH = (3091.3, 1141.8)        # centre of the 0.9 x 0.9 m hut
BARRIER = (3091.5, 1143.4)      # barrier post, arm 3.5 m at 30 deg
PSIGN = (3090.9, 1140.8)        # P sign, faces west

# cafe "369": facade point 3138.12, 1181.22 normal (0.99, -0.12); the terrace
# sits between the facade (x 3138.5) and the kerb (x ~3141.5)
CAFE_X = 3139.6
CAFE_TABLES = [(CAFE_X, 1179.4), (CAFE_X, 1181.0), (CAFE_X, 1182.6)]
CAFE_CHAIR_OFF = 0.62

_obstacles = {}


def _obst(cell):
    """Buildings + carriageways near the cell, as one geometry (same as the checker)."""
    if cell not in _obstacles:
        near = sbox(*D.cells[cell]["bounds"]).buffer(30)
        lane = shapely.union_all([RO_line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                                  for r in _drivable()
                                  if not r["tunnel"] and not r["bridge"]
                                  and RO_line(r).intersects(near)]
                                 or [shapely.Point(1e7, 1e7)])
        blds = shapely.union_all([b.poly() for b in D.buildings
                                  if b.poly().intersects(near)]
                                 or [shapely.Point(1e7, 1e7)])
        _obstacles[cell] = shapely.union_all([blds, lane])
    return _obstacles[cell]


def _drivable():
    from ks import roads as RO
    return RO.drivable()


def RO_line(r):
    from ks import roads as RO
    return RO.line(r)


def _pieces(g, min_area=2.0):
    """The polygon / multipolygon parts of g worth drawing."""
    if g.is_empty:
        return []
    geoms = g.geoms if hasattr(g, "geoms") else [g]
    return [q for q in geoms if q.geom_type == "Polygon" and q.area >= min_area]


def _clip(line, court, obst):
    """A buffered polyline clipped to one court, minus buildings and lanes."""
    g = (LineString(line).buffer(PATH_W / 2, cap_style=2, join_style=2)
         .intersection(Polygon(court)).difference(obst))
    return _pieces(g)


# --------------------------------------------------------------------------
# pieces
# --------------------------------------------------------------------------
def _paths(m, cell, lod):
    obst = _obst(cell)
    step = 2 if lod == 0 else 8
    for line in PATHS:
        for court in COURTS:
            for piece in _clip(line, court, obst):
                m.drape("gravel", piece, 0.09, step, color="#7d766c")


def _beds(m, lod, r):
    wood = "#8a7357"
    for (x0, y0, x1, y1) in BEDS:
        # soil, raised 0.18 above the yard
        m.drape("soil", sbox(x0, y0, x1, y1), 0.18, 2)
        # low wooden border
        t = 0.08
        h = 0.22
        zc = ground((x0 + x1) / 2, (y0 + y1) / 2) + h / 2 - 0.04
        for (cx, cy, sx, sy) in ((x0 + t / 2, (y0 + y1) / 2, t, y1 - y0),
                                 (x1 - t / 2, (y0 + y1) / 2, t, y1 - y0),
                                 ((x0 + x1) / 2, y0 + t / 2, x1 - x0, t),
                                 ((x0 + x1) / 2, y1 - t / 2, x1 - x0, t)):
            m.box("wood", (cx, cy, zc), (sx, sy, h), color=wood)
        # wire fence: posts every 4 m, two runs of wire
        corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        for i in range(4):
            a, b = corners[i], corners[(i + 1) % 4]
            n = max(1, round(math.hypot(b[0] - a[0], b[1] - a[1]) / 4.0))
            prev = None
            for k in range(n + 1):
                t2 = k / n
                px, py = a[0] + (b[0] - a[0]) * t2, a[1] + (b[1] - a[1]) * t2
                pz = ground(px, py)
                m.tube("wood", [(px, py, pz), (px, py, pz + 1.0)], 0.03, 5, color=wood)
                if prev is not None:
                    for h2 in (0.45, 0.85):
                        m.tube("metal_dark", [(prev[0], prev[1], prev[2] + h2),
                                              (px, py, pz + h2)], 0.006, 4)
                prev = (px, py, pz)
        # three rows of crops
        for k in range(3):
            cy = y0 + 2.2 + k * 2.8
            m.box("grass", ((x0 + x1) / 2, cy, ground((x0 + x1) / 2, cy) + 0.18 + 0.11),
                  (x1 - x0 - 1.2, 0.5, 0.22), color="#66784a")


def _lines(m, r):
    wood = "#8a7357"
    cloth = ["#d8d2c4", "#b9c4c9", "#c9b8a8", "#a8b4c0", "#c4b9c9"]
    for line in LINES:
        tops = []
        for (px, py) in line:
            pz = ground(px, py)
            m.tube("wood", [(px, py, pz), (px, py, pz + POST_H)], 0.05, 6, color=wood)
            tops.append((px, py, pz + POST_H - 0.08))
        for i in range(len(tops) - 1):
            (x0, y0, z0), (x1, y1, z1) = tops[i], tops[i + 1]
            pts = []
            for k in range(7):
                t = k / 6
                sag = 0.12 * math.sin(math.pi * t)
                pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                            z0 + (z1 - z0) * t - sag))
            m.tube("metal", pts, 0.012, 5, color="#cfcabc")
            # sheets on about half the spans
            if r.random() < 0.55:
                L = math.hypot(x1 - x0, y1 - y0)
                dx, dy = (x1 - x0) / L, (y1 - y0) / L
                for t in (0.32, 0.66):
                    if r.random() < 0.4:
                        continue
                    hx = x0 + (x1 - x0) * t
                    hy = y0 + (y1 - y0) * t
                    hz = z0 + (z1 - z0) * t - 0.12 * math.sin(math.pi * t)
                    w = 0.85 + r.uniform(-0.15, 0.15)
                    h = 1.05 + r.uniform(-0.15, 0.15)
                    m.quad("fabric",
                           (hx - dx * w / 2, hy - dy * w / 2, hz),
                           (hx + dx * w / 2, hy + dy * w / 2, hz),
                           (hx + dx * w / 2, hy + dy * w / 2, hz - h),
                           (hx - dx * w / 2, hy - dy * w / 2, hz - h),
                           color=r.choice(cloth))


def _carpark(m, lod):
    bx, by = BOOTH
    bz = ground(bx, by)
    # booth: plaster hut, flat roof, one window on the west face
    m.box("plaster", (bx, by, bz + 1.1), (0.9, 0.9, 2.2), color="#c2baaa")
    m.box("metal_dark", (bx, by, bz + 2.26), (1.1, 1.1, 0.12), color="#8a8f94")
    m.quad("glass", (bx - 0.46, by - 0.3, bz + 1.0), (bx - 0.46, by + 0.3, bz + 1.0),
           (bx - 0.46, by + 0.3, bz + 1.7), (bx - 0.46, by - 0.3, bz + 1.7),
           color="#3a4148")
    # barrier: post + 3.5 m arm at 30 deg, white with three red bands
    px, py = BARRIER
    pz = ground(px, py)
    m.tube("metal_dark", [(px, py, pz), (px, py, pz + 1.1)], 0.09, 8)
    ang = math.radians(30)
    L = 3.5
    segs = [(0.00, 0.28, "#e8e8e8"), (0.28, 0.52, "#b04a3a"),
            (0.52, 0.76, "#e8e8e8"), (0.76, 1.00, "#b04a3a")]
    for (t0, t1, c) in segs:
        pts = [(px + L * t * math.cos(ang), py,
                pz + 1.1 + L * t * math.sin(ang)) for t in (t0, t1)]
        m.tube("metal", pts, 0.05, 6, color=c)
    # P sign on the west side of the entrance
    sx, sy = PSIGN
    sz = ground(sx, sy)
    m.tube("metal_dark", [(sx, sy, sz), (sx, sy, sz + 2.4)], 0.04, 6, color="#7d8288")
    uv = sign_uv("parking_p")
    y0, y1 = sy - 0.3, sy + 0.3
    z0, z1 = sz + 1.7, sz + 2.3
    # facing -x (west): a=lower-left (north), b=lower-right (south) ...
    m.quad("sign", (sx, y1, z0), (sx, y0, z0), (sx, y0, z1), (sx, y1, z1), uv=uv)
    m.quad("metal_dark", (sx + 0.03, y1, z0), (sx + 0.03, y0, z0),
           (sx + 0.03, y0, z1), (sx + 0.03, y1, z1))


def _cafe(m, lod):
    tz = ground(CAFE_X, 1181.0) + 0.06
    for (tx, ty) in CAFE_TABLES:
        z = ground(tx, ty) + 0.06
        kit.add(m, "prop/table", lod, pos=(tx, ty, z), rot=0, scale=1.0)
        for sx, rot in ((-1, 0.0), (1, 180.0)):
            cx = tx + sx * CAFE_CHAIR_OFF
            kit.add(m, "prop/chair", lod, pos=(cx, ty, z), rot=rot, scale=1.0)
    # two parasols over the outer tables
    for (tx, ty) in (CAFE_TABLES[0], CAFE_TABLES[2]):
        z = ground(tx, ty) + 0.06
        m.tube("metal_dark", [(tx, ty, z), (tx, ty, z + 2.5)], 0.03, 6)
        m.revolve("fabric", [(0.9, 2.05), (0.04, 2.45)], (tx, ty, z), 12,
                  color="#9d9478")
    # planters along the kerb side (long side along the road, off the lane)
    for ty in (1178.6, 1182.4):
        kit.add(m, "prop/planter", lod, pos=(3140.1, ty, ground(3140.1, ty) + 0.06),
                rot=0, scale=1.0)


# --------------------------------------------------------------------------
# the build
# --------------------------------------------------------------------------
def build(cell, m, lod):
    r = rng(cell, "c24_13")
    _paths(m, cell, lod)
    if lod > 0:
        return
    _beds(m, lod, r)
    _lines(m, r)
    _carpark(m, lod)
    _cafe(m, lod)


def place(cell):
    """A few seats where the survey has none (the rest come from furniture.py)."""
    out = []
    for (x, y, rot) in ((3146, 1048, 180.0), (3158, 1047, 270.0), (3158, 1130, 90.0)):
        out.append(("furniture/bench", x, y, ground(x, y) + 0.06, rot, 1.0))
    out.append(("furniture/picnic_table", 3051, 1012, ground(3051, 1012) + 0.06, 20.0, 1.0))
    return iter(out)