"""c41_06: BAN institute quarter, Acad. G. Bonchev bl. 8-29.
Place details the generic modules leave empty: the mapped stone memorial
(Любомир Илиев) at the park edge, the three flag poles by the north parking,
benches and bins under the park trees, park lamps."""
import math
from ks import Mesh, D, ground, rng
from ks import roads as R

# ---- colours (muted, sun-faded) ----
GRANITE = "#8e8d86"
GRANITE_D = "#6f6e68"
BRONZE = "#4a4438"
PLINTH = "#a9a49a"
POLE = "#9aa0a2"
FLAG_W, FLAG_G, FLAG_R = "#e8e6df", "#2e7d4f", "#b03a30"

_SF, _BS, _PT = {}, {}, None
def _pt(x, y):
    global _PT
    if _PT is None:
        from shapely.geometry import Point
        _PT = Point
    return _PT(x, y)


def _pts(cell, kind):
    return [p for p in D.points.get(kind, ()) if p.get("cell") == cell]


def _surfaces(cell):
    if cell not in _SF:
        try:
            from ks import surfaces
            _SF[cell] = list((surfaces(cell) or {}).items())
        except Exception:
            _SF[cell] = []
    return _SF[cell]


def _cls(cell, x, y):
    for k, g in _surfaces(cell):
        try:
            if g.contains(_pt(x, y)):
                return k
        except Exception:
            pass
    return None


def _z(cell, x, y):
    """Ground z plus the surface top (pavement sits 13 cm above terrain)."""
    g = ground(x, y)
    c = _cls(cell, x, y)
    if c in ("pavement", "path_paved", "steps"):
        return g + 0.13
    if c in ("grass", "yard", "wood", "flowerbed", "pitch", "playground"):
        return g + 0.06
    if c == "path_unpaved":
        return g + 0.02
    return g


def _blocked(x, y):
    """True inside a building footprint (the mapped points sometimes snap into one)."""
    p = _pt(x, y)
    if "b" not in _BS:
        import shapely
        bx = shapely.box(*D.cells["c41_06"]["bounds"]).buffer(40)
        _BS["b"] = [b.poly() for b in D.buildings if b.poly().intersects(bx)]
    return any(g.buffer(-.3).contains(p) for g in _BS["b"])


def _free(x, y, rad=0.0):
    """A spot out of the traffic lanes and out of buildings, near (x, y)."""
    if R.in_lane(x, y, .3):
        q = R.push_out(x, y, .6)
        if q is None:
            return None
        x, y = q
    if not _blocked(x, y):
        return (x, y)
    for r in (2.0, 4.0, 6.0, 8.0 + rad):
        for k in range(8):
            a = math.radians(k * 45)
            xx, yy = x + math.cos(a) * r, y + math.sin(a) * r
            if not R.in_lane(xx, yy, .3) and not _blocked(xx, yy):
                return (xx, yy)
    return None


# ------------------------------------------------------------------ memorial
def _memorial(m, cell, lod):
    """The mapped memorial (stone, Любомир Илиев) stands at the tip of the ИМИ
    wing in the map; it really is on the grass beside it, so it sits 4 m out."""
    x, y, z = 6580.3, -271.0, ground(6580.3, -271.0)
    if lod >= 2:
        return
    ang = 205.0                                              # stele faces the footway
    m.box("concrete", (x, y, z + .09), (1.7, 1.15, .18), rot=ang, color=PLINTH)
    m.box("stone", (x, y, z + .62), (1.35, .28, .92), rot=ang, color=GRANITE)
    if lod == 0:
        m.box("stone", (x, y, z + 1.12), (1.45, .34, .10), rot=ang, color=GRANITE_D)   # cap
        a = math.radians(ang)
        nx, ny = -math.sin(a), math.cos(a)                      # plaque on the front face
        m.box("metal_dark", (x + nx * .155, y + ny * .155, z + .66), (.95, .03, .62), rot=ang, color=BRONZE)
    # the second mapped point: a small companion stone beside it
    m.box("stone", (x + .95, y - .55, z + .21), (.55, .45, .42), rot=ang + 8, color=GRANITE_D)


# ------------------------------------------------------------------ flag poles
def _flags(m, cell, lod):
    for i, p in enumerate(_pts(cell, "flagpole")):
        x, y = p["x"], p["y"]
        z = ground(x, y)
        h = 9.0
        m.tube("metal", [(x, y, z), (x, y, z + h)], .07, sides=6, color=POLE)
        if lod >= 2:
            continue
        m.revolve("metal", [(.02, 0), (.09, .06), (.10, .16), (.02, .24)], (x, y, z + h), sides=8, color="#c8ccce")
        m.box("concrete", (x, y, z + .10), (.5, .5, .20), color=PLINTH)      # socket
        # Bulgarian tricolour hanging from the top, bands horizontal
        a = math.radians(150 + 25 * i)
        cx, cy = math.cos(a), math.sin(a)
        L = 1.7
        zt = z + h - .35
        for col, zz in ((FLAG_W, zt), (FLAG_G, zt - .45), (FLAG_R, zt - .90)):
            m.quad("fabric",
                   (x + cx * .1, y + cy * .1, zz + .42), (x + cx * L, y + cy * L, zz + .30),
                   (x + cx * L, y + cy * L, zz - .05), (x + cx * .1, y + cy * .1, zz + .05), color=col)


def build(cell, m, lod):
    _memorial(m, cell, lod)
    _flags(m, cell, lod)


# ------------------------------------------------------------------ props
def place(cell):
    r = rng(cell, "details")

    # benches under the park trees (leisure=park area, east of the institutes)
    trees = [p for p in _pts(cell, "tree") if 6545 < p["x"] < 6598 and -360 < p["y"] < -262]
    used = []
    for p in trees:
        if len(used) >= 7:
            break
        x, y = p["x"], p["y"]
        a = math.atan2(-310 - y, 6570 - x) + r.uniform(-.5, .5)   # toward the park centre
        bx, by = x + math.cos(a) * 2.3, y + math.sin(a) * 2.3
        if any(math.dist((bx, by), q) < 6 for q in used):
            continue
        q = _free(bx, by)
        if q is None:
            continue
        used.append(q)
        yield "furniture/bench_iron", q[0], q[1], _z(cell, *q), math.degrees(a), 1.0

    # bins: one at the memorial, one by the north parking, one by the west footway
    for x, y in ((6578.6, -268.6), (6560.5, -232.0), (6480.0, -262.0)):
        q = _free(x, y)
        if q:
            yield "furniture/bin_steel", q[0], q[1], _z(cell, *q), r.uniform(0, 360), 1.0

    # park lamps along the park edges (the mapped light_poles are far apart)
    for x, y, a in ((6566.0, -357.0, 90), (6585.0, -330.0, 0), (6568.0, -280.0, 90), (6552.0, -232.0, 0)):
        q = _free(x, y, 1.2)
        if q:
            yield "lights/lamp_park", q[0], q[1], ground(*q), float(a + r.uniform(-6, 6)), 1.0

    # bike rack by the ИМИ (bl. 8) entrance side
    q = _free(6534.0, -245.0, 1.5)
    if q:
        yield "furniture/bike_rack", q[0], q[1], _z(cell, *q), 90.0, 1.0