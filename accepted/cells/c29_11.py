"""Cell c29_11 (Vasil Levski Stadium quarter): the park south and west of the stadium.
What the shared modules leave empty: the sand playground pad under the trees at (4061.7, 661.4)
(OSM has the playground point but no area, so no equipment is auto-placed), worn dirt desire
lines through the rest area with its wooden benches and picnic tables, and the worn paved
apron along the bus-gate service road west of the stadium. Nothing tall near a carriageway,
nothing inside a footprint."""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

SAND_Z = 0.06        # playground sand over the wood litter (same dz as the areas module)
DIRT_Z = 0.09        # worn dirt over the 0.06 yard
PAVE_Z = 0.13        # apron paving

# the sand pad: centre and size in metres, corners rounded
PAD = ((4061.7, 661.4), 12.0, 9.0)

# worn dirt desire lines through the rest area (south of the diagonal road)
DIRT = [
    ([(4049.5, 650.5), (4053.0, 655.0), (4056.0, 658.5), (4058.5, 660.6)], 1.1),   # benches -> pad
    ([(4052.0, 649.0), (4055.5, 644.0), (4059.0, 640.5), (4064.0, 638.5)], 1.0),   # south benches
    ([(4056.0, 658.5), (4056.2, 664.0), (4058.5, 668.0), (4063.0, 670.0), (4068.0, 668.5), (4072.5, 672.0)], 1.0),  # loop east into the wood
    ([(4067.7, 661.0), (4073.0, 665.0), (4078.0, 671.0)], 0.9),                     # pad -> east
]

# worn paved apron along the bus-gate service road, west of the stadium
APRON = ([(4099.8, 738.2), (4105.5, 740.3), (4110.5, 742.2)], 2.6, "paving_slab", "#c9c5bb")

SAND_TINTS = ("#d8c9a4", "#cfc09b", "#e0d2b0")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 14))
    for _ in range(n):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        col = r.choice(patch_cols)
        m.drape(mat, poly, dz + 0.02, 2, col)


def _pad(m, r, fine):
    """The sand playground pad: rounded sand rectangle, darker swept sand inside, a
    wooden log edging of a few posts along the south side."""
    (cx, cy), w, h = PAD
    g = sbox(cx - w / 2 + 1, cy - h / 2 + 1, cx + w / 2 - 1, cy + h / 2 - 1).buffer(1.0, 8)
    m.drape("sand", g, SAND_Z, 2, "#d5c6a2")
    if not fine:
        return
    m.drape("sand", Point(cx, cy).buffer(min(w, h) * 0.30, 12), SAND_Z + 0.02, 2, "#cabb96")
    for _ in range(5):                       # scuffed, trodden patches near the middle
        p = Point(cx + r.uniform(-w * 0.3, w * 0.3), cy + r.uniform(-h * 0.3, h * 0.3))
        poly = p.buffer(r.uniform(0.7, 1.6), 8).intersection(g)
        if poly.area < 0.4:
            continue
        m.drape("sand", poly, SAND_Z + 0.03, 2, r.choice(SAND_TINTS))
    # a few log posts along the south edge, half sunk
    gz = ground(cx, cy - h / 2 + 0.6)
    for t in (-0.32, -0.11, 0.10, 0.31):
        x, y = cx + t * w, cy - h / 2 + 0.6
        m.tube("wood", [(x, y, ground(x, y) - 0.15), (x, y, ground(x, y) + 0.42)],
               0.11, 7, "#8a7458")


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "park")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    _pad(m, r, fine)
    if fine:
        for pts, w in DIRT:
            _ribbon(m, pts, w, "soil", "#b4a88f", DIRT_Z, 2, r, True, DIRT_DARK + DIRT_LIGHT)
    pts, w, mat, tint = APRON
    _ribbon(m, pts, w, mat, tint, PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT)


# ---------------------------------------------------------------- place
def place(cell):
    """Playground equipment on the sand pad, benches by the bus gates, two rest-area
    benches and bins. Everything checked against lanes and building footprints."""
    r = rng(cell, "place")
    hs = [shapely.Polygon(b["ring"]) for b in D.buildings if b["cell"] == cell]
    near = shapely.box(*cell_box(cell).bounds).buffer(30)
    hs += [shapely.Polygon(b["ring"]) for b in D.buildings
           if b["cell"] != cell and shapely.Polygon(b["ring"]).intersects(near)]

    def ok(x, y):
        if R.in_lane(x, y, 0.4):
            return False
        return not any(h.covers(Point(x, y)) for h in hs)

    made = []
    # playground set on the sand pad (clear of the tree trunk at 4063.1, 660.3)
    for nm, x, y, rot in (("furniture/swing", 4058.3, 663.6, 90),
                          ("furniture/slide", 4065.6, 663.9, 180),
                          ("furniture/climbing_frame", 4064.6, 658.4, 0),
                          ("furniture/seesaw", 4058.0, 658.3, 25)):
        if ok(x, y):
            made.append((nm, x, y, SAND_Z, rot))
    # benches by the stadium bus gates (south of the service road) and in the rest area
    for nm, x, y, rot in (("furniture/bench_iron", 4107.5, 738.3, 60),
                          ("furniture/bench_iron", 4102.5, 736.6, 78),
                          ("furniture/bench_iron", 4056.8, 652.3, 160),
                          ("furniture/bench_iron", 4059.6, 645.3, 340)):
        if ok(x, y):
            made.append((nm, x, y, 0.06, rot))
    for nm, x, y, rot in (("furniture/bin_steel", 4062.6, 666.9, 20),
                          ("furniture/bin_steel", 4053.6, 655.2, 120),
                          ("furniture/bin_steel", 4104.8, 737.2, 60)):
        if ok(x, y):
            made.append((nm, x, y, 0.06, rot))
    for n, x, y, dz, rot in made:
        z = float(ground(x, y)) + dz
        yield n, round(x, 2), round(y, 2), round(z, 2), rot + r.uniform(-5, 5), 1.0