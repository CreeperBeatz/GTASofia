"""c-13_08, Gorna banja north-east: a garden suburb of small houses, not a district.

What the shared modules leave empty here:
  * the front gardens of the houses that face the street: low post-and-rail fences with a
    gate, a flower bed along it and a worn soil path from the gate to the door;
  * the green pocket between the Don and Lotos lanes: the mapped dirt footpath ends in
    nothing, so it gets benches under the old trees, a picnic table, flower beds and
    bollards where cars try to cut across;
  * the kindergarten yard: fenced with a low rail fence, sandbox, slide and swing;
  * the two garage rows: concrete aprons in front of the shutter doors;
  * the bakery on Kamennitsa: a terrace of two tables on the pavement;
  * the parcel-locker shed by the south entrance: two Speedy cabinets and a concrete pad;
  * a clothes line in the side yards, two vegetable patches behind the houses.
All heights from ground(x, y); nothing in a traffic lane or inside a building.
"""
import math
from shapely.geometry import Point, LineString, Polygon

from ks import D, Wall, ground, surfaces, rng
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "steps": .13, "path_unpaved": .02,
       "grass": .06, "yard": .06, "carriageway": 0.0, "building": 0.0}
_ORDER = ("building", "carriageway", "pavement", "path_paved", "path_unpaved", "steps", "grass", "yard")
_SC = {}

FLOWS = ["#9c4a42", "#b08a3a", "#9c5a72", "#a86a42", "#7a5a8a"]      # geraniums, marigolds, phlox, sun-faded
CLOTH = ["#d8d4c6", "#8fa3b0", "#c9c2b2", "#b0564a"]                 # sheets on the line
RAIL = "#4c545a"                                                     # weathered metal rail
SOIL = "#7a5a3d"                                                     # raised-bed soil, lighter than raw earth
POST = "#b0aca0"                                                     # sun-grey concrete posts
WOOD = "#8a6f4d"


def _sur(cell):
    if cell not in _SC:
        _SC[cell] = surfaces(cell)
    return _SC[cell]


def _cls(cell, x, y):
    S = _sur(cell)
    p = Point(x, y)
    for k in _ORDER:
        g = S.get(k)
        if g is not None and g.contains(p):
            return k
    return "yard"


def _z(cell, x, y):
    return ground(x, y) + _DZ.get(_cls(cell, x, y), .06)


def _free(cell, x, y, pad=.3):
    """A person or a small object may stand here: out of the lane, off the carriageway."""
    if R.in_lane(x, y, pad):
        return False
    return _cls(cell, x, y) not in ("building", "carriageway")


def _spot(cell, x, y, pad=.3):
    """Push a point out of a lane if it landed in one, else None."""
    if _free(cell, x, y, pad):
        return x, y
    q = R.push_out(x, y, .6)
    if q and _free(cell, q[0], q[1], pad):
        return q[0], q[1]
    return None


# ---------------------------------------------------------------- small builders
def _fence(m, cell, p0, p1, gate=.5, gw=1.6, h=.95, rails=(.42, .74), every=2.4):
    """Post-and-rail fence with a gate gap at fraction `gate` of the run."""
    L = math.dist(p0, p1)
    if L < 2.0:
        return
    ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
    a, b = gate - gw / 2 / L, gate + gw / 2 / L          # gate gap as fractions
    nseg = max(1, round(L / every))
    for i in range(nseg + 1):
        t = i / nseg
        if a < t < b:
            continue
        x, y = p0[0] + ux * L * t, p0[1] + uy * L * t
        if not _free(cell, x, y, .25):
            continue
        z = ground(x, y)
        m.box("concrete", (x, y, z + h / 2), (.08, .08, h), 0, POST, bottom=False)
    for t0, t1 in ((0.0, a), (b, 1.0)):
        if t1 - t0 < .12:
            continue
        x0, y0 = p0[0] + ux * L * t0, p0[1] + uy * L * t0
        x1, y1 = p0[0] + ux * L * t1, p0[1] + uy * L * t1
        if not (_free(cell, x0, y0, .25) and _free(cell, x1, y1, .25)):
            continue
        z0, z1 = ground(x0, y0), ground(x1, y1)
        ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
        ln = math.dist((x0, y0), (x1, y1))
        for v in rails:
            m.box("metal_dark", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 + v), (ln, .05, .06), ang, RAIL, bottom=False)


def _bed(m, cell, p0, p1, w=.8, nf=9, off=0.0, raise_=False):
    """Flower bed: a strip of soil along p0..p1 with clumps of flowers on green bases.
    raise_=True makes it a kerbed planter, for ground where the soil drape would sink."""
    L = math.dist(p0, p1)
    if L < 1.5:
        return
    ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
    nx, ny = uy, -ux                                     # to the right of the run
    r = rng(p0[0], p0[1], "bed")
    q = [(p0[0] + nx * off, p0[1] + ny * off), (p1[0] + nx * off, p1[1] + ny * off),
         (p1[0] + nx * (off + w), p1[1] + ny * (off + w)), (p0[0] + nx * (off + w), p0[1] + ny * (off + w))]
    if raise_:
        gz = [ground(px, py) for px, py in q]
        zt = max(gz) + .14
        m.prism("concrete", q, min(gz) - .1, zt, color="#a8a49a", top_mat="soil", top_color=SOIL)
        zf = zt
    else:
        m.drape("soil", Polygon(q), .10, 2.0, SOIL)
        zf = None
    for i in range(nf):
        t = r.uniform(.05, .95)
        x = p0[0] + ux * L * t + nx * (off + w * r.uniform(.25, .75))
        y = p0[1] + uy * L * t + ny * (off + w * r.uniform(.25, .75))
        if not _free(cell, x, y, .2):
            continue
        z = zf if zf is not None else ground(x, y) + .10
        s = r.uniform(.20, .30)                          # the green clump
        m.tri("leaf", [(x - s, y - s, z), (x + s, y + s, z), (x, y, z + s * 1.0)], color="#4a6b3a")
        m.tri("leaf", [(x + s, y - s, z), (x - s, y + s, z), (x, y, z + s * 1.0)], color="#557a42")
        c = r.choice(FLOWS)
        s2 = s * .45                                     # the flowers on top of it
        m.tri("leaf", [(x - s2, y - s2, z + s * .7), (x + s2, y + s2, z + s * .7), (x, y, z + s * 1.6)], color=c)
        m.tri("leaf", [(x + s2, y - s2, z + s * .7), (x - s2, y + s2, z + s * .7), (x, y, z + s * 1.6)], color=c)


def _path(m, cell, pts, w=1.0, dz=.075, mat="soil"):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    m.drape(mat, g, dz, 2.0)


def _pad(m, cell, cx, cy, ln, wd, ang, mat="concrete", h=.13, color=None):
    ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    nx, ny = uy, -ux
    ring = [(cx - ux * ln / 2 - nx * wd / 2, cy - uy * ln / 2 - ny * wd / 2),
            (cx + ux * ln / 2 - nx * wd / 2, cy + uy * ln / 2 - ny * wd / 2),
            (cx + ux * ln / 2 + nx * wd / 2, cy + uy * ln / 2 + ny * wd / 2),
            (cx - ux * ln / 2 + nx * wd / 2, cy - uy * ln / 2 + ny * wd / 2)]
    gz = [ground(x, y) for x, y in ring]                   # the ground here falls 2-3 m over a plot
    m.prism(mat, ring, min(gz) - .12, max(gz) + h, color=color)


def _line(m, cell, x, y, ang, L=6.0, cloths=3):
    """Clothes line: two steel poles, one wire, a few sheets."""
    ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    ends = []
    for s in (-.5, .5):
        px, py = x + ux * L * s, y + uy * L * s
        if not _free(cell, px, py, .25):
            return
        z = ground(px, py)
        m.box("metal_dark", (px, py, z + .95), (.07, .07, 1.9), 0, RAIL, bottom=False)
        ends.append((px, py, z + 1.85))
    m.tube("metal_dark", [ends[0], ends[1]], .012, 4, RAIL)
    r = rng(x, y, "line")
    for i in range(cloths):
        t = .16 + .28 * i + r.uniform(-.04, .04)
        pt = lambda f: (ends[0][0] + (ends[1][0] - ends[0][0]) * f, ends[0][1] + (ends[1][1] - ends[0][1]) * f)
        a, mid, b = pt(t), pt(t + .075), pt(t + .15)
        hgt = r.uniform(.9, 1.3)
        col = r.choice(CLOTH)
        za, zm = ends[0][2] - .02, ends[0][2] - .07            # the wire sags a little between the sheets
        m.quad("fabric", (a[0], a[1], za), (mid[0], mid[1], zm), (mid[0], mid[1], zm - hgt), (a[0], a[1], za - hgt), color=col)
        m.quad("fabric", (mid[0], mid[1], zm), (b[0], b[1], za), (b[0], b[1], za - hgt), (mid[0], mid[1], zm - hgt), color=col)


def _apron_door(m, cell, b, i, ln=6.0, wd=4.0, mat="concrete"):
    """Concrete apron in front of the door face of a garage."""
    ring = b["ring"]
    e = b["edges"][i]
    p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    cx, cy = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    n = e["normal"]
    cx, cy = cx + n[0] * (wd / 2 + .2), cy + n[1] * (wd / 2 + .2)
    if not _free(cell, cx, cy, .2):
        return
    _pad(m, cell, cx, cy, ln, wd, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), mat)


# ---------------------------------------------------------------- the cell
def build(cell, m, lod):
    if lod > 0:
        return

    # ---- front gardens: fence + flower bed + worn path to the door
    for bid, ei in [("w176052536", 2), ("w175071316", 0), ("w210709419", 2), ("w176052628", 1),
                    ("w176052580", 1), ("w442130134", 1), ("w176052543", 4)]:
        b = D.by_id[bid]
        ring = b["ring"]
        p, q = ring[ei], ring[(ei + 1) % len(ring)]
        L = math.dist(p, q)
        if L < 6:
            continue
        ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = uy, -ux                                  # outward (ring is counter-clockwise)
        n = b["edges"][ei]["normal"]
        if n[0] * nx + n[1] * ny < 0:
            nx, ny = -nx, -ny
        f0 = (p[0] + nx * 3.0, p[1] + ny * 3.0)
        f1 = (q[0] + nx * 3.0, q[1] + ny * 3.0)
        if not (_free(cell, *f0, .2) and _free(cell, *f1, .2)):
            continue
        _fence(m, cell, f0, f1, gate=.5, gw=1.5)
        _bed(m, cell, (f0[0] + nx * .1, f0[1] + ny * .1), (f1[0] + nx * .1, f1[1] + ny * .1), w=.7, nf=11)
        g = ((f0[0] + f1[0]) / 2, (f0[1] + f1[1]) / 2)
        w = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        _path(m, cell, [g, (g[0] + (w[0] - g[0]) * .5 + nx * .3, g[1] + (w[1] - g[1]) * .5 + ny * .3),
                        (w[0] + nx * .2, w[1] + ny * .2)], w=1.0)

    # ---- the green pocket: dirt path on, benches under the trees, table, beds
    _path(m, cell, [(-4280.5, 108.4), (-4272.0, 106.0), (-4264.0, 108.0), (-4260.2, 110.5)], w=1.2)
    _path(m, cell, [(-4291.9, 110.0), (-4284.0, 107.5), (-4276.0, 106.5)], w=1.0)
    _bed(m, cell, (-4277.0, 109.6), (-4272.0, 108.2), w=.9, nf=14, raise_=True)
    _bed(m, cell, (-4288.0, 106.0), (-4283.0, 105.0), w=.9, nf=14, raise_=True)
    _bed(m, cell, (-4268.0, 111.5), (-4263.0, 112.5), w=.9, nf=11, raise_=True)

    # ---- vegetable patches behind two houses: raised beds, so the soil never sinks under the grass
    for x, y, ang in [(-4360.0, 84.0, 20), (-4310.0, 126.0, 70)]:
        ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        nx, ny = uy, -ux
        ring = [(x - ux * 3 - nx * 1.2, y - uy * 3 - ny * 1.2), (x + ux * 3 - nx * 1.2, y + uy * 3 - ny * 1.2),
                (x + ux * 3 + nx * 1.2, y + uy * 3 + ny * 1.2), (x - ux * 3 + nx * 1.2, y - uy * 3 + ny * 1.2)]
        if not all(_free(cell, px, py, .3) for px, py in ring):
            continue
        gz = [ground(px, py) for px, py in ring]
        zt = max(gz) + .18                                 # a raised earth bed, never sinking into a dome
        m.prism("soil", ring, min(gz) - .1, zt, color=SOIL, top_color=SOIL)
        for k in range(4):                                 # four rows of earth on the flat top
            o = -0.9 + k * .6
            m.box("soil", (x + nx * o, y + ny * o, zt + .05), (5.6, .28, .1), ang, SOIL, bottom=False)

    # ---- kindergarten yard: rail fence, sandbox, apron
    kf = [(-4224.5, 186.5), (-4222.5, 182.5), (-4216.0, 181.5), (-4206.5, 182.0), (-4204.0, 185.0)]
    for i in range(len(kf) - 1):
        _fence(m, cell, kf[i], kf[i + 1], gate=.5, gw=1.4, h=1.1, rails=(.5, .85, 1.15))
    _path(m, cell, [(-4214.5, 182.0), (-4213.5, 185.0), (-4212.5, 187.5)], w=1.2, dz=.13, mat="paving")
    sx, sy = -4209.5, 184.0
    if _free(cell, sx, sy, .3):
        z = ground(sx, sy)
        m.prism("wood", [(sx - 1.1, sy - 1.1, 0), (sx + 1.1, sy - 1.1, 0), (sx + 1.1, sy + 1.1, 0), (sx - 1.1, sy + 1.1, 0)],
                z + .02, z + .4, holes=[[(sx - .85, sy - .85), (sx + .85, sy - .85), (sx + .85, sy + .85), (sx - .85, sy + .85)]], color=WOOD)
        m.polygon("sand", [(sx - .85, sy - .85), (sx + .85, sy - .85), (sx + .85, sy + .85), (sx - .85, sy + .85)], z=z + .3)

    # ---- garage aprons in front of the shutter doors
    _apron_door(m, cell, D.by_id["w442130140"], 2, ln=6.5, wd=4.0)
    _apron_door(m, cell, D.by_id["w442130115"], 1, ln=7.5, wd=4.0)

    # ---- bakery terrace on Kamennitsa
    b = D.by_id["w442130114"]
    p, q = b["ring"][1], b["ring"][2]
    cx, cy = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    n = b["edges"][1]["normal"]
    tx, ty = cx + n[0] * 2.6, cy + n[1] * 2.6
    if _free(cell, tx, ty, .2):
        _pad(m, cell, tx, ty, 8.0, 3.0, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), "paving")

    # ---- parcel lockers on the shed by the south entrance
    b = D.by_id["w1539183535"]
    ring = b["ring"]
    for e in b["edges"]:
        if e["i"] not in (0, 2):
            continue
        p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        L = math.dist(p, q)
        t = (2.48 if e["i"] == 0 else 3.67) / L
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        nx, ny = e["normal"]
        x, y = x + nx * .28, y + ny * .28
        if not _free(cell, x, y, .2):
            continue
        ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        z = ground(x, y)
        m.box("metal", (x, y, z + .95), (.85, .5, 1.9), ang, "#4a6f8a", bottom=False)
        w = Wall((x - math.cos(math.radians(ang)) * .43 - nx * .26, y - math.sin(math.radians(ang)) * .43 - ny * .26),
                 (x + math.cos(math.radians(ang)) * .43 - nx * .26, y + math.sin(math.radians(ang)) * .43 - ny * .26), z, z + 2)
        m.panel("metal_dark", w, 0, .2, .8, 1.5, 0, "#3c5c72")
        _pad(m, cell, x + nx * .8, y + ny * .8, 1.6, 1.2, ang, "concrete", .12)

    # ---- clothes lines in the side yards of the older houses, parallel to the wall
    for bid, ei in [("w176052536", 0), ("w442130147", 4), ("w176052600", 3), ("w442130120", 3)]:
        b = D.by_id[bid]
        ring = b["ring"]
        p, q = ring[ei], ring[(ei + 1) % len(ring)]
        L = math.dist(p, q)
        if L < 6:
            continue
        nx, ny = b["edges"][ei]["normal"]
        a = (p[0] + (q[0] - p[0]) * .15 + nx * 2.2, p[1] + (q[1] - p[1]) * .15 + ny * 2.2)
        bpt = (p[0] + (q[0] - p[0]) * .85 + nx * 2.2, p[1] + (q[1] - p[1]) * .85 + ny * 2.2)
        _line(m, cell, (a[0] + bpt[0]) / 2, (a[1] + bpt[1]) / 2,
              math.degrees(math.atan2(bpt[1] - a[1], bpt[0] - a[0])), L=math.dist(a, bpt))


def place(cell):
    out = []

    def put(name, x, y, rot=0.0, sc=1.0, pad=.3):
        s = _spot(cell, x, y, pad)
        if not s:
            return
        out.append((name, s[0], s[1], _z(cell, s[0], s[1]), rot, sc))

    # benches under the old trees of the green pocket, facing the footpath
    put("furniture/bench", -4279.4, 107.3, rot=15.0)
    put("furniture/bench", -4290.6, 108.9, rot=8.0)
    put("furniture/bench_flat", -4266.0, 112.6, rot=200.0)
    put("furniture/picnic_table", -4271.0, 103.6, rot=30.0)
    # bus stop on Lotos: an iron bench and a bin on the pavement
    put("furniture/bench_iron", -4216.4, 154.6, rot=105.0)
    put("furniture/bin_steel", -4217.6, 156.6, rot=0.0)
    # kindergarten yard
    put("furniture/slide", -4211.0, 183.4, rot=160.0)
    put("furniture/swing", -4207.4, 184.4, rot=180.0)
    put("furniture/bench", -4216.0, 184.0, rot=90.0)
    # bollards where cars try to cut across the pocket
    for x, y in [(-4253.5, 99.5), (-4267.5, 121.5), (-4286.5, 120.5), (-4295.5, 88.5), (-4258.0, 118.0)]:
        put("furniture/bollard", x, y)
    # bakery terrace
    b = D.by_id["w442130114"]
    p, q = b["ring"][1], b["ring"][2]
    cx, cy = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    n = b["edges"][1]["normal"]
    put("furniture/picnic_table", cx + n[0] * 2.4 - 1.6, cy + n[1] * 2.4 - .3, rot=10.0)
    put("furniture/picnic_table", cx + n[0] * 2.4 + 1.6, cy + n[1] * 2.4 + .3, rot=190.0)
    return out