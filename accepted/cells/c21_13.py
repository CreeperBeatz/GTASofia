"""c21_13 - the Vitosha boulevard street wall and the west edge of the park.

What the shared modules leave empty: round flowerbeds with a low kerb where the
park paths meet the lawn - the spots the park crew keeps replanting. The beds are
placed on real lawn next to a paved path (found from the surface data, never at
fixed coordinates, so they always land on grass); nothing stands in a traffic
lane or in the water, heights from ground()."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

BED_R = 2.0                                     # radius of the soil bed
BED_STEP = 6.0                                  # candidate grid
BED_NEAR = 5.5                                  # how close to a path to stay visible
BED_APART = 55.0                                # minimum distance between two beds
FLOWERS = ("#b8452e", "#c9a03a", "#a34f78", "#d9d2c2", "#7d5ea3")


def _parts(g):
    return list(getattr(g, "geoms", [g])) if g is not None else []


def _dbl(m, mat, A, B, C, D, color=None):
    """Double-sided quad (visible from both sides), as ground/areas.py draws clumps."""
    m.tri(mat, [A, B, C, A, C, D, C, B, A, D, C, A], None, color)


def _flowerbed(m, x, y, rad, r):
    """round bed of soil, low kerb, flower clumps - as ground/areas.py draws them,
    but the soil sits 2.5 cm above the grass drapes it replaces (no flicker)."""
    g = Point(x, y).buffer(rad, 16)
    m.drape("soil", g, .085, 2)
    ring = list(g.exterior.coords)
    m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, .18), (-.06, .18)], ring, closed=True,
            z=lambda xs, ys: ground(xs, ys), caps=False)
    for _ in range(max(8, int(rad * rad * 1.4))):
        cx, cy = r.uniform(x - rad, x + rad), r.uniform(y - rad, y + rad)
        if math.hypot(cx - x, cy - y) > rad - .25: continue
        z = ground(cx, cy) + .085
        w, h = r.uniform(.4, .7), r.uniform(.18, .34)
        col = r.choice(FLOWERS)
        for rot in (0, math.pi / 2):
            ca, sa = math.cos(rot) * w / 2, math.sin(rot) * w / 2
            _dbl(m, "plastic", (cx - ca, cy - sa, z), (cx + ca, cy + sa, z),
                 (cx + ca, cy + sa, z + h), (cx - ca, cy - sa, z + h), col)


def build(cell, m, lod):
    if lod: return
    sf = surfaces(cell)
    cb = cell_box(cell)
    r = rng(cell, "beds")
    green = shapely.union_all([g for g in _parts(sf.get("grass")) if g is not None and g.area > 40] +
                              [g for g in _parts(sf.get("wood")) if g is not None and g.area > 40])
    walk = shapely.union_all([g for g in _parts(sf.get("path_paved")) if g is not None] +
                             [g for g in _parts(sf.get("pavement")) if g is not None])
    water = sf.get("water")
    if green.is_empty or walk.is_empty: return

    # candidate spots: fully on lawn, within BED_NEAR of a path, clear of lanes and water
    x0, y0, x1, y1 = cb.bounds
    cands = []
    gx = math.ceil((x0 + BED_R + 1) / BED_STEP) * BED_STEP
    while gx < x1 - BED_R - 1:
        gy = math.ceil((y0 + BED_R + 1) / BED_STEP) * BED_STEP
        while gy < y1 - BED_R - 1:
            p = Point(gx, gy)
            bed = p.buffer(BED_R + .5)
            if green.covers(bed) and not walk.covers(bed) and walk.distance(p) < BED_NEAR:
                if water is None or not bed.intersects(water):
                    if not any(R.in_lane(px, py, .4) for px, py in bed.exterior.coords[::4]):
                        cands.append(p)
            gy += BED_STEP
        gx += BED_STEP
    if not cands: return

    order = sorted(range(len(cands)), key=lambda i: walk.distance(cands[i]))   # right by the path first
    picked = []
    for i in order:
        p = cands[i]
        if any(p.distance(q) < BED_APART for q in picked): continue
        _flowerbed(m, p.x, p.y, BED_R, r)
        picked.append(p)
        if len(picked) == 3: break