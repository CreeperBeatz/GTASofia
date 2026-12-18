"""c09_-8: hillside village of the Kinotsentara slopes - small houses with big grass plots.
What the generic modules leave empty: the worn tracks people actually walk from the houses
to Голяма могила / Димитър Ил. Димитров / Полк. Антон Кръстев, clothes lines and fenced
vegetable plots in the gardens, benches and bins by the McDonald's parking."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, Mesh
from ks import roads as R

PATH_DZ = 0.08          # worn gravel track above grass
FENCE_DZ = 0.0          # fence stands on the ground
PAV_DZ = 0.05           # concrete forecourt slab above terrain (south half of the petrol station)
CANOPY = "w322810514"   # Shell petrol canopy; its ring straddles the cell border at y=-3000
CANOPY_ROT = 29.4       # long axis of the canopy, degrees
RES_ROADS = ("w174966493", "w174966503", "w174966504")          # Голяма могила, Дим. Ил. Димитров, Полк. Антон Кръстев
SVC_ROADS = ("w174966486", "w322810513")                          # the two service roads down to McDonald's

def _rect(cx, cy, L, Wd, rot):
    r = math.radians(rot); C, S = math.cos(r), math.sin(r)
    return [(cx + u * C - v * S, cy + u * S + v * C) for u, v in
            ((-L / 2, -Wd / 2), (L / 2, -Wd / 2), (L / 2, Wd / 2), (-L / 2, Wd / 2))]

# houses that get a worn front track (the rest keep their grass)
HOUSES = ("w402538024", "w402538020", "w402538018", "w402538017", "w402538019",
          "w1084363281", "w1084363284", "w1084363282", "w1084363283", "w402538021",
          "w1084363280", "w402538007", "w402537998", "w1222931588",
          "w402538009", "w1084363277", "w1084363278", "w1232846589", "w1232846590")

# clothes lines: (x, y, rot) in gardens, verified free of lanes, buildings and woods
LINES = ((20.8, -3172.7, 10.0), (82.5, -3114.7, 80.0), (45.7, -3116.9, 0.0))
# fenced vegetable plots: (x0, y0, x1, y1), 5.5 x 5.5 m, verified free of lanes and buildings
PLOTS = ((2.05, -3101.35, 7.55, -3095.85), (14.65, -3137.85, 20.15, -3132.35))
CLOTH = ("#aeb6ba", "#c9c2b4", "#8f9aa3", "#b98d7e")

def _roads(ids):
    out = []
    for r in D.roads:
        if r["id"] in ids: out.append((LineString([p[:2] for p in r["pts"]]), r["width"]))
    return out

def build(cell, m, lod):
    g = lambda x, y: ground(x, y)
    # ---- south half of the petrol forecourt (the canopy straddles the cell border)
    bx = D.cells[cell]["bounds"]
    half = shapely.box(*bx)
    ring = D.by_id[CANOPY].ring
    cx = sum(p[0] for p in ring) / len(ring); cy = sum(p[1] for p in ring) / len(ring)
    ax, ay = math.cos(math.radians(CANOPY_ROT)), math.sin(math.radians(CANOPY_ROT))
    def pieces(geom):
        if geom.is_empty: return []
        return list(geom.geoms) if geom.geom_type.startswith("Multi") else [geom]
    for q in pieces(shapely.intersection(Polygon(_rect(cx - 3 * ax, cy - 3 * ay, 36, 17, CANOPY_ROT)), half)):
        m.drape("concrete", q, PAV_DZ, 4)
    if lod == 0:
        # painted pump-island pads only; anything taller inside the canopy counts as in a building
        for s in (-6.5, 6.5):
            px, py = cx + s * ax, cy + s * ay
            for q in pieces(shapely.intersection(Polygon(_rect(px, py, 3.4, 1.3, CANOPY_ROT)), half)):
                m.drape("concrete", q, PAV_DZ + 0.02, 2, color="#96928a")
        cut = shapely.intersection(LineString([(cx - 9 * ax, cy - 9 * ay), (cx + 9 * ax, cy + 9 * ay)]), half)
        for part in pieces(cut):
            if part.length > 0.5:
                m.ribbon("marking", list(part.coords), 0.12, lambda xs, ys: ground(xs, ys) + PAV_DZ + 0.015)
    roads = _roads(RES_ROADS + SVC_ROADS)
    # worn tracks from every listed house to the nearest street
    for hid in HOUSES:
        b = D.by_id[hid]
        c = Point(sum(p[0] for p in b.ring) / len(b.ring), sum(p[1] for p in b.ring) / len(b.ring))
        line, w = min(roads, key=lambda lr: lr[0].distance(c))
        pr = line.interpolate(line.project(c))
        # start at the house wall, stop at the carriageway edge
        ring = LineString(b.ring + [b.ring[0]])
        pb = ring.interpolate(ring.project(pr))
        d = Point(pr.x, pr.y) - Point(pb.x, pb.y)
        L = d.length
        if L < 2.5: continue
        d = Point(d.x / L, d.y / L)
        end = Point(pr.x - d.x * (w / 2 + 0.1), pr.y - d.y * (w / 2 + 0.1))
        m.ribbon("gravel", [(pb.x + d.x * 0.3, pb.y + d.y * 0.3), (end.x, end.y)], 1.4,
                 lambda xs, ys: ground(xs, ys) + PATH_DZ, color="#b7ac97")
    # clothes lines in three gardens
    r = rng(cell, "lines")
    for x, y, rot in LINES:
        a = math.radians(rot); ux, uy = math.cos(a), math.sin(a)
        z = g(x, y)
        for s in (-2.2, 2.2):
            px, py = x + s * ux, y + s * uy
            m.tube("wood", [(px, py, z), (px, py, z + 2.3)], 0.05)
        m.tube("metal_dark", [(x - 2.2 * ux, y - 2.2 * uy, z + 2.15), (x + 2.2 * ux, y + 2.2 * uy, z + 2.15)], 0.012, 4)
        for k, s in enumerate((-1.2, 0.6)):
            px, py = x + s * ux, y + s * uy
            m.quad("fabric", (px, py, z + 2.1), (px + 0.9 * ux, py + 0.9 * uy, z + 2.1),
                   (px + 0.9 * ux, py + 0.9 * uy, z + 1.2), (px, py, z + 1.2), color=CLOTH[r.randrange(4)])
    # low fenced vegetable plots with soil inside
    for x0, y0, x1, y1 in PLOTS:
        ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        m.drape("soil", Polygon(ring), 0.08, 2)
        for i in range(4):
            p, q = ring[i], ring[(i + 1) % 4]
            n = max(1, round(math.dist(p, q) / 1.5))
            for k in range(n):
                t0 = k / n
                px = p[0] + (q[0] - p[0]) * t0; py = p[1] + (q[1] - p[1]) * t0
                m.tube("wood", [(px, py, g(px, py)), (px, py, g(px, py) + 1.0)], 0.045, 5)
            for h in (0.55, 0.95):
                m.tube("wood", [(p[0], p[1], g(*p) + h), (q[0], q[1], g(*q) + h)], 0.03, 4)

def place(cell):
    g = lambda x, y: ground(x, y)
    # bin at the petrol forecourt, west of the canopy
    yield "furniture/bin_steel", 94.0, -3017.0, g(94.0, -3017.0) + 0.06, 20, 1
    # benches and bins at the McDonald's parking and the retail front
    yield "furniture/bench_iron", 166.0, -3036.0, g(166.0, -3036.0) + 0.06, 250, 1
    yield "furniture/bin_steel", 162.5, -3033.5, g(162.5, -3033.5) + 0.06, 0, 1
    yield "furniture/bench", 185.0, -3035.0, g(185.0, -3035.0) + 0.06, 270, 1
    yield "furniture/bin_steel", 183.0, -3034.0, g(183.0, -3034.0) + 0.06, 0, 1
    # a couple of cars in the permissive car park
    yield "vehicles/hatch", 178.0, -3035.0, g(178.0, -3035.0) + 0.0, 100, 1
    yield "vehicles/compact", 188.0, -3033.0, g(188.0, -3033.0) + 0.0, 100, 1