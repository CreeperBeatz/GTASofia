"""c21_10 - the Hilton forecourt (bul. Bulgaria 1).

From the drone photo (photos/w23149573_2.jpg): the entrance court in front of the
tower is paved in a 2 m checker of sun-faded pink-tan and warm-grey tiles with dark
joints; lawn islands with red flower strips edge the court. The mapped "Sun Dance"
sculpture (2595.1,504.3) is placed by the shared furniture module from the point
data; here only the paving, the flower strips and the street furniture that keeps
the entrance drive off the pedestrian paving.

Nothing here is in a traffic lane or inside a building; all heights are
ground(x, y) + dz, overlays clear the path_paved drapes (dz .13) by >= 2 cm.
"""
import math
from shapely.geometry import Point, box as sbox
from shapely.ops import unary_union
from ks import ground, rng, surfaces, roads

# ---- the checker court ------------------------------------------------------
TILE = 2.0                     # tile side, m (drone photo)
TILE_A, TILE_B = "#c2a493", "#a9a59d"   # pink-tan / warm grey, sun-faded
GROUT = "#6e675f"              # dark joint bed seen through the 8 cm gaps
BASE_DZ = .15                  # joint bed: clears path_paved (.13) by 2 cm
TILE_DZ = .17                  # tiles 2 cm above the bed
COURT = sbox(2505, 446, 2600, 552)      # the court in front of the tower's north face
KEEP = ("path_paved", "yard")           # paved classes that get the checker
AVOID = ("carriageway", "parking", "building", "pavement", "water", "steps", "cycleway")

# ---- flower strips on the lawn edges ---------------------------------------
BED_DZ = .12                   # raised soil bed over grass (.06)
FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#a83a5a", "#c2b04a"]


def _parts(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if hasattr(g, "geoms") else [g]


def _lane():
    """Where cars may drive (as the checker sees it): no soil or flowers there."""
    return unary_union([roads.line(r).buffer(r["width"] / 2 + .3, cap_style=2)
                        for r in roads.drivable() if not r["bridge"] and not r["tunnel"]])


def _court():
    """The paved court polygons in front of the tower, minus everything else."""
    sf = surfaces("c21_10")
    g = unary_union([q for k in KEEP for q in _parts(sf.get(k))]).intersection(COURT)
    for k in AVOID:
        g = g.difference(unary_union(_parts(sf.get(k))))
    return unary_union([q for q in _parts(g) if q.area > 25])


def _clump(m, x, y, z, w, h, color):
    """Two crossed double-sided quads: a flower clump (as in ground/areas.py)."""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot) * w / 2, math.sin(rot) * w / 2
        m.tri("plastic", [(x - ca, y - sa, z), (x + ca, y + sa, z), (x + ca, y + sa, z + h),
                          (x - ca, y - sa, z), (x + ca, y + sa, z + h), (x - ca, y - sa, z + h)],
              None, color)


def build(cell, m, lod):
    if cell != "c21_10": return
    r = rng("c21_10", "court")
    court = _court()
    if court.is_empty: return

    # --- checker: dark joint bed first, then inset tiles in two tones
    m.drape("paving", court, BASE_DZ, 2, GROUT)
    x0, y0, x1, y1 = court.bounds
    ix0, iy0 = math.floor(x0 / TILE), math.floor(y0 / TILE)
    A, B = [], []
    for iy in range(iy0, int(math.ceil(y1 / TILE)) + 1):
        for ix in range(ix0, int(math.ceil(x1 / TILE)) + 1):
            t = sbox(ix * TILE, iy * TILE, (ix + 1) * TILE, (iy + 1) * TILE)
            t = t.intersection(court)
            if t.is_empty or t.area < 1.2: continue
            t = t.buffer(-.04, join_style=2)               # 8 cm joint between tiles
            if t.is_empty: continue
            (A if (ix + iy) % 2 == 0 else B).append(t)
    if A: m.drape("paving", unary_union(A), TILE_DZ, 2, TILE_A)
    if B: m.drape("paving", unary_union(B), TILE_DZ, 2, TILE_B)

    # --- flower strips where the court meets the lawn islands
    if not lod:
        lawns = unary_union(_parts(surfaces("c21_10").get("grass"))).difference(_lane())
        for strip in _parts(lawns.intersection(court.buffer(2.2)).difference(court)):
            if strip.area < 12: continue
            for q in _parts(strip):
                if q.area < 12: continue
                m.drape("soil", q, BED_DZ, 2)
                inner = q.buffer(-.25)
                if inner.is_empty: continue
                # long thin bands along the court edge: density follows their length
                bx0, by0, bx1, by1 = inner.bounds
                n = 0
                for gx in range(int((bx1 - bx0) / .95) + 1):
                    for gy in range(int((by1 - by0) / .95) + 1):
                        cx = bx0 + gx * .95 + r.uniform(-.22, .22)
                        cy = by0 + gy * .95 + r.uniform(-.22, .22)
                        if not inner.contains(Point(cx, cy)) or roads.in_lane(cx, cy, .4): continue
                        _clump(m, cx, cy, ground(cx, cy) + BED_DZ, r.uniform(.5, .95),
                               r.uniform(.22, .42), r.choice(FLOWERS))
                        n += 1
                        if n > 200: break
                    if n > 200: break


def place(cell):
    if cell != "c21_10": return
    # bollard row flanking the entrance drive (3.6 m NW of its centre line,
    # all verified off the lane and on the parking surface)
    for x, y in ((2543.9, 479.6), (2548.1, 481.4), (2552.3, 483.2), (2556.6, 485.0),
                 (2560.8, 486.8), (2565.0, 488.6), (2569.2, 490.4)):
        yield "furniture/bollard", x, y, ground(x, y), 0.0, 1.0
    # a bench and a bin on the grass by the Sun Dance sculpture, facing the court
    yield "furniture/bench_iron", 2588.5, 499.0, ground(2588.5, 499.0) + .07, 180.0, 1.0
    yield "furniture/bin_steel", 2591.5, 501.0, ground(2591.5, 501.0) + .07, 200.0, 1.0