"""c09_18 - Razsadnik Konyovitsa: the yards between panel blocks 25-29 and 87 (1980-94).

What the generic modules leave empty, filled here:
  - worn dirt paths from every block entrance to the pavement (the shortcuts people take),
  - a small playground (sand pad + equipment placed from props),
  - clothes lines between two blocks,
  - two small fenced kitchen gardens by the service sheds,
  - benches, waste containers and bike racks (placed from props).
Own geometry stays under 30 k triangles at lod 0, and under 2.5 k at lod 1 (paths only).
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

PATH_W = 1.5            # worn path width (m)
PATH_DZ = 0.075         # above the terrain, 1.5 cm over the grass drape
PATH_TINT = "#d8cfbc"   # worn earth, light tint (multiplies the soil texture)
FENCE_H = 0.95          # low wire fence around kitchen gardens
POST_R = 0.035
WIRE_R = 0.022          # visible at 30 m: a real 12 mm wire is sub-pixel
POST_STEP = 2.6
CLOTH_H = 1.7
# blocks that get an entrance path: id -> none (main edge is used)
PATH_BLOCKS = ("w167325573", "w167325584", "w167325588", "w167325595", "w167325606", "w167326258")
# playground: sand pad centre + radius, equipment around it
PLAY_C = (124.0, 2063.0)
PLAY_R = 3.4
# kitchen gardens: (x0, y0, x1, y1)
GARDENS = ((144.0, 2084.0, 156.0, 2092.0), (55.0, 2166.0, 63.0, 2174.0))
# clothes lines: pairs of posts with wires between them
LINES = (((43.5, 2104.5), (51.5, 2104.5)), ((43.5, 2108.0), (51.5, 2108.0)))


def _cls(x, y):
    """Ground surface class at a point (first hit)."""
    p = Point(x, y)
    for k in ("building", "carriageway", "tram_bed", "pavement", "path_paved", "path_unpaved",
              "pitch", "playground", "parking", "water", "grass", "yard", "bare", "industrial"):
        g = _SF.get(k)
        if g is not None and not g.is_empty and g.buffer(0.02).contains(p):
            return k
    return "grass"


def _main(b):
    """The edge that most likely faces the street (same rule as ks.data.Building.main_edge)."""
    E = [e for e in b["edges"] if (e.get("party") or 0) < .5] or b["edges"]
    return max(E, key=lambda e: e["len"] * (2.2 if (e.get("road_dist") or 99) < 20 else 1.4 if "road_dist" in e else 1))


def _entrance_path(m, b, want=("path_paved", "pavement", "carriageway"), maxd=30.0):
    """Worn path from the middle of the main (street facing) edge to the nearest paved surface."""
    E = {e["i"]: e for e in b["edges"]}
    e = E.get(_main(b)["i"]) or _main(b)
    i = e["i"]
    p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
    x0, y0 = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    nx, ny = e["normal"]
    # start a little outside the wall so the path starts at the entrance
    x, y = x0 + nx * 0.6, y0 + ny * 0.6
    steps = int(maxd / 0.5)
    hit = None
    for k in range(1, steps):
        x, y = x0 + nx * (0.6 + 0.5 * k), y0 + ny * (0.6 + 0.5 * k)
        if not sbox(*D.cells[CELL]["bounds"]).contains(Point(x, y)):
            break
        c = _cls(x, y)
        if c in want:
            hit = (x, y)
            break
    if not hit:
        return
    # a slight bend so it is not a ruler line
    r = rng(b["id"], "walk")
    mx, my = (x0 + hit[0]) / 2 + r.uniform(-1.2, 1.2), (y0 + hit[1]) / 2 + r.uniform(-1.2, 1.2)
    line = LineString([(x0 + nx * .6, y0 + ny * .6), (mx, my), hit])
    g = line.buffer(PATH_W / 2, cap_style=2)
    g = g.difference(_SF.get("building") or shapely.GeometryCollection()).difference(_SF.get("carriageway") or shapely.GeometryCollection())
    if g.is_empty:
        return
    m.drape("soil", g, PATH_DZ, 2.0, PATH_TINT)


def _fence(m, x0, y0, x1, y1):
    """Low wire fence with wooden posts around a rectangle (kitchen garden)."""
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    posts = []
    for k in range(4):
        a, b = ring[k], ring[(k + 1) % 4]
        L = math.dist(a, b)
        n = max(1, round(L / POST_STEP))
        for j in range(n):
            t = j / n
            posts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    for x, y in posts:
        z = ground(x, y)
        m.tube("wood", [(x, y, z), (x, y, z + FENCE_H)], POST_R, 5, "#7a6a52")
    for h in (0.45, 0.75, FENCE_H - 0.05):
        pts = [(x, y, ground(x, y) + h) for x, y in ring]
        m.tube("metal_dark", pts + [pts[0]], WIRE_R, 4, "#5a5d60")
    # three soil ridges inside: the beds
    for k in range(3):
        yy = y0 + (y1 - y0) * (k + 0.5) / 3
        g = sbox(x0 + 0.8, yy - 0.4, x1 - 0.8, yy + 0.4)
        m.drape("soil", g, 0.16, 2.0, "#d9cbae")


def _clothesline(m, a, b):
    """Two wooden posts and two wires between them, a shirt or two hanging."""
    r = rng(a[0], a[1], "line")
    for (x, y) in (a, b):
        z = ground(x, y)
        m.tube("wood", [(x, y, z), (x, y, z + CLOTH_H)], 0.045, 5, "#6b4a33")
    za, zb = ground(*a) + CLOTH_H - 0.06, ground(*b) + CLOTH_H - 0.06
    for k, h in enumerate((0.0, 0.16)):
        m.tube("metal_dark", [(a[0], a[1], za - h), (b[0], b[1], zb - h)], 0.014, 4, "#3f4245")
    # a couple of hung clothes (two quads 2 cm apart so they read from both sides)
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    nx, ny = -math.sin(ang), math.cos(ang)
    for t in (0.3, 0.55, 0.75):
        if r.random() < 0.35:
            continue
        x = a[0] + (b[0] - a[0]) * t
        y = a[1] + (b[1] - a[1]) * t
        z = za - 0.16 + r.uniform(-0.02, 0.02)
        wd = r.uniform(0.45, 0.7)
        hgt = r.uniform(0.6, 0.9)
        col = r.choice(("#c8c2b4", "#8fa3b8", "#9c8577", "#7d8a6a", "#d0c6ae", "#a9b0b4"))
        dx, dy = math.cos(ang) * wd / 2, math.sin(ang) * wd / 2
        # hung clothes: one quad facing each side (faces are single-sided, CCW = front)
        for s, order in ((0.012, (0, 1, 2, 3)), (-0.012, (3, 2, 1, 0))):
            ox, oy = nx * s, ny * s
            vs = [(x - dx + ox, y - dy + oy, z), (x + dx + ox, y + dy + oy, z),
                  (x + dx + ox, y + dy + oy, z - hgt), (x - dx + ox, y - dy + oy, z - hgt)]
            m.quad("fabric", *[vs[k] for k in order], color=col)


CELL = None
_SF = None


def build(cell, m, lod):
    global CELL, _SF
    CELL = cell
    _SF = surfaces(cell)
    r = rng(cell, "cells")
    # worn entrance paths
    for bid in PATH_BLOCKS:
        if bid in D.by_id:
            _entrance_path(m, D.by_id[bid])
    # playground sand pad (equipment comes from place())
    m.drape("sand", shapely.Point(*PLAY_C).buffer(PLAY_R, 16), 0.085, 2.0, "#e9dfc8")
    if lod == 0:
        for g in GARDENS:
            _fence(m, *g)
        for a, b in LINES:
            _clothesline(m, a, b)


def place(cell):
    # benches along the walking routes, facing the blocks they belong to
    for x, y, rot in ((135.0, 2096.0, 200.0), (95.0, 2104.0, 20.0), (60.0, 2106.0, 90.0),
                      (24.0, 2151.0, 130.0), (110.0, 2059.0, 340.0), (128.0, 2062.5, 180.0)):
        yield "furniture/bench", x, y, ground(x, y) + 0.06, rot, 1.0
    # waste containers in pairs by the entrances and the sheds
    for x, y, rot, green in ((46.0, 2111.5, 15.0, False), (48.2, 2112.0, 15.0, True),
                             (116.0, 2159.0, 100.0, False), (118.0, 2159.8, 100.0, False),
                             (133.0, 2064.0, 300.0, True), (72.0, 2041.0, 60.0, False)):
        yield ("furniture/container_green" if green else "furniture/container"), x, y, ground(x, y) + 0.06, rot, 1.0
    # bike racks by two entrances
    yield "furniture/bike_rack", 116.5, 2061.5, ground(116.5, 2061.5) + 0.06, 160.0, 1.0
    yield "furniture/bike_rack", 33.0, 2154.5, ground(33.0, 2154.5) + 0.06, 40.0, 1.0
    yield "furniture/bike_rack", 52.5, 2172.0, ground(52.5, 2172.0) + 0.06, 300.0, 1.0
    # playground equipment on the sand pad
    yield "furniture/slide", 122.3, 2062.2, ground(122.3, 2062.2) + 0.09, 210.0, 1.0
    yield "furniture/swing", 126.0, 2064.2, ground(126.0, 2064.2) + 0.09, 30.0, 1.0
    yield "furniture/climbing_frame", 124.2, 2065.8, ground(124.2, 2065.8) + 0.09, 120.0, 1.0