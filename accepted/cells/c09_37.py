"""c09_37 — the south end of бл. 304/305/318, the kindergarten, the brick co-op block
and the big parking lot below them.

From the photos of this part of Nadezhda: trodden earth paths from the stair doors
to the pavements, a fenced construction plot at the crossroads, the waste corner
with its containers behind a three-sided screen, a small playground at the north
edge by бл. 318, benches and bins at every entrance, the kindergarten with its
own little yard.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces


# ---------- helpers (this file stands alone) ----------

def _near(g, p):
    return nearest_points(Point(p), g)[1].coords[0]


def _strip(m, mat, a, b, w, dz=0.04, color=None):
    m.drape(mat, LineString([a, b]).buffer(w / 2, cap_style=2), dz=dz, step=2.0, color=color)


def _pad(m, mat, cx, cy, w, h, rot=0.0, dz=0.05, color=None):
    r = math.radians(rot)
    ca, sa = math.cos(r), math.sin(r)
    pts = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        x, y = sx * w / 2, sy * h / 2
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    m.drape(mat, Polygon(pts), dz=dz, step=2.0, color=color)


def _wall(m, mat, a, b, h, t=0.12, color=None):
    """one flat wall segment from a to b, h high, standing on the terrain"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    if L < 0.2:
        return
    r = math.degrees(math.atan2(dy, dx))
    za, zb = ground(*a), ground(*b)
    m.prism(mat, _rect(a, b, t), min(za, zb) - 0.1, max(za, zb) + h, color=color)


def _rect(a, b, t):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L * t / 2, dx / L * t / 2
    return [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)]


# ---------- the cell ----------

def build(cell, m, lod):
    if lod >= 1:
        return
    sf = surfaces(cell)
    pav = sf.get("pavement")

    # ---- worn shortcuts from the stair entrances to the pavement ----
    for b in D.in_cell("buildings", cell):
        if b["kind"] != "apartments":
            continue
        e = b.main_edge()
        p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
        nx, ny = e["normal"]
        a = ((p[0] + q[0]) / 2 + nx * 2.2, (p[1] + q[1]) / 2 + ny * 2.2)
        if pav is not None and not pav.is_empty:
            t = _near(pav, a)
            if math.dist(a, t) > 3:
                _strip(m, "soil", a, t, 1.8, color="#8a7a63")

    # ---- the kindergarten's own yard: a paved apron on its south side ----
    kg = [b for b in D.in_cell("buildings", cell) if b["id"] == "w1205505857"]
    if kg:
        _pad(m, "paving", 190.0, 5952.0, 12, 10, rot=0, dz=0.05)

    # ---- construction plot at the crossroads: hoarding fence, gate on the east ----
    # the plot keeps to the clean ground: the road "Кумановски бой" clips the NW corner
    # (its carriageway buffer reaches x≈0.8 at y≈5843) and the restaurant w385081417
    # its corner starts at (11.6, 5842.2)
    x0, y0, x1, y1 = 0.8, 5812.0, 11.4, 5840.5
    h = 2.0
    segs = [((x0, y0), (x1, y0)), ((x0, y1), (x1, y1)), ((x0, y0), (x0, y1)),
            ((x1, y0), (x1, y0 + 12)), ((x1, y0 + 16), (x1, y1))]      # 4 m gate gap on the east side
    # panels every 3 m, each board a slightly different sun-faded grey; posts on the seams
    for a, b in segs:
        n = max(1, int(math.dist(a, b) / 3))
        for i in range(n):
            p = (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
            q = (a[0] + (b[0] - a[0]) * (i + 1) / n, a[1] + (b[1] - a[1]) * (i + 1) / n)
            r = rng(p[0], p[1], "hoard")
            _wall(m, "metal", p, q, h, t=0.06, color=r.choice(["#78828c", "#6b747f", "#808993", "#717a85", "#8a929b"]))
    for a, b in segs:
        n = max(1, int(math.dist(a, b) / 3))
        for i in range(n + 1):
            x = a[0] + (b[0] - a[0]) * i / n; y = a[1] + (b[1] - a[1]) * i / n
            m.tube("metal_dark", [(x, y, ground(x, y)), (x, y, ground(x, y) + h + 0.1)], 0.05, 6)

    # ---- waste corner by бл. 304: containers behind a screen ----
    # the mapped waste point (125.3, 5992.5) sits right by the street Царевец, whose
    # carriageway cuts diagonally across the corner (lane edge from x≈129.5 at y=5988
    # to x≈123.5 at y=5996), so the screen is three-sided, open to the north-east
    _wall(m, "concrete", (120.9, 5994.3), (123.9, 5994.3), 2.2, color="#b7b2a8")     # back (north)
    _wall(m, "concrete", (120.9, 5990.7), (120.9, 5994.3), 2.2, color="#b7b2a8")     # west
    _wall(m, "concrete", (120.9, 5990.7), (126.3, 5990.7), 2.2, color="#b7b2a8")     # south
    _pad(m, "gravel", 122.55, 5992.0, 3.7, 3.0, dz=0.03)

    # ---- playground at the north edge by бл. 318 ----
    _pad(m, "sand", 140.9, 5806.5, 14, 10, rot=-15, dz=0.05)


def place(cell):
    g = ground
    # ---- playground equipment ----
    cx, cy = 140.9, 5806.5
    yield "furniture/swing", cx - 3.0, cy + 1.5, g(cx - 3.0, cy + 1.5) + 0.05, 180, 1.0
    yield "furniture/slide", cx + 2.6, cy + 1.0, g(cx + 2.6, cy + 1.0) + 0.05, 180, 1.0
    yield "furniture/climbing_frame", cx - 1.5, cy - 2.5, g(cx - 1.5, cy - 2.5) + 0.05, 90, 1.0
    yield "furniture/spring_rider", cx + 2.5, cy - 2.8, g(cx + 2.5, cy - 2.8) + 0.05, 300, 1.0
    # ---- benches by the entrances, the playground and the kindergarten ----
    for x, y, rot in ((137.0, 5810.0, 260), (144.5, 5803.0, 80),
                      (70.0, 5952.5, 300), (45.5, 5987.5, 308),
                      (192.0, 5950.0, 120)):
        yield "furniture/bench", x, y, g(x, y) + 0.13, rot, 1.0
    # ---- bins (the recycling corner by бл. 318 is placed from the mapped point) ----
    for x, y in ((139.0, 5809.0), (67.5, 5951.5), (44.0, 5988.0), (186.0, 5959.0)):
        yield "furniture/bin_steel", x, y, g(x, y), rng(x, y, "bin").uniform(0, 360), 1.0
    # ---- info board at the parking-lot entrance ----
    yield "furniture/info_board", 128.0, 5903.0, g(128.0, 5903.0), 270, 1.0
    # ---- a couple of bollards where the walk meets the lot ----
    for i in range(4):
        x, y = 121.0 + i * 3.0, 5901.0
        yield "furniture/bollard", x, y, g(x, y), 0, 1.0