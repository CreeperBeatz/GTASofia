"""Cell c04_-5 (Buxton South / Бъкстон-юг, northern half, x -1000..-800, y -2600..-2400):
the Национална футболна база - curved Дом на футбола office, the internal asphalt loop,
the mowed pitch to the south, the wood and the forest path in the west, the clay court
and playground at the east edge.

The shared modules already cover the base well (pitch, fences, roads, shelter), so this
script only adds what people actually leave behind:
  - a worn gravel pad at the bus stop so the grass beside the shelter is not trampled,
    with a bench and a steel bin next to it
  - a worn dirt rest pad on the forest path with a picnic table and a bench under the
    two trees that grow there
Nothing tall goes near a carriageway; nothing floats (z from ground())."""
import math
import shapely
from shapely.geometry import Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
from ks import roads as R

GRAVEL_Z = 0.11       # worn pad on the 0.06 grass
DIRT_Z = 0.10

# pads: centre, radius, material, tint
PADS = [
    ((-884.5, -2501.5), 2.2, "gravel", "#c3b9a3"),    # bus stop, north of the 3.7 m lane
    ((-930.0, -2467.0), 3.0, "soil", "#c9beaa"),      # rest spot on the forest path
]


def _ctx(cell):
    sf = surfaces(cell)
    free = unary_union([sf[n] for n in ("grass", "yard", "bare", "wood")
                        if n in sf and not sf[n].is_empty])
    near = sbox(-1040, -2640, -760, -2360)
    lane = unary_union([R.line(r).buffer(r["width"] / 2 + 0.6, cap_style=2)
                        for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                        and R.line(r).intersects(near)] or [Point(1e7, 1e7)])
    hs = unary_union([shapely.Polygon(b["ring"]) for b in D.buildings
                      if b.get("cell") == cell] or [Point(1e7, 1e7)])
    return free.difference(lane).difference(hs.buffer(0.3))


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    ctx = _ctx(cell)
    r = rng(cell, "base")
    step = 4 if lod == 0 else 16
    for (x, y), rad, mat, tint in PADS:
        g = Point(x, y).buffer(rad, 16).intersection(ctx)
        if g.is_empty or g.area < 2.0:
            continue
        dz = GRAVEL_Z if mat == "gravel" else DIRT_Z
        m.drape(mat, g, dz, step, tint)
        if lod == 0:                       # a couple of darker trodden patches
            for _ in range(2):
                a = r.uniform(0, 2 * 3.14159)
                d = r.uniform(0, rad * 0.5)
                cx, cy = x + d * math.cos(a), y + d * math.sin(a)
                s = r.uniform(0.5, 1.0)
                m.drape(mat, shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7).intersection(g),
                        dz + 0.02, 2, "#b0a48e" if mat == "soil" else "#a89c86")


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench", -884.5, -2501.5, 250),     # bus stop, facing the lane
        ("furniture/bin_steel", -886.5, -2501.0, 30),
        ("furniture/picnic_table", -931.0, -2468.0, 32),   # forest rest spot
        ("furniture/bench", -928.8, -2466.2, 212),
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()