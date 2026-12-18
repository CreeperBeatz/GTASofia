"""Cell c32_10 (the forest by Цариградско / Гаврил Генов): the mapped footway
ends in the woods, so this cell adds the dirt routes people actually walk -
one from the paved footway north-east through the pines down to the
observatory side, one south-west to the corner where the fence has no gate
(the informal entrance); a paved apron in front of the round kiosk; benches
along the west edge and an info board by the south-west path.  The dirt sits
at 0.10: above the wood-litter patches (0.08), hidden under the path_paved
ends (0.13) so the routes die exactly where the paving starts."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces

WORN_DZ = 0.10        # dirt over grass / wood floor / litter patches
PAVE_DZ = 0.13
FAN_DZ = 0.15         # the worn patch on the paved corner, 2 cm above it

PATH_A = [(4645.5, 540.2), (4649.0, 511.0), (4655.0, 486.0), (4663.0, 467.0)]
PATH_B = [(4645.5, 540.2), (4632.0, 521.0), (4620.0, 509.0), (4613.5, 502.5)]
FAN = (4611.9, 501.5)             # where the fence corner has no gate
KIOSK_PAD = (4623.5, 470.2, 3.2)  # gravel apron in front of the round kiosk
KIOSK_S = 471.2                   # keep the pad clear of the kiosk wall

SOIL = "#c9bda9"                 # worn dirt, russet under a pale dust tint
SOIL_DARK = ("#b3a68f", "#d2c7b3", "#a89b84")

CELL_BOX = shapely.box(4600, 400, 4800, 600)


# ---------------------------------------------------------------- helpers
def _dirt(m, g, dz, r, tint, darks, step=3):
    """One dirt piece plus a few darker / lighter pours on top."""
    m.drape("soil", g, dz, step, tint)
    x0, y0, x1, y1 = g.bounds
    for _ in range(max(2, int((x1 - x0 + y1 - y0) / 6))):
        cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
        s = r.uniform(0.8, 2.0)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(cx + s * (dx * ca - dy * sa), cy + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.3:
            continue
        m.drape("soil", poly, dz + 0.02, 2, r.choice(darks))


def _blob(m, mat, cx, cy, rad, dz, r, tints, n=11, wob=0.5):
    a0 = r.uniform(0, 2 * math.pi)
    pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        rad_i = rad * (1 + wob * (r.random() * 2 - 1))
        pts.append((cx + rad_i * math.cos(a), cy + rad_i * math.sin(a)))
    m.drape(mat, shapely.Polygon(pts), dz, 3, r.choice(tints))


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "streets")
    fine = lod == 0
    sf = surfaces(cell)
    # the mapped gravel / soil footways sit at 0.02: keep the new dirt off them
    keep_off = sf.get("path_unpaved") or shapely.Point(1e7, 1e7)

    # -- the two dirt routes through the forest
    for (pts, w) in ((PATH_A, 1.8), (PATH_B, 1.6)):
        g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1)
        g = g.difference(keep_off).intersection(CELL_BOX)
        if g.is_empty:
            continue
        _dirt(m, g, WORN_DZ, r, SOIL, SOIL_DARK)

    if fine:
        # worn spots where the routes bend, and the dirt over the paved corner
        for (x, y) in ((4649.0, 511.0), (4655.0, 486.0), (4632.0, 521.0), (4620.0, 509.0)):
            _blob(m, "soil", x, y, r.uniform(1.0, 1.7), WORN_DZ + 0.02, r, SOIL_DARK)
        _blob(m, "soil", *FAN, 1.7, FAN_DZ, r, SOIL_DARK, wob=0.4)

        # -- gravel apron in front of the round kiosk (clear of its wall)
        pad = Point(*KIOSK_PAD[:2]).buffer(KIOSK_PAD[2]).intersection(
            shapely.box(4600, 400, 4800, KIOSK_S)).difference(keep_off)
        # -- paved apron in front of the round kiosk (clear of its wall):
        #    slabs at pavement height read as a forecourt even in tree shade
        pad = Point(*KIOSK_PAD[:2]).buffer(KIOSK_PAD[2]).intersection(
            shapely.box(4600, 400, 4800, KIOSK_S)).difference(keep_off)
        if not pad.is_empty:
            m.drape("paving_slab", pad, PAVE_DZ, 3, "#c8c4ba")
            for _ in range(3):
                p = pad.representative_point()
                q = shapely.Point(p.x + r.uniform(-1.2, 1.2),
                                  min(p.y + r.uniform(-1.0, 0.6), KIOSK_S - 0.4))
                if not pad.contains(q):
                    continue
                _blob(m, "paving_slab", q.x, q.y, r.uniform(0.4, 0.8), PAVE_DZ + 0.02, r,
                      ("#b2aea4", "#a8a49a"), wob=0.4)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        # wooden benches along the west forest edge, facing the path
        ("furniture/bench", 4611.0, 545.0, 15),
        ("furniture/bench", 4610.5, 557.0, 5),
        ("furniture/bench", 4609.5, 567.0, -5),
        # info board and bin where the south-west path meets the footway
        ("furniture/info_board", 4606.0, 505.0, -20),
        ("furniture/bin_steel", 4607.5, 503.5, 30),
    ):
        yield n, x, y, ground(x, y) + 0.06, rot + r.uniform(-5, 5), 0.96 + 0.08 * r.random()