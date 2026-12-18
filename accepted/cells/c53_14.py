"""c53_14 — scrub and service yards on the airport's edge: a house pair with a
small garden, a brick hall, a modern block and an industrial hall reached by
four-metre service roads. Worn dirt paths, a woodpile, bins; no new buildings.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c53_14"

WORN_DZ = .09            # worn dirt above the grass sheet (.06) and the yard patches
POLE_H = 2.2
WIRE_Z = 2.05
FABRICS = ("#9a8f85", "#7d8a92")
WOOD_LOG_R = .13


def _box(cell):
    return SBox(*D.cells[cell]["bounds"])


def _blob(cx, cy, rx, ry, ang, rr, n=9):
    a0 = rr.uniform(0, 2 * math.pi)
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        rad = 1 + rr.random() * .5 - .25
        x, y = rx * rad * math.cos(a), ry * rad * math.sin(a)
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return Polygon(pts)


def _path(cell, pts, w):
    return LineString(pts).buffer(w / 2, cap_style=2)


def _wear(cell, m, polys, lod):
    S = surfaces(cell)
    ok = None
    for k in ("grass", "grass_dry", "wood", "bare", "yard", "soil", "gravel"):
        g = S.get(k)
        if g is None or g.is_empty: continue
        ok = g if ok is None else ok.union(g)
    if ok is None: return
    step = 4. if lod == 0 else 8.
    for p in polys:
        if p.is_empty: continue
        q = p.intersection(_box(cell)).intersection(ok)
        if q.is_empty or q.area < .5: continue
        m.drape("soil", q, WORN_DZ, step)


def _clothesline(m, x, y, rot, rr):
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    z = ground(x, y)
    for s in (-1.5, 1.5):
        px, py = x + s * ca, y + s * sa
        m.tube("metal_dark", [(px, py, z - .1), (px, py, z + POLE_H)], .035, 6)
    m.tube("metal_dark", [(x - 1.5 * ca, y - 1.5 * sa, z + WIRE_Z),
                          (x + 1.5 * ca, y + 1.5 * sa, z + WIRE_Z)], .008, 4)
    for u, wdt, hgt in ((-rr.uniform(.4, 1.0), rr.uniform(.5, .7), rr.uniform(.6, .9)),):
        cx, cy = x + u * ca, y + u * sa
        nx, ny = -sa, ca
        col = FABRICS[int(rr.random() * len(FABRICS))]
        m.quad("fabric", (cx - wdt / 2 * ca - nx * .02, cy - wdt / 2 * sa - ny * .02, z + WIRE_Z - hgt),
               (cx + wdt / 2 * ca - nx * .02, cy + wdt / 2 * sa - ny * .02, z + WIRE_Z - hgt),
               (cx + wdt / 2 * ca - nx * .02, cy + wdt / 2 * sa - ny * .02, z + WIRE_Z - .03),
               (cx - wdt / 2 * ca - nx * .02, cy - wdt / 2 * sa - ny * .02, z + WIRE_Z - .03), color=col)


def _woodpile(m, x, y, rot, rr):
    """A stack of cut logs against the garden fence."""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    z = ground(x, y)
    for row, n in ((0, 4), (1, 3)):
        for i in range(n):
            u = (i - (n - 1) / 2) * .27
            lx, ly = x + u * ca - row * .05 * sa, y + u * sa + row * .05 * ca
            lz = z + WOOD_LOG_R + row * .24
            m.tube("wood", [(lx - .55 * ca, ly - .55 * sa, lz), (lx + .55 * ca, ly + .55 * sa, lz)],
                   WOOD_LOG_R - rr.random() * .02, 7, color="#7d6045")


def build(cell, m, lod):
    rr = rng(cell, "wear")
    polys = [
        # house pair -> service road, and their garden
        _path(cell, [(8886, 1253), (8892, 1251), (8896, 1252)], 2.0),
        _blob(8878, 1247, 3.5, 2.2, .3, rr),
        # aprons in front of the three halls
        _path(cell, [(8897, 1318), (8912, 1317), (8930, 1318)], 2.4),
        _path(cell, [(8955, 1317), (8966, 1316), (8975, 1317)], 2.4),
        _path(cell, [(8962, 1377), (8978, 1375), (8994, 1372)], 2.4),
        # turning wear at the ends of the service roads and in the scrub
        _blob(8894, 1262, 4, 3, .5, rr),
        _blob(8930, 1310, 5, 3.5, .2, rr),
        _blob(8852, 1290, 4, 3, 1.0, rr),
        _blob(8910, 1275, 4.5, 3, .8, rr),
    ]
    _wear(cell, m, polys, lod)
    if lod == 0:
        _clothesline(m, 8875, 1246.5, 8, rr)
        _woodpile(m, 8884.5, 1247.5, 96, rr)


def place(cell):
    g = ground
    # bins by the brick hall's north door and the industrial hall
    yield "furniture/bin_steel", 8905, 1346, g(8905, 1346), 0, 1.0
    yield "furniture/bin_steel", 8921, 1346.5, g(8921, 1346.5), 0, 1.0
    yield "furniture/container", 8972, 1376.5, g(8972, 1376.5), 24, 1.0
    # a work van by the modern block, bags in the scrub
    yield "vehicles/ducato", 8963, 1316.5, g(8963, 1316.5), 4, 1.0
    for (x, y) in ((8879, 1261.5), (8898, 1263), (8946, 1349.5)):
        yield "furniture/trashbag", x, y, g(x, y), 0, 1.0