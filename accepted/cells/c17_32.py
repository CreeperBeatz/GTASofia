"""Streets and courtyards of c17_32 (Park Nadlezha, Sofia).

The cell is almost all park. The paths are drawn, the trees are planted, but
the park itself has nothing in it: the five benches that exist have no
backrests, the entrances have no flowerbeds and the drinking fountain stands
on bare grass. This file adds:

  - two oval flowerbeds (kerb ring, soil, faded flower tufts) by the
    western entrance of the park,
  - a paved circular node around the drinking fountain,
  - backrest benches along the paths and an apron for the one building.

Everything is deterministic: keyed by coordinates.
"""
import math
import shapely
from ks import D, ground, rng, surfaces

# flowerbeds: (x, y, rx, ry, rotation deg) by the west entrance
BEDS = ((1667.8, 4952.2, 2.3, 1.35, 12.0), (1660.5, 4944.5, 2.0, 1.25, -24.0))
KERB_H = 0.17
SOIL_DZ = 0.11
NODE = (1699.24, 4978.3)      # drinking fountain
NODE_R = 4.2
FLOWERS = ("#b06a80", "#c9a13c", "#a84a44", "#d8d4c8", "#8d6ea8")


def _ellipse(x, y, rx, ry, rot, n=20):
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    return [(x + u * ca - v * sa, y + u * sa + v * ca)
            for u, v in ((rx * math.cos(2 * math.pi * i / n), ry * math.sin(2 * math.pi * i / n)) for i in range(n))]


def _flowerbed(m, x, y, rx, ry, rot, bid):
    r = rng(round(x * 10), round(y * 10), "bed")
    zg = float(ground(x, y))
    outer = _ellipse(x, y, rx, ry, rot)
    inner = _ellipse(x, y, rx - .17, ry - .17, rot)
    m.prism("kerb", outer, zg - .02, zg + KERB_H, holes=[inner], top=True, bottom=False)
    m.polygon("soil", inner, zg + SOIL_DZ)
    # flower tufts: crossed leaf cards, muted colours
    for i in range(34):
        a = r.uniform(0, 2 * math.pi)
        rr = math.sqrt(r.random()) * .82
        u, v = rr * (rx - .3) * math.cos(a), rr * (ry - .3) * math.sin(a)
        aa = math.radians(rot)
        px, py = x + u * math.cos(aa) - v * math.sin(aa), y + u * math.sin(aa) + v * math.cos(aa)
        col = FLOWERS[r.randrange(len(FLOWERS))]
        h, w = r.uniform(.26, .40), r.uniform(.20, .30)
        for ang in (r.uniform(0, 90), r.uniform(0, 90) + 60):
            t = math.radians(ang)
            dx, dy = math.cos(t) * w / 2, math.sin(t) * w / 2
            m.quad("leaf", (px - dx, py - dy, zg + SOIL_DZ), (px + dx, py + dy, zg + SOIL_DZ),
                   (px + dx, py + dy, zg + SOIL_DZ + h), (px - dx, py - dy, zg + SOIL_DZ + h),
                   color=col, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


def build(cell, m, lod):
    sf = surfaces(cell)
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    inside = shapely.box(x0, y0, x1, y1)          # keep our own geometry inside the cell
    for bed in BEDS:
        _flowerbed(m, *bed, bid=f"bed{bed[0]}")
    # paved node around the drinking fountain, minus the paths that already run through
    circle = shapely.Point(*NODE).buffer(NODE_R, quad_segs=10).intersection(inside)
    pp = sf.get("path_paved")
    if pp is not None:
        circle = circle.difference(pp)
    m.drape("paving_slab", circle, 0.13)
    # worn apron for the one building (west edge, by the parking)
    b = next((b for b in D.in_cell("buildings", cell) if b["id"] == "w182491176"), None)
    if b is not None:
        bp = shapely.Polygon(b["ring"], b.get("holes") or [])
        hard = [sf[k] for k in ("carriageway", "pavement", "path_paved", "parking", "tram_bed", "cycleway", "cut") if sf.get(k) is not None]
        hard = shapely.union_all(hard) if hard else shapely.Point(1e7, 1e7)
        apron = bp.buffer(2.0, quad_segs=2).difference(bp).difference(hard).intersection(inside)
        parts = [g for g in getattr(apron, "geoms", [apron]) if g.geom_type == "Polygon" and g.area > 20]
        for g in parts:
            m.drape("concrete", g, 0.10)


def place(cell):
    sf = surfaces(cell)

    def z(x, y):
        pt = shapely.Point(x, y)
        for k in ("pavement", "path_paved"):
            if sf.get(k) is not None and sf[k].covers(pt):
                return float(ground(x, y)) + 0.13
        return float(ground(x, y)) + 0.06

    # backrest benches beside the path (rot points at the nearest path point)
    for x, y, rot in ((1642.0, 4954.0, 62.8), (1674.0, 4934.0, -66.1), (1720.0, 4970.0, 57.8),
                      (1724.0, 4926.0, 11.7), (1742.0, 4956.0, 57.8), (1620.0, 4968.0, 49.8)):
        yield "furniture/bench", x, y, z(x, y), rot, 1.0
    # two by the drinking-fountain node
    yield "furniture/bench", 1696.3, 4974.8, z(1696.3, 4974.8), 128.0, 1.0
    yield "furniture/bench", 1702.2, 4981.2, z(1702.2, 4981.2), -52.0, 1.0
    # bins: one at each entrance, one by the node
    for x, y in ((1666.0, 4951.0), (1663.0, 4943.2), (1701.0, 4976.2)):
        yield "furniture/bin_stone", x, y, z(x, y), 0.0, 1.0