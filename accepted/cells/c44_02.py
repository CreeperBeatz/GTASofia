"""c44_02 — Sofia Tech Park, middle cell: the office slabs, the 4-storey parking and
the little plaza with the two mapped fountains at its south-west corner.

The ground is built by the ground modules; this file adds what the map does not carry:
paving over the two amenity=fountain areas (they are areas, not points, so no prop
module places them), worn gravel shortcuts across the grass, bins around the plaza —
and street lamps, because this whole region has no light_pole points mapped at all.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

# ------------------------------------------------------------------ shared helpers
# (cells stand alone: these are copied into every cell file, never imported)
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
       "wood": .06, "flowerbed": .06, "path_unpaved": .02}
_OKS = ("pavement", "path_paved", "cycleway", "grass", "yard", "path_unpaved", "parking", "bare", "industrial")


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt): return k
    return None


def _lanes(cell):
    bx = cell_box(cell).bounds
    nb = shapely.box(bx[0] - 60, bx[1] - 60, bx[2] + 60, bx[3] + 60)
    return [(RO.line(r), r["width"] / 2 - .1) for r in RO.drivable()
            if not r.get("tunnel") and not r.get("bridge") and RO.line(r).intersects(nb)]


def _worn(m, sf, strips, mat="gravel", dz=.09, step=1.6):
    """Worn shortcuts: only the part that falls on grass keeps a surface."""
    g = sf.get("grass")
    if g is None: return
    for poly in strips:
        cut = shapely.intersection(poly, g)
        if cut.is_empty or cut.area < 5: continue
        m.drape(mat, cut, dz, step)


def _lamps(cell, step=32.0, seed="lamp"):
    """Street lamps along the campus roads, arm over the road, like the mapped
    12 m steel poles elsewhere in the region."""
    sf = surfaces(cell)
    lanes = _lanes(cell)
    box = cell_box(cell).buffer(-5)
    keep = [Point(p["x"], p["y"]) for p in D.points.get("tree", []) if box.buffer(4).covers(Point(p["x"], p["y"]))]
    gates = [Point(p["x"], p["y"]) for p in D.points.get("lift_gate", []) if box.buffer(4).covers(Point(p["x"], p["y"]))]
    out, seen = [], []
    for r in RO.drivable():
        if r.get("tunnel") or r.get("bridge"): continue
        ln = RO.line(r)
        if ln.length < 25 or not ln.intersects(box): continue
        L = ln.length
        s = 8.0 + rng(cell, r["id"], seed).uniform(0, step * .6)
        while s <= L - 8:
            p = ln.interpolate(s)
            if box.covers(p):
                p2 = ln.interpolate(min(s + .6, L))
                tx, ty = p2.x - p.x, p2.y - p.y
                tl = math.hypot(tx, ty)
                spot = None
                if tl > 1e-6:
                    nx, ny = -ty / tl, tx / tl
                    for side in (1, -1):
                        off = r["width"] / 2 + .6
                        while off <= r["width"] / 2 + 7:
                            x, y = p.x + side * nx * off, p.y + side * ny * off
                            if not box.covers(Point(x, y)): break
                            if all(l2.distance(Point(x, y)) >= hw + .1 for l2, hw in lanes):
                                c = _cls(sf, x, y)
                                if c in _OKS and not any(q.distance(Point(x, y)) < 2.4 for q in keep) \
                                        and not any(q.distance(Point(x, y)) < 3.5 for q in gates):
                                    spot = (x, y, c); break
                                if c in ("building", "water"): break
                            off += .5
                        if spot: break
                if spot and all(math.dist(spot[:2], q[:2]) >= 16 for q in seen):
                    seen.append(spot)
                    q = ln.interpolate(ln.project(Point(spot[0], spot[1])))
                    out.append(("lights/lamp_steel", spot[0], spot[1],
                                float(ground(spot[0], spot[1])) + _DZ.get(spot[2], .0),
                                math.degrees(math.atan2(q.y - spot[1], q.x - spot[0])),
                                1.36 + rng(cell, round(spot[0] * 3), round(spot[1] * 3), "ls").uniform(0, .07)))
            s += step
    return out


# ------------------------------------------------------------------ the cell
def build(cell, m, lod):
    if lod >= 2: return
    sf = surfaces(cell)
    # the two mapped fountains are areas: pave their basins so the plaza reads as one
    for a in D.in_cell("areas", cell):
        if a["kind"] == "amenity=fountain":
            m.drape("paving", Polygon(a["ring"]), .13, 2.0 if lod == 0 else 4.0)
    if lod == 0:
        # worn shortcuts: plaza -> information board to the north, plaza -> path to the east
        _worn(m, sf, [LineString([(7024, -1160), (7036, -1148)]).buffer(1.2),
                      LineString([(7047, -1181), (7062, -1174)]).buffer(1.2)])


def place(cell):
    out = _lamps(cell, seed="l02")
    gz = lambda x, y, dz: float(ground(x, y)) + dz
    r = rng(cell, "plaza")
    # ---- the two fountains stand on their paved basins
    out.append(("furniture/fountain", 7023.7, -1170.4, gz(7023.7, -1170.4, .13), r.uniform(0, 360), 1.8))
    out.append(("furniture/fountain", 7039.4, -1186.9, gz(7039.4, -1186.9, .13), r.uniform(0, 360), 1.5))
    out.append(("furniture/drinking_fountain", 7031.5, -1179.0, gz(7031.5, -1179.0, .13), 132, 1.0))
    # ---- bins around the plaza and the pedestrian area to the north
    out.append(("furniture/bin_steel", 7058.5, -1186.0, gz(7058.5, -1186.0, .13), r.uniform(0, 360), 1.0))
    out.append(("furniture/bin_stone", 7031.0, -1112.0, gz(7031.0, -1112.0, .13), r.uniform(0, 360), 1.0))
    out.append(("furniture/bin_steel", 7014.0, -1108.0, gz(7014.0, -1108.0, .13), r.uniform(0, 360), 1.0))
    return out