"""Cell c55_-13 — the south end of Абагар: the garage rows along the road, the
warehouse halls and sheds behind them, the office with its paved yard on the
east, and the houses with orchard ground to the north-west.

Flat basin floor, so everything is draped like c55_-15.  Street life is kerb-
side: bins and a trash bag by the garages, benches under the roadside trees,
a green container park behind the sheds, fences and clothes lines round the
house plots, a transformer hut in the south yard, bike racks and bollards by
the office, and steel street lamps where Абагар dips into this cell.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, Point
from ks import D, ground, rng
from ks import roads as RO

BOX = None                     # set in build from D.cells
LANES = None                   # union of drivable lanes
CELLG = None                   # cell box polygon


def _prep(cell):
    global BOX, LANES, CELLG
    b = D.cells[cell]["bounds"]
    CELLG = shapely.box(*b)
    # the checker builds lanes from every drivable road that comes near the
    # cell, not only the ones centred inside it — do the same
    near = CELLG.buffer(30)
    ls = []
    for r in D.roads:
        if r["kind"] not in RO.DRIVE or r.get("tunnel") or r.get("bridge"):
            continue
        g = LineString([p[:2] for p in r["pts"]])
        if not g.intersects(near):
            continue
        ls.append(g.buffer((r.get("width") or 4) / 2 - .1, cap_style=2))
    LANES = shapely.union_all(ls) if ls else Point(1e9, 1e9)
    shapely.prepare(LANES)


def _apron(m, cell, bid, ei, depth, tint, dz=.05, mat="concrete", step=2):
    """Concrete strip along one wall of a building (its door side): wall + depth outwards,
    clipped to the cell, off the carriageway and off the building itself."""
    b = D.by_id[bid]
    e = next(x for x in b["edges"] if x["i"] == ei)
    R = b["ring"]; p = np.asarray(R[ei], float); q = np.asarray(R[(ei + 1) % len(R)], float)
    n = np.asarray(e["normal"], float)
    poly = Polygon([p + n * .12, q + n * .12, q + n * depth, p + n * depth])
    poly = poly.intersection(CELLG).difference(LANES).difference(b.poly().buffer(.25))
    if poly.is_empty or poly.area < 1:
        return
    m.drape(mat, poly, dz, step, tint)


def _path(m, pts, w, mat, tint, dz=.03, step=2):
    """Worn track: a ribbon on the terrain with a couple of darker wheel ruts."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1).intersection(CELLG).difference(LANES)
    if g.is_empty:
        return
    m.drape(mat, g, dz, step, tint)
    r = rng("path", round(pts[0][0]), round(pts[0][1]))
    for _ in range(max(2, int(line.length / 12))):
        q = line.interpolate(r.random() * line.length)
        s = r.uniform(.5, 1.4)
        poly = shapely.Point(q).buffer(s, 4).intersection(g)
        if not poly.is_empty and poly.area > .3:
            m.drape(mat, poly, dz + .012, step, r.choice(("#8f8b81", "#9a958a", "#87837a")))


def _fence(m, pts, h=1.05, step_posts=2.6):
    """Low farm wire fence: steel tube posts + 3 wires. pts: polyline on the ground."""
    zg = [ground(x, y) for x, y in pts]
    acc = 0.0; post_at = [pts[0]]
    for a, b in zip(pts[:-1], pts[1:]):
        L = math.dist(a, b); acc += L
        if acc >= step_posts:
            post_at.append(b); acc = 0.0
    if post_at[-1] != pts[-1]:
        post_at.append(pts[-1])
    for (x, y) in post_at:
        z = ground(x, y)
        m.tube("metal_dark", [(x, y, z), (x, y, z + h)], .028, 5, color="#565b58")
    for k, zz in enumerate((.35, .68, h - .04)):
        m.tube("metal_dark", [(x, y, ground(x, y) + zz) for x, y in pts], .012, 4, caps=False, color="#4a4f4c")


def _clothesline(m, p0, p1, n_cloth=3, r=None):
    """Two poles and a sagging line with a few pieces of laundry."""
    r = r or rng("cl", round(p0[0]), round(p0[1]))
    for (x, y) in (p0, p1):
        z = ground(x, y)
        m.tube("metal", [(x, y, z), (x, y, z + 1.9)], .03, 5, color="#6d7270")
    a = np.array([*p0, ground(*p0) + 1.85]); b = np.array([*p1, ground(*p1) + 1.85])
    ts = np.linspace(0, 1, 9)
    line = [tuple(a + (b - a) * t + np.array([0, 0, -math.sin(math.pi * t) * .12])) for t in ts]
    m.tube("metal_dark", line, .008, 4, caps=False, color="#43484a")
    for i, t in enumerate(r.sample([1, 2, 3, 4, 5, 6, 7], min(n_cloth, 7))):
        c = line[t]; w = r.uniform(.5, .9); h = r.uniform(.6, 1.0)
        col = r.choice(("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0"))
        m.quad("fabric", (c[0] - w / 2, c[1], c[2]), (c[0] + w / 2, c[1], c[2]),
               (c[0] + w / 2, c[1], c[2] - h), (c[0] - w / 2, c[1], c[2] - h), color=col)


def _mkt_hut(m, x, y, rot=0.0):
    """МКТП transformer hut: 2.3 x 1.6 x 2.2 m concrete box, louvre door, warning sign."""
    z = ground(x, y); a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    P = lambda u, v, w: (x + u * ca - v * sa, y + u * sa + v * ca, z + w)
    m.prism("concrete", [P(-1.15, -.8, 0)[:2], P(1.15, -.8, 0)[:2], P(1.15, .8, 0)[:2], P(-1.15, .8, 0)[:2]],
            z, z + 2.2, color="#b3aea2")
    m.prism("roof_bitumen", [P(-1.25, -.9, 0)[:2], P(1.25, -.9, 0)[:2], P(1.25, .9, 0)[:2], P(-1.25, .9, 0)[:2]],
            z + 2.2, z + 2.32, color="#6f7a76")
    # louvre door on the +v side
    m.quad("metal", (P(.15, .81, .15)), (P(.95, .81, .15)), (P(.95, .81, 1.85)), (P(.15, .81, 1.85)), color="#7d8280")
    for i in range(6):
        m.quad("metal_dark", (P(.2, .82, .3 + i * .25)), (P(.9, .82, .3 + i * .25)),
               (P(.9, .82, .3 + i * .25 + .12)), (P(.2, .82, .3 + i * .25 + .12)), color="#4c514f")
    # yellow warning triangle
    m.tri("sign", [P(-.75, .81, 1.2), P(-.35, .81, 1.2), P(-.55, .81, 1.75)], None, "#d8b52a")
    m.quad("metal_dark", P(-.58, .82, 1.35), P(-.5, .82, 1.35), P(-.54, .82, 1.62), P(-.62, .82, 1.5), color="#2c2c2c")


def build(cell, m, lod):
    _prep(cell)
    if lod >= 1:
        return                                   # far away: the ground already reads as a yard
    r = rng(cell, "det")

    # ---- concrete aprons: the garage rows face Абагар to the north
    _apron(m, cell, "w463538061", 3, 2.2, "#a8a49a")
    _apron(m, cell, "w463538045", 3, 2.0, "#a5a197")
    # sheds and halls: aprons on their road-facing sides
    _apron(m, cell, "w463538049", 1, 3.0, "#aba79c")
    _apron(m, cell, "w463538065", 1, 3.0, "#a8a49a")
    _apron(m, cell, "w463538040", 8, 3.0, "#a8a49a")   # big hall frontage to Абагар
    _apron(m, cell, "w463538040", 5, 3.5, "#a39f95")   # its south yard side
    _apron(m, cell, "w167326575", 2, 3.0, "#a8a49a")
    _apron(m, cell, "w463538075", 4, 3.0, "#a5a197")
    # the office: paving in front (SW) and along the yard side (NE)
    _apron(m, cell, "w463538089", 0, 4.0, "#a7a297", dz=.05, mat="paving_slab")
    _apron(m, cell, "w463538089", 4, 2.5, "#a7a297", dz=.05, mat="paving_slab")

    # ---- worn dirt tracks people actually take
    _path(m, [(9243, -4007.5), (9300, -4004.5), (9330, -4002), (9360, -4006), (9372, -4012)], 2.2, "gravel", "#8d887d")
    _path(m, [(9372, -4012), (9380, -4020), (9385, -4028)], 1.8, "gravel", "#86817a")
    _path(m, [(9285, -4010), (9287, -4022), (9286, -4034), (9286, -4046), (9294, -4054)], 1.8, "gravel", "#8d887d")
    _path(m, [(9294, -4054), (9305, -4070), (9311, -4090), (9316, -4106), (9320, -4118)], 1.8, "gravel", "#86817a")
    _path(m, [(9383, -4046), (9376, -4064), (9372, -4080), (9373, -4092)], 1.8, "gravel", "#8d887d")
    _path(m, [(9230, -4030), (9222, -4040), (9214, -4050), (9208, -4058)], 1.5, "gravel", "#86817a")

    # ---- house plots: paving in front, wire fence + clothes line in the yard
    b = D.by_id["w463538087"]
    e = next(x for x in b["edges"] if x["i"] == 7)
    R = b["ring"]; p = np.asarray(R[7], float); q = np.asarray(R[(7 + 1) % len(R)], float)
    n = np.asarray(e["normal"], float)
    poly = Polygon([p + n * .12, q + n * .12, q + n * 2.5, p + n * 2.5])
    poly = poly.intersection(CELLG).difference(LANES).difference(b.poly().buffer(.25))
    if not poly.is_empty and poly.area > 1:
        m.drape("concrete", poly, .05, 2, "#aca89e")
    _fence(m, [(9378.3, -4086), (9364.3, -4099), (9366.8, -4101.8)])
    _clothesline(m, (9374, -4092), (9370, -4096), 3, r)
    _fence(m, [(9382, -4155.5), (9387, -4161)])
    _clothesline(m, (9384, -4155), (9387.5, -4158.5), 2, r)
    _fence(m, [(9285.2, -4054.8), (9284.6, -4061.5), (9285.6, -4067.8)])

    # ---- transformer hut in the south yard (off every lane)
    _mkt_hut(m, 9330, -4060, 30)

    # ---- worn concrete patches where doors meet the yard
    for x, y, s in ((9312, -4052, 2.8), (9352, -4006, 2.4), (9268, -4004, 2.6), (9382, -4032, 2.2)):
        poly = shapely.Point(x, y).buffer(s, 8).intersection(CELLG).difference(LANES)
        if not poly.is_empty and poly.area > .5:
            m.drape("concrete", poly, .045, 2, r.choice(("#a6a298", "#ada99e", "#9e9a90")))


def place(cell):
    _prep(cell)
    g = ground
    r = rng(cell, "place")

    for n, x, y, rot, dz in (
        ("furniture/bench_iron", 9312.5, -4051.5, 100, .04),   # under the tree (9311.4,-4050.4)
        ("furniture/bench_iron", 9363.8, -4097.2, 250, .04),   # tree (9362,-4098.5)
        ("furniture/bench_iron", 9377.2, -4028.8, 300, .04),   # tree (9378.9,-4027.9)
        ("furniture/bin_steel", 9255.0, -4002.2, 160, .04),    # kerb by the garages
        ("furniture/bin_steel", 9265.0, -4001.5, 200, .04),
        ("furniture/bin_steel", 9288.0, -4000.3, 340, .04),
        ("furniture/bin_steel", 9338.0, -4051.5, 80, .04),     # hall doors
        ("furniture/bin_steel", 9384.8, -4038.2, 250, .04),    # office
        ("furniture/trashbag", 9256.2, -4002.6, 0, .04),
        ("furniture/container_green", 9320.0, -4095.0, 20, .04),  # container park
        ("furniture/bike_rack", 9379.5, -4032.0, 105, .04),    # office front
        ("furniture/bollard", 9381.7, -4032.8, 0, .04),        # keep vans off the paving
        ("furniture/bollard", 9385.0, -4036.7, 0, .04),
        ("furniture/bollard", 9388.3, -4040.6, 0, .04),
        ("furniture/bollard", 9391.0, -4043.7, 0, .04),
        ("lights/lamp_steel", 9256.0, -4001.2, 20, .04),       # Абагар dips into this cell;
        # the rest of its length belongs to the neighbouring cells
    ):
        yield n, x, y, g(x, y) + dz, rot + r.uniform(-5, 5), .95 + .1 * r.random()