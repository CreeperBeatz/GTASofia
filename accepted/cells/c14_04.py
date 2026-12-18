"""Cell c14_04 — streets and courtyards (ж.к. Стрелбище: бл. 5Б, 6Б, 97, 98 and the
new low blocks along Нишава / Орехова гора / Златна врата).

The map data carries the blocks, the service roads and the recreation ground, but not
the worn everyday layer: dirt paths cut across the yards between the 80s slabs, around
the football pitch and between the old houses of Доспейски проход; clothes lines strung
between the house row and the garage row; small fenced vegetable plots by the houses;
a sandbox in the west playground; a couple of benches where mothers wait for the
kindergarten and where old men sit by the pitch; the café terrace in front of the
"Аркон" pavilion; and the missing fence around the ТП substation of бл. 97.
Nothing here touches traffic lanes or the inside of buildings.
"""
import math

import shapely
from shapely.geometry import LineString, Point, box as SBox

from ks import D, ground, rng, surfaces

# ------------------------------------------------------------------ constants
PATH_DZ = 0.09          # worn dirt over yard/grass (both sit at 0.06): 3 cm clear
PATH_W = 1.4            # half-width of a worn ribbon
FENCE_H = 0.5           # low vegetable-plot fence
FENCE_T = 0.05
PLOT_W, PLOT_L = 3.4, 5.0
ROW_H = 0.42            # crop rows inside the plots
POST_H = 1.9            # clothes-line posts
WIRE_R = 0.012
WIRE_Z = 1.72
SAG = 0.07
TP_FENCE_H = 1.8        # metal fence around the substation
SANDBOX = 2.6           # sandbox outer size
SANDBOX_H = 0.32

# worn paths: (points, width multiplier) — trimmed to yard/grass at build time
PATHS = [
    # ---- yard between бл. 5Б and бл. 6Б, along the service road
    ([(1036, -762), (1042, -768), (1048, -774), (1054, -780)], 1.0),
    ([(1042, -768), (1036, -774), (1030, -780)], 0.7),
    ([(1054, -780), (1060, -786), (1066, -792)], 0.8),
    # ---- south of 6Б, toward the Нишава footway
    ([(1062, -800), (1056, -806), (1050, -812)], 0.7),
    # ---- yard of бл. 97, toward the recreation ground and the parking
    ([(1046, -640), (1052, -634), (1058, -628), (1064, -622)], 1.0),
    ([(1052, -634), (1046, -628), (1040, -622)], 0.7),
    ([(1064, -622), (1070, -616), (1076, -610)], 0.8),
    # ---- yard of бл. 98, between the slab, the parking and the Аркон pavilion
    ([(1100, -676), (1106, -682), (1112, -688)], 0.8),
    ([(1098, -698), (1096, -702), (1094, -706)], 0.7),
    ([(1112, -688), (1118, -694), (1124, -700)], 0.7),
    # ---- recreation ground: ring around the football pitch
    ([(1057, -642), (1066, -637), (1078, -637), (1087, -643), (1088, -655),
      (1082, -666), (1070, -671), (1060, -666), (1056, -655), (1057, -642)], 0.9),
    # ---- west playground to the pitch and to its benches
    ([(1012, -648), (1020, -652), (1030, -656), (1040, -652), (1050, -648)], 0.9),
    ([(1022, -662), (1030, -666), (1040, -668), (1050, -664)], 0.7),
    # ---- south playground, toward Орехова гора footway
    ([(1070, -712), (1076, -716), (1082, -720), (1088, -724)], 0.8),
    ([(1076, -716), (1072, -722), (1068, -728)], 0.6),
    # ---- old houses of Доспейски проход / Нишава 155-163 and the garage row
    ([(1120, -752), (1126, -758), (1132, -764), (1140, -768), (1148, -768)], 0.9),
    ([(1126, -758), (1130, -752), (1136, -748)], 0.6),
    ([(1160, -776), (1166, -782), (1172, -788), (1178, -794)], 0.8),
    ([(1183, -796), (1188, -792), (1193, -788)], 0.6),
    # ---- garage court in the east, between the two garage rows
    ([(1176, -636), (1181, -642), (1186, -648), (1190, -654)], 0.8),
    ([(1181, -642), (1176, -648), (1172, -654)], 0.6),
    # ---- kindergarten yards to the footway
    ([(1166, -703), (1162, -699), (1158, -695)], 0.7),
    ([(1186, -725), (1182, -721), (1178, -717)], 0.7),
]

# clothes lines: (post_a, post_b, n_posts)
LINES = [
    ((1136, -761), (1143.5, -759.5), 3),  # house row <-> garage row, in the gap between them
    ((1122, -756), (1129, -754), 2),
    ((1183, -646), (1190, -649), 2),     # east garage court
    ((1176, -640), (1182, -637), 2),
]

# vegetable plots: (centre x, centre y, rotation deg) — kept only if fully on yard
PLOTS = [
    (1131, -757, 45), (1136, -752, 45), (1141, -747, 45),
    (1128, -762, 45),
    (1163, -790, 45), (1168, -785, 45),
    (1174, -646, 135), (1179, -650, 135),
]

# sandboxes: (centre x, centre y) inside the playgrounds
BOXES = [
    (1021, -663),      # west playground
    (1077, -710),      # south playground
]

# extra furniture for place(): (name, x, y, rot, scale)
PROPS = [
    ("furniture/bench", 1063, -639, 215, 1.0),      # by the pitch, looking at it
    ("furniture/bench", 1084, -664, 35, 1.0),       # other end of the pitch
    ("furniture/bench", 1071, -703, 120, 1.0),      # south playground
    ("furniture/bench", 1163, -702, 200, 1.0),      # kindergarten gate
    ("furniture/bench", 1183, -724, 200, 1.0),      # second kindergarten
    ("furniture/picnic_table", 1091, -700, 20, 1.0),   # Аркон terrace
    ("furniture/picnic_table", 1094, -697, 65, 1.0),
    ("furniture/bin_steel", 1058, -630, 0, 1.0),    # by the 97 stair
    ("furniture/bin_steel", 1116, -672, 0, 1.0),    # by the 98 stair
    ("trees/shrub", 1090, -699, 0, 0.9),
    ("trees/shrub", 1097, -696, 0, 0.8),
]

# flower beds: (centre x, centre y, radius) — soil disc + low hedge ring
BEDS = [
    (1049, -632, 1.3),      # 97 entrance
    (1165, -701, 1.2),      # kindergarten
    (1092, -706, 1.1),      # Аркон pavilion corner
]


def _sf(cell):
    if not hasattr(_sf, "cache"):
        _sf.cache = {}
    if cell not in _sf.cache:
        _sf.cache[cell] = surfaces(cell)
    return _sf.cache[cell]


def _clear_of(sf, x, y, rad=0.4):
    """True if a disc at (x, y) stays out of buildings, roads, water and steps."""
    p = Point(x, y)
    for k in ("building", "carriageway", "pavement", "parking", "water", "steps", "pitch", "playground"):
        g = sf.get(k)
        if g is None or g.is_empty:
            continue
        if shapely.intersects(g, p.buffer(rad)):
            return False
    return True


def _on(sf, key, x, y):
    g = sf.get(key)
    return g is not None and not g.is_empty and shapely.contains(g, Point(x, y))


def _z(cell, x, y):
    """Standing height: ground plus the drape of the surface class underneath."""
    sf = _sf(cell)
    z = float(ground(x, y))
    for k, dz in (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
                  ("yard", .06), ("grass", .06), ("wood", .06), ("playground", .06),
                  ("path_unpaved", .02), ("pitch", .00)):
        if _on(sf, k, x, y):
            return z + dz
    return z


def build(cell, m, lod):
    sf = _sf(cell)
    soft = None
    for k in ("yard", "grass"):
        g = sf.get(k)
        if g is not None and not g.is_empty:
            soft = g if soft is None else shapely.union(soft, g)
    if soft is None:
        return
    r = rng(cell, "courtyards")

    # ---- worn dirt paths, draped 3 cm over yard and grass
    for pts, wm in PATHS:
        line = LineString(pts).buffer(PATH_W * wm, cap_style=2, join_style=2)
        worn = line.intersection(soft)
        if worn.is_empty or worn.area < 4:
            continue
        mat = "gravel" if r.random() < 0.45 else "soil"
        tint = None if r.random() < 0.5 else ("#b3a68e" if mat == "gravel" else "#a08a6d")
        m.drape(mat, worn, PATH_DZ, 4 if lod == 0 else 10, tint)

    if lod:                       # lod 1: paths only, nothing else
        return

    # ---- clothes lines: wooden posts + sagging wire
    for (xa, ya), (xb, yb), n in LINES:
        if not all(_clear_of(sf, x, y, .3) for x, y in ((xa, ya), (xb, yb))):
            continue
        ts = [i / (n - 1) for i in range(n)] if n > 1 else [0.0, 1.0]
        posts = [(xa + (xb - xa) * t, ya + (yb - ya) * t) for t in ts]
        for x, y in posts:
            z = ground(x, y)
            m.tube("wood", [(x, y, z), (x, y, z + POST_H)], .045, 6, "#8a7458")
        for i in range(len(posts) - 1):
            x0, y0 = posts[i]; x1, y1 = posts[i + 1]
            z0 = ground(x0, y0) + WIRE_Z; z1 = ground(x1, y1) + WIRE_Z
            zm = (z0 + z1) / 2 - SAG
            m.tube("metal_dark", [(x0, y0, z0), ((x0 + x1) / 2, (y0 + y1) / 2, zm), (x1, y1, z1)],
                   WIRE_R, 4, "#5c5f63", caps=False)

    # ---- small fenced vegetable plots by the houses and the garages
    for cx, cy, rot in PLOTS:
        rect = shapely.affinity.rotate(SBox(-PLOT_W / 2, -PLOT_L / 2, PLOT_W / 2, PLOT_L / 2),
                                       rot, origin=(0, 0))
        rect = shapely.affinity.translate(rect, cx, cy)
        if not soft.contains(rect):
            continue
        a = math.radians(rot)
        ca, sa = math.cos(a), math.sin(a)
        ring = [(cx + ca * dx - sa * dy, cy + sa * dx + ca * dy) for dx, dy in
                ((-PLOT_W / 2, -PLOT_L / 2), (PLOT_W / 2, -PLOT_L / 2),
                 (PLOT_W / 2, PLOT_L / 2), (-PLOT_W / 2, PLOT_L / 2))]
        zs = [ground(x, y) for x, y in ring]
        ztop = max(zs) + .09          # soil over the drape, never coplanar
        m.polygon("soil", ring, ztop, color="#8a7458")
        for i in range(4):                                   # fence boards
            p, q = ring[i], ring[(i + 1) % 4]
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
            m.box("wood", (mx, my, ztop + FENCE_H / 2 - .05), (L, FENCE_T, FENCE_H),
                  rot=ang, color="#9a8265", bottom=False)
        nrow = 2 + int(r.random() * 3)                       # 2-4 crop rows per plot
        for i in range(nrow):
            dy = -PLOT_L / 2 + (i + .5) * PLOT_L / nrow
            x0, y0 = cx + ca * (-PLOT_W / 2 + .5) - sa * dy, cy + sa * (-PLOT_W / 2 + .5) + ca * dy
            x1, y1 = cx + ca * (PLOT_W / 2 - .5) - sa * dy, cy + sa * (PLOT_W / 2 - .5) + ca * dy
            L = math.hypot(x1 - x0, y1 - y0)
            ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
            tint = (None, "#e8ecd8", "#f2f0dc")[int(r.random() * 3)]
            m.box("grass", ((x0 + x1) / 2, (y0 + y1) / 2, ztop + ROW_H / 2 + .01),
                  (L, .4 + .1 * r.random(), ROW_H), rot=ang, color=tint, bottom=False)

    # ---- sandboxes in the two big playgrounds
    for cx, cy in BOXES:
        if not _on(sf, "playground", cx, cy):
            continue
        z = float(ground(cx, cy)) + .06
        h = SANDBOX / 2
        m.polygon("sand", [(cx - h + .12, cy - h + .12), (cx + h - .12, cy - h + .12),
                           (cx + h - .12, cy + h - .12), (cx - h + .12, cy + h - .12)],
                  z + SANDBOX_H - .08, color="#d8c9a8")
        for dx, dy, w, d in ((0, -h, SANDBOX, .12), (0, h, SANDBOX, .12),
                             (-h, 0, .12, SANDBOX), (h, 0, .12, SANDBOX)):
            m.box("wood", (cx + dx, cy + dy, z + SANDBOX_H / 2), (w, d, SANDBOX_H),
                  color="#9a8265")

    # ---- flower beds: soil disc ringed with a low hedge
    for cx, cy, rad in BEDS:
        if not _clear_of(sf, cx, cy, rad + .2):
            continue
        ring = [(cx + rad * math.cos(t * math.pi / 8), cy + rad * math.sin(t * math.pi / 8))
                for t in range(16)]
        z = float(ground(cx, cy))
        m.polygon("soil", ring, z + .10, color="#7a6248")
        for t in range(10):
            a = t * math.pi / 5
            x, y = cx + rad * .72 * math.cos(a), cy + rad * .72 * math.sin(a)
            m.box("hedge", (x, y, z + .30), (.5, .5, .44), rot=math.degrees(a),
                  color="#6f8a5e", bottom=False)

    # ---- the fence the map forgot: around the ТП substation of бл. 97
    tp = D.by_id.get("w313548691")
    if tp:
        poly = shapely.MultiPoint(tp["ring"]).convex_hull.buffer(2.2, join_style=2)
        poly = poly.intersection(SBox(1000, -800, 1200, -600))
        if not poly.is_empty:
            ring = list(poly.exterior.coords)[:-1]
            n = max(4, int(poly.length / 2.6))
            pts = [poly.exterior.interpolate(i / n, normalized=True) for i in range(n)]
            for p in pts:
                z = float(ground(p.x, p.y))
                m.tube("metal_dark", [(p.x, p.y, z), (p.x, p.y, z + TP_FENCE_H)], .04, 6, "#6e7276")
            for i in range(n):
                p, q = pts[i], pts[(i + 1) % n]
                for zz in (TP_FENCE_H - .06, TP_FENCE_H * .55):
                    m.tube("metal_dark", [(p.x, p.y, float(ground(p.x, p.y)) + zz),
                                          (q.x, q.y, float(ground(q.x, q.y)) + zz)],
                           .022, 4, "#6e7276", caps=False)


def place(cell):
    sf = _sf(cell)
    for name, x, y, rot, sc in PROPS:
        if not _clear_of(sf, x, y, .5):
            continue
        yield name, x, y, _z(cell, x, y), rot, sc