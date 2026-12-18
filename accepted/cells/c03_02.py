"""Cell c03_02 (Buxton centre): worn gravel entrance walks along the five slab facades
(бл.13-17), a courtyard track between бл.17 and бл.16, the kiosk apron on Ген. Суворов,
dirt yards and clotheslines around the village houses, benches and bins by the entrances."""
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

# foot tracks through the courtyards and along Ген. Суворов (grass clip trims roads and houses)
TRACKS = (
    ((-1150, -1135), (-1145, -1120), (-1140, -1105)),                    # бл.17 -> бл.16
    ((-1187, -1078), (-1182, -1085), (-1176, -1092)),                    # kiosk -> road
    ((-1187, -1069), (-1186, -1052), (-1190, -1040), (-1197, -1034)),    # Ген. Суворов row
    ((-1125, -1064), (-1115, -1050), (-1100, -1030), (-1090, -1005)),    # towards Казбек 25
)
# clotheslines in the garden gaps (x0, y0, x1, y1); bad ones are filtered out
LINES = (
    (-1191, -1060, -1181, -1058),
    (-1200, -1031, -1192, -1029),
    (-1095, -1000, -1086, -998),
    (-1131, -1063, -1121, -1061),
    (-1053, -1058, -1044, -1055),
)
YARD_KINDS = {"house", "detached", "garage", "garages", "shed", "kiosk", "carport"}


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
    """Worn dirt around the small village buildings and the kiosk."""
    bs = [b for b in D.in_cell("buildings", cell)
          if (b.get("kind") in YARD_KINDS or b["area"] < 350) and b["area"] < 400]
    pads = [b.poly().buffer(2.0, join_style=2) for b in bs]
    mkt = [b for b in D.in_cell("buildings", cell) if b.get("kind") == "retail"]
    pads += [b.poly().buffer(3.0, join_style=2) for b in mkt]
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