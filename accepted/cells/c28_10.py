"""Cell c28_10 (Lozenets North / Лозенец-север): the wedge of brick co-op blocks between
Елин Пелин, Цанко Церковски and Митрополит Кирил Видински. What the shared modules leave
empty: worn paved ribbons through the big green court between the two rows (the way people
really walk from the Елин Пелин pavement to the Цанко Церковски one, past the trees), the
small paved plaza with the Кръстю Сарафов memorial, a couple of benches under the court
trees, clothes lines strung in the court, and bins at the path heads. Nothing tall goes
near a carriageway or into a building footprint."""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths
DIRT_Z = 0.09        # worn dirt over the 0.06 yard

# The court is a band of open ground between the two building rows (y 506-516, x 3812-3860)
# with a north-south corridor (x 3820-3832) up to Цанко Церковски and a strip east of the
# villa down to the restaurant. Paths follow what is actually open ground.
# courtyard paths: polyline, width, material, base tint
PATHS = [
    # east-west ribbon through the band, past the trees
    ([(3813, 510.5), (3822, 511), (3830, 510), (3839, 511), (3848, 510), (3855, 512)], 2.0, "paving_slab", "#c8c4ba"),
    # north-south corridor up to Цанко Церковски
    ([(3825, 546), (3826, 534), (3826.5, 522), (3826, 512)], 2.0, "paving_slab", "#c9c5bb"),
    # spur east of the villa to the memorial plaza and on to the restaurant front
    ([(3853, 511), (3853.5, 504), (3851.6, 496.2), (3851, 490), (3849, 484), (3847.5, 481.5)], 1.5, "paving_slab", "#c6c2b8"),
]

# worn dirt desire lines across the court grass
DIRT = [
    ([(3827, 513.2), (3833, 514.2), (3840, 513.5), (3847, 514)], 1.1),
    ([(3826, 528), (3828.5, 536), (3827.5, 544)], 1.0),
]

# memorial plaza: centre, radius
PLAZA = ((3851.6, 496.2), 2.7)

# clothes lines in the court, north of the path, clear of every footprint
CLOTHESLINES = [
    ((3815.5, 513.5), (3821.5, 515.0)),
    ((3824.0, 513.0), (3830.0, 514.5)),
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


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


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        z = g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    for t in sorted(r.uniform(0.28, 0.72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint in PATHS:
        _ribbon(m, pts, w, mat, tint, PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    if fine:
        for pts, w in DIRT:
            _ribbon(m, pts, w, "soil", "#b4a88f", DIRT_Z, 2, r, True, DIRT_DARK + DIRT_LIGHT)
        # memorial plaza: a paved disc with a darker centre pour and a kerb ring
        (cx, cy), rad = PLAZA
        disc = Point(cx, cy).buffer(rad, 16)
        m.drape("paving_slab", disc, PAVE_Z, 2, "#ccc8be")
        m.drape("paving_slab", Point(cx, cy).buffer(rad * 0.55, 12), PAVE_Z + 0.02, 2, "#b8b4aa")
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    """Statue on its plaza, benches under the court trees, bins and a bike rack."""
    r = rng(cell, "place")
    near = shapely.box(*cell_box(cell).bounds).buffer(30)
    hs = [shapely.Polygon(b["ring"]) for b in D.buildings
          if shapely.Polygon(b["ring"]).intersects(near)]

    def ok(x, y):
        if R.in_lane(x, y, 0.4):
            return False
        return not any(h.covers(Point(x, y)) for h in hs)

    made = []
    # Кръстю Сарафов memorial: the OSM point sits inside the villa footprint, the statue
    # stands on the paved plaza just east of it, facing back along the court path
    if ok(3851.6, 496.2):
        made.append(("furniture/statue", 3851.6, 496.2, 165.0, 1.0))
    for x, y, rot in ((3824.6, 517.8, 205),    # under the court tree (3823, 517)
                      (3836.4, 509.3, 320),    # under the tree (3838, 508)
                      (3853.4, 499.0, 90),     # plaza bench by the villa gate
                      (3849.6, 513.2, 260)):   # east end of the band, facing the plaza
        if ok(x, y):
            made.append(("furniture/bench_iron", x, y, rot, 1.0))
    for x, y, rot in ((3828.3, 512.4, 0),      # by the corridor junction
                      (3849.2, 508.6, 60),     # east end of the band
                      (3852.8, 484.0, 150)):   # restaurant approach
        if ok(x, y):
            made.append(("furniture/bin_steel", x, y, rot, 1.0))
    if ok(3854.5, 508.5):
        made.append(("furniture/bike_rack", 3854.5, 508.5, 90.0, 1.0))
    for n, x, y, rot, sc in made:
        z = float(ground(x, y)) + 0.13 if n.endswith(("bench_iron", "statue")) else float(ground(x, y)) + 0.06
        yield n, round(x, 2), round(y, 2), round(z, 2), rot + r.uniform(-5, 5), sc