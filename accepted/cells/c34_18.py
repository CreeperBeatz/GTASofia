"""c34_18 - Centre / Oborishte SE: the block between бул. Мадрид, Васил Друмев,
Франсис де Пресансе and Мадарски конник.

The generic modules cover roads, the yard mottle and the buildings. What they leave
empty, this file fills, the way the real block looks:
  - worn concrete-slab paths through the two big courtyards (people cut their own
    lines between the stairwell doors, the kindergarten and the street gates);
  - the kindergarten DG 191 yard: low metal-tube fence with a gate, a sand box,
    play equipment, benches and bins;
  - a couple of fenced kitchen-garden plots and clothes lines in the west yard;
  - benches under the trees of the big lawn north-west of the tram stop;
  - bins and an electric cabinet by the old retail/warehouse row north of the boulevard.

Nothing is placed in a traffic lane; heights come from ground(x, y).
"""
import math
import shapely
from shapely.geometry import LineString, box
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c34_18"

# ---- colours (muted, dusty) ------------------------------------------------------
PATH_C = "#b3ada1"          # worn concrete slabs, sun-bleached
SOIL_C = "#8a7458"
SAND_C = "#cdb890"
WOOD_C = "#7d6244"
FENCE_C = "#5d6b60"         # faded green tube fence
FENCE_G = "#6a6f66"         # grey galvanised
CLOTH = ["#c8ccd2", "#b04a3c", "#d8cfa8", "#5a6f8a", "#e0dcd2"]

# the DG 191 yard, mapped
KG_YARD = [(5096.94, 2078.07), (5106.09, 2040.57), (5137.92, 2048.28), (5128.77, 2085.79)]


def _poly(pts):
    return shapely.Polygon(pts)


def _drape_path(m, pts, width, dz=.09, color=PATH_C, cut=None, step=2.0):
    """A worn footpath: buffer the line, clip away buildings / roads / old paving."""
    line = LineString(pts)
    g = line.buffer(width / 2, cap_style="flat")
    g = g.intersection(cell_box(CELL))
    if cut is not None and not cut.is_empty:
        g = g.difference(cut)
    if g.is_empty:
        return
    m.drape("paving", g, dz, step, color)


def _cuts():
    """Everything a worn path must not run over: buildings, carriageway, tram, pavement."""
    S = surfaces(CELL)
    parts = []
    for k in ("building", "carriageway", "tram_bed", "pavement", "parking"):
        g = S.get(k)
        if g is not None and not g.is_empty:
            parts.append(g)
    return shapely.union_all(parts)


def _fence(m, pts, closed=True, gate=None, color=FENCE_C, h=1.15, rails=(.45, .85), post_every=2.4):
    """Low metal-tube fence: round posts, 2 horizontal rails, optional gate gap.
    gate = fraction 0..1 along the (closed) loop where a 2.6 m opening is left."""
    loop = list(pts)
    if closed:
        loop.append(loop[0])
    line = LineString(loop)
    L = line.length
    n = max(2, round(L / post_every))
    posts = [line.interpolate(i * L / n) for i in range(n)]
    z = [ground(p.x, p.y) for p in posts]
    gate_lo, gate_hi = None, None
    if gate is not None:
        d = gate * L
        gate_lo, gate_hi = d - 1.3, d + 1.3
    for i in range(n):
        d0 = i * L / n
        if gate_lo is not None and gate_lo < d0 < gate_hi:
            continue
        p, zz = posts[i], z[i]
        m.tube("metal", [(p.x, p.y, zz), (p.x, p.y, zz + h)], .03, 5, color)
    for i in range(n):
        d0, d1 = i * L / n, (i + 1) * L / n
        if gate_lo is not None and (d0 < gate_hi and d1 > gate_lo):
            continue
        p0, p1, z0, z1 = posts[i], posts[(i + 1) % n], z[i], z[(i + 1) % n]
        for rh in rails:
            m.tube("metal", [(p0.x, p0.y, z0 + rh), (p1.x, p1.y, z1 + rh)], .021, 4, color)
    if gate is not None:                       # gate posts a bit thicker
        for sgn in (-1, 1):
            p = line.interpolate(gate * L + sgn * 1.3)
            zz = ground(p.x, p.y)
            m.tube("metal", [(p.x, p.y, zz), (p.x, p.y, zz + h + .15)], .04, 5, color)


def _clothesline(m, a, b, n_cloth=2):
    """Two poles and a wire between them, a couple of sheets hanging."""
    ax, ay = a; bx, by = b
    az, bz = ground(ax, ay), ground(bx, by)
    for (x, y, zz) in ((ax, ay, az), (bx, by, bz)):
        m.tube("metal", [(x, y, zz), (x, y, zz + 2.3)], .04, 5, "#767b72")
    m.tube("metal", [(ax, ay, az + 2.25), (bx, by, bz + 2.25)], .012, 4, "#3e4245")
    r = rng(CELL, "line", round(ax), round(ay))
    L = math.dist(a, b)
    for k in range(n_cloth):
        t = (k + 1) / (n_cloth + 1) + r.uniform(-.08, .08)
        x = ax + (bx - ax) * t; y = ay + (by - ay) * t
        zz = az + (bz - az) * t + 2.2
        w = r.uniform(.7, 1.1); h = r.uniform(.8, 1.2)
        dx, dy = (bx - ax) / L, (by - ay) / L
        c = r.choice(CLOTH)
        m.quad("fabric", (x - dy * w / 2, y + dx * w / 2, zz), (x + dy * w / 2, y - dx * w / 2, zz),
               (x + dy * w / 2, y - dx * w / 2, zz - h), (x - dy * w / 2, y + dx * w / 2, zz - h), c)


def _garden_plot(m, x0, y0, x1, y1):
    """A resident's fenced plot: low wire fence, tilled soil inside."""
    loop = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    _fence(m, loop, color=FENCE_G, h=1.0, rails=(.35, .7, 1.0), post_every=2.0)
    g = _poly(loop)
    m.drape("soil", g, .12, 2.0, SOIL_C)


def build(cell, m, lod):
    if lod >= 1:
        return                                    # far view: nothing extra needed
    cut = _cuts()

    # ---- worn paths through the west courtyard (between the Pressense and Madrid rows)
    _drape_path(m, [(5006, 2026), (5028, 2031), (5050, 2029), (5070, 2027), (5086, 2031)], 1.6, cut=cut)
    _drape_path(m, [(5030, 2030), (5034, 2050), (5038, 2068), (5044, 2084)], 1.5, cut=cut)
    _drape_path(m, [(5020, 2032), (5026, 2048), (5032, 2062), (5036, 2076)], 1.3, cut=cut)

    # ---- east courtyard: link the service path to the kindergarten gate and the doors
    _drape_path(m, [(5143, 2060), (5138, 2056)], 1.6, cut=cut)
    _drape_path(m, [(5148, 2080), (5140, 2092), (5132, 2100)], 1.4, cut=cut)

    # ---- north yard: from the footway to the parking
    _drape_path(m, [(5128, 2152), (5136, 2160), (5142, 2170)], 1.5, cut=cut)

    # ---- kindergarten DG 191: fence, sand box, beds
    _fence(m, KG_YARD, gate=.55, color=FENCE_C)
    sand = box(5123.5, 2054.0, 5128.0, 2058.5)
    m.drape("sand", sand, .10, 1.0, SAND_C)
    for (px, py, w, d) in ((5125.75, 2053.85, 4.8, .3), (5125.75, 2058.65, 4.8, .3),
                           (5123.35, 2056.25, .3, 4.8), (5128.15, 2056.25, .3, 4.8)):
        zz = ground(px, py)
        m.box("wood", (px, py, zz + .12), (w, d, .24), color=WOOD_C)
    m.drape("soil", box(5117.0, 2044.9, 5122.0, 2046.1), .16, 1.0, SOIL_C)
    m.drape("soil", box(5129.4, 2065.5, 5130.6, 2069.5), .16, 1.0, SOIL_C)

    # ---- west yard life: two fenced plots, two clothes lines
    _garden_plot(m, 5016, 2070, 5026, 2079)
    _garden_plot(m, 5062, 2036, 5072, 2045)
    _clothesline(m, (5034, 2048), (5044, 2047), 2)
    _clothesline(m, (5028, 2060), (5038, 2059), 3)

    # ---- a small paved landing by the kindergarten gate and the church path end
    m.drape("paving", box(5133.5, 2052.5, 5139.0, 2057.5), .09, 2.0, PATH_C)
    m.drape("paving", box(5041.0, 2071.0, 5047.0, 2076.0), .09, 2.0, PATH_C)


def place(cell):
    r = rng(CELL, "place")

    def ok(x, y):
        return not R.in_lane(x, y, .3)

    def z(x, y, extra=.05):
        q = (x, y)
        if not ok(x, y):
            q = R.push_out(x, y, .6)
            if q is None:
                return None
        return ground(*q) + extra

    def put(name, x, y, rot=0.0, sc=1.0, extra=.05):
        q = (x, y)
        if not ok(x, y):
            q = R.push_out(x, y, .6)
            if q is None or math.dist(q, (x, y)) > 4:
                return
        zz = ground(*q) + extra
        yield name, q[0], q[1], zz, rot + r.uniform(-3, 3), sc

    # benches under the trees of the big lawn by the tram stop (north-west)
    yield from put("furniture/bench_iron", 5021.5, 2157.0, rot=95)
    yield from put("furniture/bench_iron", 5049.0, 2167.0, rot=85)
    # two benches by the church path landing
    yield from put("furniture/bench", 5042.5, 2072.5, rot=170)
    yield from put("furniture/bench", 5045.5, 2074.5, rot=150)
    # kindergarten yard: play equipment, bench for the supervisors, bins
    yield from put("furniture/slide", 5125.0, 2062.5, rot=200)
    yield from put("furniture/swing", 5118.0, 2063.0, rot=20)
    yield from put("furniture/climbing_frame", 5128.5, 2066.5, rot=110)
    yield from put("furniture/bench", 5117.5, 2057.5, rot=60)
    yield from put("furniture/bin_steel", 5134.5, 2050.5)
    yield from put("furniture/container_green", 5144.0, 2076.0, rot=90, extra=.02)
    # east courtyard bins by the service path
    yield from put("furniture/bin_steel", 5139.5, 2057.0)
    yield from put("furniture/container", 5149.5, 2087.0, rot=0, extra=.02)
    # electric cabinet and bins by the old retail row north of the boulevard
    yield from put("furniture/cabinet", 5105.0, 2149.5, rot=180, extra=.02)
    yield from put("furniture/bin_steel", 5112.5, 2147.0)
    yield from put("furniture/cabinet_s", 5121.0, 2156.0, rot=0, extra=.02)
    # parking by Мадарски конник: a bin at the entrance
    yield from put("furniture/bin_steel", 5143.5, 2168.0)