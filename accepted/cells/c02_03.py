"""Cell c02_03 (Buxton south-west): worn gravel entrance walks along бл.29/30/35 and Казбек 14Б,
courtyard tracks between the slabs, dirt yards and clotheslines in the Симеон Радев /
Казбек / Слънце village, benches and bins by the entrances and the restaurant."""
import math
import shapely
from shapely.geometry import LineString
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, roads

PATH_W, PATH_DZ = 2.2, 0.08      # walk width, and its height above terrain (grass is 0.06)
YARD_DZ = 0.07                   # dirt yard barely above the grass, no flicker
TRACK_W = 1.4                    # worn foot track
WALK, YARD, TRACK = "gravel", "soil", "gravel"
STEP = 4                         # drape grid, a multiple of the terrain's 2 m posts
CLOTH = ("#9d6b6b", "#7d8ea0", "#a89f8d", "#6f7d6a", "#8a7f96", "#b0a488")

# foot tracks through the courtyards and along the village streets (grass clip trims the rest)
TRACKS = (
    ((-1372, -942), (-1358, -928), (-1345, -912)),                 # бл.29 -> бл.30
    ((-1322, -992), (-1313, -990), (-1300, -988), (-1286, -988), (-1273, -986)),  # Симеон Радев row
    ((-1311, -984), (-1311, -972), (-1311, -965)),                 # down to the restaurant
    ((-1310, -860), (-1308, -845), (-1300, -830), (-1297, -812)),  # Казбек 10 - Слънце 8
    ((-1292, -844), (-1280, -835), (-1274, -820)),                 # Казбек 12 -> Слънце 10
)
# clotheslines in the garden gaps (x0, y0, x1, y1); bad ones are filtered out
LINES = (
    (-1316, -971, -1306, -970),
    (-1327, -981, -1318, -979),
    (-1312, -820, -1302, -818),
    (-1300, -812, -1292, -810),
    (-1284, -856, -1274, -854),
    (-1330, -868, -1322, -866),
)
YARD_KINDS = {"house", "detached", "garage", "garages", "shed", "carport", "restaurant"}


def _base(cell):
    """The ground my worn surfaces may lie on: grass and yard only (never pavement, roads, buildings)."""
    s = surfaces(cell)
    parts = [s[k] for k in ("grass", "yard") if k in s and not s[k].is_empty]
    return unary_union(parts) if parts else shapely.GeometryCollection()


def _ents(b):
    """Entrance positions (x, y) and the outward normal, from the edge records."""
    out, ring = [], b["ring"]
    for e in b.get("entrances") or []:
        i = e["edge"] % len(ring); p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p, q)
        if L < 0.5: continue
        t = e["at"] / L
        if not 0 <= t <= 1: continue
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        nx, ny = b["edges"][i]["normal"]                      # the data's own outward normal
        out.append((x, y, nx, ny, e["edge"], e["at"]))
    return out


def _strip(pts, w, g):
    s = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(g)
    return s if not s.is_empty else None


def _walk(m, g, b):
    """A worn gravel walk 2.2 m out along each entrance facade, plus stubs at single doors."""
    ents = _ents(b)
    by_edge = {}
    for e in ents: by_edge.setdefault(e[4], []).append(e)
    for edge, es in by_edge.items():
        es.sort(key=lambda e: e[5])
        pts = [(x + nx * 2.2, y + ny * 2.2) for x, y, nx, ny, _, _ in es]
        if len(pts) > 1:
            d = (pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1]); L = math.hypot(*d) or 1
            d = (d[0] / L, d[1] / L)
            pts = [(pts[0][0] - d[0] * 3, pts[0][1] - d[1] * 3), *pts, (pts[-1][0] + d[0] * 3, pts[-1][1] + d[1] * 3)]
        else:
            x, y, nx, ny = es[0][0], es[0][1], es[0][2], es[0][3]
            pts = [(x + nx * 1.0, y + ny * 1.0), (x + nx * 4.5, y + ny * 4.5)]
        s = _strip(pts, PATH_W, g)
        if s: m.drape(WALK, s, PATH_DZ, step=STEP)


def _yards(m, g, cell):
    """Worn dirt around the small village buildings (and the restaurant): footprint plus two metres."""
    bs = [b for b in D.in_cell("buildings", cell)
          if (b.get("kind") in YARD_KINDS or b["area"] < 350) and b["area"] < 400
          and b.get("kind") not in ("industrial",)]
    pads = [b.poly().buffer(2.0, join_style=2) for b in bs]
    if not pads: return
    s = unary_union(pads).intersection(g)
    if not s.is_empty: m.drape(YARD, s, YARD_DZ, step=STEP)


def _tracks(m, g):
    for pts in TRACKS:
        s = _strip(pts, TRACK_W, g)
        if s: m.drape(TRACK, s, PATH_DZ + 0.005, step=STEP)


def _clothesline(m, g, blds, x0, y0, x1, y1, seed):
    r = rng(seed, "line")
    if math.dist((x0, y0), (x1, y1)) < 4: return
    seg = LineString([(x0, y0), (x1, y1)])
    if not g.contains(shapely.Point(x0, y0)) or not g.contains(shapely.Point(x1, y1)): return
    if any(seg.intersects(b.poly()) for b in blds): return
    z0, z1 = float(ground(x0, y0)), float(ground(x1, y1))
    for x, y, z in ((x0, y0, z0), (x1, y1, z1)):
        m.tube("wood", [(x, y, z), (x, y, z + 1.6)], 0.045, sides=5)
    mid = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    for h, sag in ((1.5, 0.10), (1.3, 0.14), (1.1, 0.18)):
        m.tube("metal_dark", [(x0, y0, z0 + h), (mid[0], mid[1], mid[2] + h - sag), (x1, y1, z1 + h)], 0.012, sides=4, caps=False)
    for k in range(r.randint(2, 4)):                             # a few faded sheets on the top wire
        t = 0.15 + 0.7 * r.random()
        px = x0 + (x1 - x0) * t; py = y0 + (y1 - y0) * t; pz = z0 + (z1 - z0) * t + 1.5 - 0.10 * math.sin(math.pi * t)
        w = 0.5 + 0.3 * r.random(); h = 0.6 + 0.25 * r.random()
        ex, ey = (x1 - x0), (y1 - y0); L = math.hypot(ex, ey) or 1; ex, ey = ex / L * w / 2, ey / L * w / 2
        m.quad("fabric", (px - ex, py - ey, pz), (px + ex, py + ey, pz),
               (px + ex + 0.05, py + ey, pz - h), (px - ex + 0.05, py - ey, pz - h),
               color=r.choice(CLOTH))


def build(cell, m, lod):
    g = _base(cell)
    for b in D.in_cell("buildings", cell):
        if b.get("entrances") and b["area"] > 800: _walk(m, g, b)
    _yards(m, g, cell)
    _tracks(m, g)
    if lod == 0:
        blds = D.buildings
        for x0, y0, x1, y1 in LINES: _clothesline(m, g, blds, x0, y0, x1, y1, (x0, y0))


def place(cell):
    """Benches and bins beside the middle entrance of every slab, on the grass beyond the walk."""
    for b in D.in_cell("buildings", cell):
        if not (b.get("entrances") and b["area"] > 800): continue
        ents = _ents(b)
        if not ents: continue
        x, y, nx, ny, _, _ = ents[len(ents) // 2]
        bx, by = x + nx * 6.0, y + ny * 6.0
        rot = math.degrees(math.atan2(ny, nx))
        yield "furniture/bench", bx, by, float(ground(bx, by)) + 0.06, rot, 1.0
        for s in (-3.5, 3.5):                                   # bin beside the bench, out of the lane
            tx, ty = x + nx * 6.0 - ny * s, y + ny * 6.0 + nx * s
            if not roads.in_lane(tx, ty): break
        else: continue
        yield "furniture/bin_steel", tx, ty, float(ground(tx, ty)) + 0.06, 0.0, 1.0
        yield "furniture/bin_steel", x, y, float(ground(x, y)) + 0.06, 0.0, 1.0