"""c48_18: the commercial and light-industrial belt of Hristo Botev NW along the
Iztochna tangenta: the SIXT office block, the big warehouse, transportation sheds and
the car wash on the north side of the tangent. Paved worn yards, kerb bollards along
the tangenta frontage, tyre stacks, drums and pallets by the sheds, a dirt trod along
the east side of the warehouse, a few parked cars.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import ground, rng
from ks import roads as R
from ks.data import D

YARD_DZ = .115         # paved yard above the terrain aprons (.08) - 3.5 cm clear
PATH_DZ = .10
YARD_COL = "#8a877f"   # worn concrete, a shade below the fresh apron grey
DRUMC = ["#7c5a40", "#5f6a6e", "#6e7d84", "#8a6a4a"]


def _roads(cell):
    bx = sbox(*D.cells[cell]["bounds"])
    out = []
    for r in D.roads:
        if len(r.get("pts") or []) < 2 or r.get("tunnel"): continue
        l = LineString([p[:2] for p in r["pts"]])
        if l.intersects(bx):
            seg = l.intersection(bx)
            if seg.length > 2: out.append((seg, r))
    return out


def _bpolys(cell):
    out = []
    for b in D.in_cell("buildings", cell):
        out.append((b, Polygon(b["ring"])))
    return out


def _clutter(m, x, y, r):
    """Tyre stack, drum(s), a pallet or two: the clutter of a working yard."""
    z = ground(x, y)
    a = r.uniform(0, math.pi)
    kind = r.random()
    if kind < .45:
        n = 2 + r.randint(0, 3)
        for i in range(n):
            m.tube("metal_dark", [[x, y, z + .13 + i * .14], [x, y, z + .25 + i * .14]],
                   .34 - i * .015, 10, "#33322f")
    elif kind < .8:
        for i in range(1 + r.randint(0, 1)):
            m.tube("metal_dark", [[x + i * .65, y + r.uniform(-.2, .2), z],
                                  [x + i * .65, y + r.uniform(-.2, .2), z + .88]], .29, 8, r.choice(DRUMC))
    else:
        for i in range(2 + r.randint(0, 2)):
            m.box("wood", (x + r.uniform(-.1, .1), y + r.uniform(-.1, .1), z + .19 + i * .13),
                  (1.2, .8, .1), r.uniform(0, 180), r.choice(["#9c8a70", "#8a7a68"]))


def build(cell, m, lod):
    if lod: return                                       # far away: the ground modules carry it
    r = rng(cell, "details")
    bx = D.cells[cell]["bounds"]
    inner = sbox(bx[0] + 1.5, bx[1] + 1.5, bx[2] - 1.5, bx[3] - 1.5)
    roads = _roads(cell)
    blds = _bpolys(cell)
    bu = unary_union([p for _, p in blds])
    lanes = unary_union([l.buffer((rd.get("width") or 6) / 2 + 1.1, cap_style=2) for l, rd in roads])
    lanes_ok = lambda x, y: not R.in_lane(x, y, margin=.6)

    def free(x, y, mb=1.4):
        if not inner.contains(Point(x, y)): return False
        if shapely.distance(Point(x, y), bu) < mb: return False
        if not lanes_ok(x, y): return False
        return True

    # ---- dirt trods first: along the east side of the warehouse, and from the two
    # village houses down to the south service road; they stay visible as worn soil
    trod = LineString([(7856, 2058), (7861.5, 2110), (7857, 2163)]).buffer(1.7, cap_style=1)
    trod = trod.intersection(inner).difference(lanes).difference(bu.buffer(.4))
    trod2 = LineString([(7822, 2030), (7822.5, 2018.5)]).buffer(1.1, cap_style=2)
    trod2 = trod2.intersection(inner).difference(lanes).difference(bu.buffer(.3))
    wash = sbox(7807.5, 2160.5, 7813.5, 2166.5)          # worn entrance patch at the car wash
    wash = wash.intersection(inner).difference(lanes).difference(bu.buffer(.3))
    for g in (trod, trod2, wash):
        if not g.is_empty:
            m.drape("soil", g, PATH_DZ, 2.0, "#9c8a6e")

    # ---- paved working yards around the commercial buildings, cut back from the roads
    COMM = ("w166204640", "w166204654", "w391991982", "m2783422163", "m2783922162",
            "w166204214", "w391991687")
    yard = None
    for b, p in blds:
        if b["id"] not in COMM: continue
        g = p.buffer(9.0 if b["id"] in ("w166204640", "w166204654") else 6.5)
        yard = g if yard is None else yard.union(g)
    if yard is not None:
        yard = yard.intersection(inner).difference(lanes)
        yard = yard.difference(unary_union([t for t in (trod, trod2, wash) if not t.is_empty]))
        if not yard.is_empty:
            m.drape("concrete", yard, YARD_DZ, 3.0, YARD_COL)

    # ---- kerb bollards along the tangenta frontage (south-east side, between road and shops)
    for l, rd in roads:
        if rd["kind"] != "tertiary": continue
        u = np.asarray(l.coords[-1]) - np.asarray(l.coords[0])
        u /= np.linalg.norm(u)
        n = np.array([u[1], -u[0]])                       # south-east normal
        off = (rd.get("width") or 6.8) / 2 + 1.3
        s = 2.0
        while s < l.length - 2:
            p = np.asarray(l.interpolate(s).coords[0]) + n * off
            if inner.contains(Point(*p)) and not R.in_lane(p[0], p[1], margin=.25) \
               and shapely.distance(Point(*p), bu) > .45:
                z = ground(p[0], p[1])
                m.tube("metal", [[p[0], p[1], z + YARD_DZ], [p[0], p[1], z + .92]], .055, 6, "#7d8083")
                m.tube("metal", [[p[0], p[1], z + .78], [p[0], p[1], z + .86]], .062, 6, "#b8bcc0")
            s += 2.8

    # ---- tyre stacks, drums and pallets around the sheds, warehouse and garages
    for b, p in blds:
        if b.get("kind") != "utility" or r.random() < .3: continue
        c = np.array(b["centre"], float)
        for k in range(6):
            a = r.uniform(0, 2 * math.pi)
            q = c + np.array([math.cos(a), math.sin(a)]) * (math.sqrt(p.area / math.pi) + 2.5 + r.uniform(0, 3.5))
            if free(q[0], q[1], mb=1.8) and not R.in_lane(q[0], q[1], margin=.4):
                _clutter(m, q[0], q[1], r)
                if r.random() < .4:
                    _clutter(m, q[0] + r.uniform(-2, 2), q[1] + r.uniform(-2, 2), r)
                break

    # ---- a couple of crates and tyres by the car wash entrance (north of the tangent)
    if free(7811.0, 2163.0, mb=1.6):
        _clutter(m, 7812.2, 2164.8, r)


def place(cell):
    # cars pulled up along the tangenta frontage, parallel to the kerb
    yield "vehicles/hatch", 7810.0, 2128.0, ground(7810.0, 2128.0) + .12, 61.6, 1.0
    yield "vehicles/wagon", 7816.0, 2139.0, ground(7816.0, 2139.0) + .12, 61.6, 1.0
    yield "vehicles/saloon", 7822.0, 2150.0, ground(7822.0, 2150.0) + .12, 241.6, 1.0
    # one waiting for the wash, on the north side of the tangent
    yield "vehicles/compact", 7808.0, 2164.0, ground(7808.0, 2164.0) + .12, 61.6, 1.0
    # a van on the trod by the warehouse loading side
    yield "vehicles/ducato", 7857.5, 2076.0, ground(7857.5, 2076.0) + .12, 152.0, 1.0