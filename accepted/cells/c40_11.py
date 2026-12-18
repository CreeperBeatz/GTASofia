"""c40_11 hand-made details: the cafe terrace of "Sweet Bar & Grill" along the north wall of the
Asics Arena hexagon (restaurant POI at edge 4, 48 m along), a worn gravel patch in front of the
arena door, and benches + bins under the street trees. Muted, faded colours throughout."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads

# ---- the arena's north wall (edge 4: (6365.8, 799.1) -> (6294.8, 790.5), outward = north)
WA = (6365.8, 799.1)
_wd = (-71.0, -8.6)
_wl = math.hypot(*_wd)
WD = (_wd[0] / _wl, _wd[1] / _wl)          # along the wall, towards the west end
WN = (WD[1], -WD[0])                        # outward normal (into the yard, north)
TERRACE = (36.0, 64.0)                      # metres along the wall the terrace covers
DEEP = (0.3, 3.0)                           # metres out from the wall

WOOD = "#7d654a"
WOOD2 = "#6e5a42"
SOIL = "#4c4034"
DRY = "#77804e"
PARASOL = ("#a05a4c", "#5f7484", "#b0a487")


def _P(u, t=0.0):
    """Point on the terrace frame: u along the wall from WA, t outwards."""
    return (WA[0] + WD[0] * u + WN[0] * t, WA[1] + WD[1] * u + WN[1] * t)


def _ok(sf, x, y, allow=("yard", "grass", "pavement", "path_paved")):
    if roads.in_lane(x, y, .3): return False
    for k in allow:
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)): return True
    return False


def build(cell, m, lod):
    if lod: return                                    # lod 1 and 2: nothing extra
    r = rng(cell, "cells")
    sf = {k: g.intersection(cell_box(cell)) for k, g in surfaces(cell).items() if g is not None}
    ang = math.degrees(math.atan2(WD[1], WD[0]))

    # ---- the deck: pale slabs, 10 cm above the yard
    deck = shapely.Polygon([_P(TERRACE[0], DEEP[0]), _P(TERRACE[1], DEEP[0]),
                            _P(TERRACE[1], DEEP[1]), _P(TERRACE[0], DEEP[1])])
    m.drape("paving", deck, dz=.16, step=3.0)

    # ---- bistro tables with stools, two parasols, planters along the outer edge
    for i, u in enumerate((41.0, 47.5, 54.0, 60.0)):
        x, y = _P(u, 1.7); z = ground(x, y)
        m.tube("metal_dark", [(x, y, z + .16), (x, y, z + .74)], .05, 6)
        m.box("wood", (x, y, z + .75), (.76, .76, .05), rot=r.uniform(0, 90), color=r.choice((WOOD, WOOD2)))
        for s in (-1, 1):
            sx, sy = x + WD[0] * .8 * s + WN[0] * r.uniform(-.3, .3), y + WD[1] * .8 * s + WN[1] * r.uniform(-.3, .3)
            m.box("wood", (sx, sy, z + .38), (.32, .32, .44), rot=r.uniform(0, 90), color=WOOD2)
    for u in (44.0, 51.0, 57.5):
        x, y = _P(u, 2.4); z = ground(x, y)
        m.tube("metal_dark", [(x, y, z + .16), (x, y, z + 2.35)], .035, 6)
        m.revolve("fabric", [(.03, 2.42), (1.45, 2.0), (1.45, 1.96), (.03, 2.34)], (x, y, z), sides=10,
                  color=r.choice(PARASOL))
    u = TERRACE[0] + 1.5
    while u < TERRACE[1] - 1.0:
        x, y = _P(u, 2.7); z = ground(x, y)
        m.box("wood", (x, y, z + .41), (1.5, .44, .5), rot=ang, color=r.choice((WOOD, WOOD2)))
        m.box("soil", (x, y, z + .64), (1.38, .32, .06), rot=ang, color=SOIL)
        for _ in range(3):                             # a few dried-out shrub tufts
            tx = x + WD[0] * r.uniform(-.5, .5) + WN[0] * r.uniform(-.06, .06)
            ty = y + WD[1] * r.uniform(-.5, .5) + WN[1] * r.uniform(-.06, .06)
            m.box("grass", (tx, ty, z + .78), (r.uniform(.25, .4), r.uniform(.25, .4), r.uniform(.2, .34)),
                  rot=r.uniform(0, 90), color=DRY)
        u += 4.2

    # ---- worn gravel in front of the arena door (restaurant at 48 m along edge 4)
    x, y = _P(48.0, 1.4)
    ell = shapely.Polygon([(x + 3.0 * math.cos(a), y + 1.5 * math.sin(a)) for a in
                           [i * math.pi / 8 for i in range(16)]])
    m.drape("gravel", ell, dz=.09, step=2.5)


def place(cell):
    """Benches and bins under the street trees that stand beside a pavement."""
    sf = {k: g for k, g in surfaces(cell).items() if g is not None}
    r = rng(cell, "places")
    n = 0
    for t in D.points.get("tree", []):
        if t["cell"] != cell or n >= 6: continue
        for k in range(8):
            a = k * math.pi / 4
            dx, dy = math.cos(a), math.sin(a)
            bx, by = t["x"] + dx * 1.6, t["y"] + dy * 1.6
            if not _ok(sf, bx, by, ("pavement", "path_paved", "yard")): continue
            if any(math.hypot(bx - p["x"], by - p["y"]) < 8 for p in D.points.get("bench", []) if p["cell"] == cell): continue
            z = ground(bx, by) + (.13 if _on_pave(sf, bx, by) else 0)
            rot = math.degrees(math.atan2(-dy, -dx)) + r.uniform(-6, 6)   # face away from the tree
            yield "furniture/" + r.choice(("bench", "bench_iron")), bx, by, z, rot, .95 + .12 * r.random()
            qx, qy = bx + dx * 1.1, by + dy * 1.1
            if _ok(sf, qx, qy, ("pavement", "path_paved", "yard")):
                yield "furniture/bin_steel", qx, qy, ground(qx, qy) + (.13 if _on_pave(sf, qx, qy) else 0), r.uniform(0, 360), 1.0
            n += 1
            break


def _on_pave(sf, x, y):
    for k in ("pavement", "path_paved"):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)): return True
    return False