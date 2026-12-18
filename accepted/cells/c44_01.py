"""c44_01 — Sofia Tech Park, north cell: the Collider activity centre on the corner of
бул. Цариградско шосе, the Forum "John Atanasov", Tech Park Residence and the little
playground with the two memorials.

The ground is built by the ground modules; this file adds what the map does not carry:
the Climbar cafe terrace on the paved strip by the Collider's SW facade, bins by the
Forum, worn gravel shortcuts — and street lamps, because this whole region has no
light_pole points mapped at all.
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
    if lod == 0:
        # worn shortcuts: along the Collider's south-west side, and through the grass
        # corridor between the Collider and the Forum
        _worn(m, sf, [LineString([(7030, -1355), (7045, -1340)]).buffer(1.3),
                      LineString([(7096, -1240), (7112, -1222)]).buffer(1.2)])


def place(cell):
    out = _lamps(cell, seed="l01")
    gz = lambda x, y, dz: float(ground(x, y)) + dz
    r = rng(cell, "climbar")
    # ---- Climbar cafe terrace on the paved strip by the Collider's SW facade (POI edge 4)
    for x, y in ((7039.0, -1355.7), (7040.3, -1358.4), (7041.5, -1361.1)):
        out.append(("furniture/picnic_table", x, y, gz(x, y, .13), -65 + r.uniform(-6, 6), 1.0))
    out.append(("furniture/bench_iron", 7038.4, -1354.0, gz(7038.4, -1354.0, .13), -67, 1.0))
    out.append(("furniture/bench_iron", 7042.4, -1362.6, gz(7042.4, -1362.6, .13), 117, 1.0))
    # ---- bins by the Forum entrance, the north plaza and the Forum's SW corner
    out.append(("furniture/bin_steel", 7121.9, -1242.5, gz(7121.9, -1242.5, .13), r.uniform(0, 360), 1.0))
    out.append(("furniture/bin_stone", 7072.0, -1204.0, gz(7072.0, -1204.0, .13), r.uniform(0, 360), 1.0))
    out.append(("furniture/bin_steel", 7101.0, -1224.0, gz(7101.0, -1224.0, .06), r.uniform(0, 360), 1.0))
    return out