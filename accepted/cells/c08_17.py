"""c08_17 - Krasna Polyana 3 edge: tower 331B, panels 344/345, brick co-ops 1/2, the old
houses of bul. Varadar and Tashkovi livadi, and the row of shop pavilions.

Filled here: worn entrance paths from every door to the pavement, flowerbeds with shrubs
at the tower and panel entrances, clothes lines and a fenced kitchen garden in the house
yards, benches by the tower and the tennis court, bins by the shops.
Own geometry stays under 30 k triangles at lod 0, and under 2.5 k at lod 1 (paths only).
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

PATH_W = 1.5
PATH_DZ = 0.075
PATH_TINT = "#d8cfbc"
FENCE_H = 0.95
POST_R = 0.035
WIRE_R = 0.022          # visible at 30 m: a real 12 mm wire is sub-pixel
POST_STEP = 2.6
CLOTH_H = 1.7
# buildings that get a worn path from the door to the pavement
PATH_IDS = ("w96945667", "w167325777", "w167325787", "w167325121", "w167325429",
            "w371796233", "w371796212", "w371796230", "w371796197", "w371796207",
            "w371796228", "w371796199", "w371796203", "w312655820")
# flowerbeds: (x, y, rx, ry, angle_deg) soil ovals with shrubs on them
BEDS = ((-150.5, 1924.0, 4.2, 1.3, 25.0), (-144.0, 1930.0, 2.6, 1.1, 25.0),
        (-158.0, 1908.0, 3.0, 1.2, 15.0))
GARDENS = ((-10.5, 1878.5, 0.5, 1884.0),)          # kitchen garden by Tashkovi livadi 19
LINES = (((-19.0, 1902.5), (-9.0, 1903.5)), ((-27.0, 1897.0), (-19.0, 1897.5)))
CELL = None
_SF = None


def _cls(x, y):
    p = Point(x, y)
    for k in ("building", "carriageway", "tram_bed", "pavement", "path_paved", "path_unpaved",
              "pitch", "playground", "parking", "water", "grass", "yard", "bare", "industrial"):
        g = _SF.get(k)
        if g is not None and not g.is_empty and g.buffer(0.02).contains(p):
            return k
    return "grass"


def _oval(x, y, rx, ry, ang):
    a = math.radians(ang)
    pts = []
    for k in range(16):
        t = 2 * math.pi * k / 16
        u, v = rx * math.cos(t), ry * math.sin(t)
        pts.append((x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)))
    return shapely.Polygon(pts)


def _main(b):
    E = [e for e in b["edges"] if (e.get("party") or 0) < .5] or b["edges"]
    return max(E, key=lambda e: e["len"] * (2.2 if (e.get("road_dist") or 99) < 20 else 1.4 if "road_dist" in e else 1))


def _entrance_path(m, b, want=("path_paved", "pavement", "carriageway"), maxd=26.0):
    E = {e["i"]: e for e in b["edges"]}
    e = E.get(_main(b)["i"]) or _main(b)
    i = e["i"]
    p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
    x0, y0 = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    nx, ny = e["normal"]
    r = rng(b["id"], "walk")
    hit = None
    for k in range(1, int(maxd / 0.5)):
        x, y = x0 + nx * (0.6 + 0.5 * k), y0 + ny * (0.6 + 0.5 * k)
        c = _cls(x, y)
        if c in want:
            hit = (x, y)
            break
    if not hit:
        return
    mx, my = (x0 + hit[0]) / 2 + r.uniform(-1.0, 1.0), (y0 + hit[1]) / 2 + r.uniform(-1.0, 1.0)
    line = LineString([(x0 + nx * .6, y0 + ny * .6), (mx, my), hit])
    g = line.buffer(PATH_W / 2, cap_style=2)
    g = g.difference(_SF.get("building") or shapely.GeometryCollection()).difference(_SF.get("carriageway") or shapely.GeometryCollection())
    if g.is_empty:
        return
    m.drape("soil", g, PATH_DZ, 2.0, PATH_TINT)


def _fence(m, x0, y0, x1, y1):
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    posts = []
    for k in range(4):
        a, b = ring[k], ring[(k + 1) % 4]
        n = max(1, round(math.dist(a, b) / POST_STEP))
        for j in range(n):
            t = j / n
            posts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    for x, y in posts:
        z = ground(x, y)
        m.tube("wood", [(x, y, z), (x, y, z + FENCE_H)], POST_R, 5, "#7a6a52")
    for h in (0.45, 0.75, FENCE_H - 0.05):
        pts = [(x, y, ground(x, y) + h) for x, y in ring]
        m.tube("metal_dark", pts + [pts[0]], WIRE_R, 4, "#5a5d60")
    for k in range(2):
        yy = y0 + (y1 - y0) * (k + 0.5) / 2
        m.drape("soil", sbox(x0 + 0.6, yy - 0.35, x1 - 0.6, yy + 0.35), 0.16, 2.0, "#d9cbae")


def _clothesline(m, a, b):
    r = rng(a[0], a[1], "line")
    for (x, y) in (a, b):
        z = ground(x, y)
        m.tube("wood", [(x, y, z), (x, y, z + CLOTH_H)], 0.045, 5, "#6b4a33")
    za, zb = ground(*a) + CLOTH_H - 0.06, ground(*b) + CLOTH_H - 0.06
    for h in (0.0, 0.16):
        m.tube("metal_dark", [(a[0], a[1], za - h), (b[0], b[1], zb - h)], 0.014, 4, "#3f4245")
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    nx, ny = -math.sin(ang), math.cos(ang)
    for t in (0.3, 0.6):
        if r.random() < 0.4:
            continue
        x = a[0] + (b[0] - a[0]) * t
        y = a[1] + (b[1] - a[1]) * t
        z = za - 0.16
        wd, hgt = r.uniform(0.45, 0.7), r.uniform(0.6, 0.9)
        col = r.choice(("#c8c2b4", "#8fa3b8", "#9c8577", "#7d8a6a", "#d0c6ae", "#a9b0b4"))
        dx, dy = math.cos(ang) * wd / 2, math.sin(ang) * wd / 2
        # hung clothes: one quad facing each side (faces are single-sided, CCW = front)
        for s, order in ((0.012, (0, 1, 2, 3)), (-0.012, (3, 2, 1, 0))):
            ox, oy = nx * s, ny * s
            vs = [(x - dx + ox, y - dy + oy, z), (x + dx + ox, y + dy + oy, z),
                  (x + dx + ox, y + dy + oy, z - hgt), (x - dx + ox, y - dy + oy, z - hgt)]
            m.quad("fabric", *[vs[k] for k in order], color=col)


def build(cell, m, lod):
    global CELL, _SF
    CELL = cell
    _SF = surfaces(cell)
    # worn entrance paths
    for bid in PATH_IDS:
        if bid in D.by_id:
            _entrance_path(m, D.by_id[bid])
    # flowerbeds: soil ovals, the shrubs come from place()
    for x, y, rx, ry, ang in BEDS:
        g = _oval(x, y, rx, ry, ang).difference(_SF.get("building") or shapely.GeometryCollection())
        if not g.is_empty:
            m.drape("soil", g, 0.09, 2.0, "#c9b9a0")
    if lod == 0:
        for g in GARDENS:
            _fence(m, *g)
        for a, b in LINES:
            _clothesline(m, a, b)


def _free(x, y):
    """Nudge a spot out of a traffic lane if one crept in."""
    if R.in_lane(x, y, 0.25):
        q = R.push_out(x, y, 0.55)
        if q is not None and math.dist(q, (x, y)) < 4:
            return q[0], q[1]
    return x, y


def place(cell):
    # benches: by the tower, at the tennis court, along the shop row
    for x, y, rot in ((-152.0, 1921.5, 20.0), (-146.0, 1926.0, 200.0), (-113.0, 1841.0, 90.0),
                      (-97.0, 1933.0, 250.0), (-96.0, 1957.0, 170.0), (-52.0, 1958.0, 20.0)):
        x, y = _free(x, y)
        yield "furniture/bench", x, y, ground(x, y) + 0.06, rot, 1.0
    # shrubs on the flowerbeds
    r = rng(cell, "shrub")
    for x, y, rx, ry, ang in BEDS:
        for k in range(4):
            t = (k + 0.5) / 4 * 2 - 1
            a = math.radians(ang)
            u, v = rx * 0.75 * t, r.uniform(-0.35, 0.35)
            sx, sy = x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)
            sx, sy = _free(sx, sy)
            yield "trees/shrub", sx, sy, ground(sx, sy) + 0.08, r.uniform(0, 360), r.uniform(0.8, 1.25)
    # bins by the shops, the court and the tower
    for x, y, rot, green in ((-96.0, 1946.0, 260.0, False), (-108.5, 1966.0, 80.0, False),
                             (-114.5, 1838.5, 200.0, True), (-149.0, 1927.5, 20.0, False)):
        x, y = _free(x, y)
        yield ("furniture/container_green" if green else "furniture/container"), x, y, ground(x, y) + 0.06, rot, 1.0
    # a bike rack by the panel 345 entrance
    yield "furniture/bike_rack", -126.0, 1891.0, ground(-126.0, 1891.0) + 0.06, 260.0, 1.0