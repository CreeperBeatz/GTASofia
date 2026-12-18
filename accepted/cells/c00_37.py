"""c00_37: the HitMax hypermarket on buil. Pancho Vladigerov - a DIY box with a big car park.
What the generic modules leave empty here: the shopfront life - planters and shrubs flanking
the entrances, a trolley corral, benches and bins on the apron, a bike rack, and a row of
young planes along the east grass strip. All placed from the mapped entrances and surfaces.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, cell_box, kit

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway", "parking")
_DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "grass": .06, "wood": .06,
       "yard": .06, "bare": .06, "industrial": .06, "flowerbed": .06}


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved"))
    free = U(("yard", "grass", "bare", "industrial")).difference(blocked).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _hyper(b):
    """the HitMax box of this cell"""
    for bb in D.in_cell("buildings", cell_of(b) if False else "c00_37"):
        if bb.get("name", "").lower().startswith("hitmax") or (bb.get("tags") or {}).get("shop") == "supermarket":
            return bb
    return None


def cell_of(_): return "c00_37"


def _fronts(b):
    """(x, y, nx, ny, angle_deg) of every mapped entrance, pushed 0.4 m out of the wall"""
    R = b["ring"]; out = []
    for p in (b.get("entrances") or []):
        i = p.get("edge")
        if i is None or i >= len(R): continue
        a0, a1 = R[i], R[(i + 1) % len(R)]
        L = math.dist(a0, a1)
        if L < 1: continue
        dx, dy = (a1[0] - a0[0]) / L, (a1[1] - a0[1]) / L
        nx, ny = dy, -dx                                        # outward normal (CCW ring)
        t = min(max(p.get("at") or 0, 1.0), L - 1.0)
        x, y = a0[0] + dx * t + nx * .4, a0[1] + dy * t + ny * .4
        out.append((x, y, nx, ny, math.degrees(math.atan2(ny, nx))))
    return out


def _corral(m, x, y, ang, r):
    """a trolley corral: a low metal cage 5 m long, open at the ends"""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    z = ground(x, y)
    L, H = 5.0, 1.05
    for u in (-L / 2, -L / 6, L / 6, L / 2):
        px, py = x + ca * u, y + sa * u
        m.tube("metal", [(px, py, z), (px, py, z + H)], .03, 6, "#8b8d8a")
    for v in (H, H * .55):
        m.tube("metal", [(x - ca * L / 2, y - sa * L / 2, z + v), (x + ca * L / 2, y + sa * L / 2, z + v)], .025, 5, "#9a9c98")
    for s in (-1, 1):                                           # side rails, ends left open
        px, py = x - sa * s * .55, y + ca * s * .55
        m.tube("metal", [(x - ca * L / 2, y - sa * L / 2, z + H), (px, py, z + H)], .025, 5, "#9a9c98")
        m.tube("metal", [(x + ca * L / 2, y + sa * L / 2, z + H), (px, py, z + H)], .025, 5, "#9a9c98")


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    b = None
    for bb in D.in_cell("buildings", cell):
        if (bb.get("tags") or {}).get("shop") == "supermarket": b = bb; break
    if b is None: return
    r = rng(b["id"], "front")
    for (x, y, nx, ny, ang) in _fronts(b):
        if not free.contains(Point(x, y)): continue
        z = ground(x, y)
        tx, ty = -ny, nx                                         # along the facade
        for s in (-1, 1):                                        # a pair of planters with shrubs
            px, py = x + tx * s * 3.4 + nx * .9, y + ty * s * 3.4 + ny * .9
            if not free.contains(Point(px, py)): continue
            kp = kit.info("prop/planter")
            kit.add(m, "prop/planter", 0, pos=(px, py, z + .06), rot=ang)
            kit.add(m, "tree/shrub", 0, pos=(px, py, z + .3), rot=r.uniform(0, 360), scale=r.uniform(.5, .7))
        # a bench and a bin within a few metres of the door, on the apron
        bx, by = x + tx * 5.5 + nx * 1.6, y + ty * 5.5 + ny * 1.6
        if free.contains(Point(bx, by)):
            m.box("concrete", (bx, by, ground(bx, by) + .21), (.42, 1.5, .42), rot=ang, color="#a9a49a")   # plain concrete seat
            m.box("concrete", (bx + tx * .0, by + ty * 0, ground(bx, by) + .45), (.12, 1.5, .06), rot=ang, color="#b3aea3")
    # trolley corrals beside the main (south) entrance
    fr = _fronts(b)
    if fr:
        x, y, nx, ny, ang = min(fr, key=lambda f: f[1])
        cx, cy = x + nx * 5.0 - ny * 6.0, y + ny * 5.0 + nx * 6.0
        if free.contains(Point(cx, cy)):
            _corral(m, cx, cy, ang + 90, r)


def place(cell):
    sf, free = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want)
    def z(x, y):
        return float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "", 0.0)
    out = []
    b = None
    for bb in D.in_cell("buildings", cell):
        if (bb.get("tags") or {}).get("shop") == "supermarket": b = bb; break
    if b is not None:
        for (x, y, nx, ny, ang) in _fronts(b):
            tx, ty = -ny, nx
            for s, kind in ((1, "furniture/bin_steel"), (-1, "furniture/bin_steel")):
                px, py = x + tx * s * 2.2 + nx * 1.3, y + ty * s * 2.2 + ny * 1.3
                if ok(px, py): out.append((kind, px, py, z(px, py), rng(px, py).uniform(0, 360), 1.0))
            px, py = x - tx * 6.0 + nx * 1.4, y - ty * 6.0 + ny * 1.4
            if ok(px, py): out.append(("furniture/bike_rack", px, py, z(px, py), ang, 1.0))
    # young planes along the east grass strip (the mapped trees stop at the corners)
    r = rng(cell, "trees")
    for y in (5830, 5868, 5912, 5952, 5990):
        x = -1604.5
        if ok(x, y, ("grass", "yard", "bare")):
            out.append(("trees/plane", x, y, z(x, y), r.uniform(0, 360), r.uniform(.75, .95)))
    # a few poplars where the strip widens at the south-east corner
    for x, y in ((-1612, 5806), (-1622, 5803)):
        if ok(x, y, ("grass", "yard")):
            out.append(("trees/poplar", x, y, z(x, y), r.uniform(0, 360), r.uniform(.9, 1.1)))
    return out