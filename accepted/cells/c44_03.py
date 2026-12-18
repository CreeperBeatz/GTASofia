"""c44_03 — Sofia Tech Park, sports end: the sports hall, tennis/soccer pitches and
the construction halls of the new STEM centre.

The ground (surfaces, pitches, roads) is built by the ground modules; this file adds
what a real campus has and the map does not carry: worn gravel shortcuts across the
grass, the "Sport" cafe terrace by the hall, benches and bins by the pitches — and
street lamps, because this whole region has no light_pole points mapped at all.
"""
import math
import shapely
from shapely.geometry import Point, LineString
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
    step = 1.6 if lod == 0 else 3.5
    # worn shortcuts: across the grass wedge north of the football pitch, and
    # between the tennis courts
    _worn(m, sf, [LineString([(7098, -857), (7112, -831)]).buffer(1.3),
                  LineString([(7060, -941), (7077, -923)]).buffer(1.0)], step=step)



def place(cell):
    out = _lamps(cell, seed="l03")
    gz = lambda x, y, dz: float(ground(x, y)) + dz
    r = rng(cell, "terrace")
    # ---- "Sport" cafe terrace along the SW facade of the sports hall (POI edge 0)
    for x, y in ((7087.7, -893.1), (7089.9, -895.2), (7092.1, -897.2)):
        out.append(("furniture/picnic_table", x, y, gz(x, y, .0), -43 + r.uniform(-6, 6), 1.0))
    for x, y in ((7086.7, -892.2), (7093.3, -898.3)):
        out.append(("furniture/bench_iron", x, y, gz(x, y, .0), -133 + r.uniform(-8, 8), 1.0))
    # ---- benches by the bike rack, the football pitch and the tennis courts
    out.append(("furniture/bench_iron", 7077.0, -863.5, gz(7077.0, -863.5, .0), -56, 1.0))
    out.append(("furniture/bench", 7106.0, -884.0, gz(7106.0, -884.0, .0), 63, 1.0))
    out.append(("furniture/bench_iron_flat", 7068.0, -902.0, gz(7068.0, -902.0, .0), 160, 1.0))
    # ---- bins: hall entrance, football pitch, tennis courts
    out.append(("furniture/bin_steel", 7103.4, -894.2, gz(7103.4, -894.2, .0), r.uniform(0, 360), 1.0))
    out.append(("furniture/bin_steel", 7108.0, -881.0, gz(7108.0, -881.0, .0), r.uniform(0, 360), 1.0))
    out.append(("furniture/bin_stone", 7065.0, -904.0, gz(7065.0, -904.0, .0), r.uniform(0, 360), 1.0))
    return out