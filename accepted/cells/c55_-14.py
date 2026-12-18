"""Cell c55_-14 — the middle of the Горубляне-север yard: the big market slab
with its open forecourt, the long warehouse hall to the west, two smaller
halls, and a scatter of houses and sheds along the service roads.

Same flat basin floor and the same draped-ground approach as c55_-15 and
c55_-13.  The market front gets paving, bollards and bins; the yard between
the buildings gets worn tracks, a green container, benches under the few
trees, and wire fences with clothes lines round the house plots.  A
transformer hut stands by the north house.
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

    # ---- concrete aprons
    # the big warehouse hall: south face, west end and east gable
    _apron(m, cell, "w167326880", 1, 4.0, "#a8a49a")
    _apron(m, cell, "w167326880", 3, 4.0, "#a5a197")
    _apron(m, cell, "w167326880", 4, 3.5, "#a8a49a")
    # the market: forecourt to the north, service sides
    _apron(m, cell, "w167326874", 0, 4.5, "#a7a297", dz=.05, mat="paving_slab")
    _apron(m, cell, "w167326874", 4, 3.0, "#a8a49a")
    _apron(m, cell, "w167326874", 5, 2.5, "#a5a197")
    # the two smaller halls
    _apron(m, cell, "w167326390", 2, 3.0, "#a8a49a")
    _apron(m, cell, "w167326390", 5, 2.5, "#a39f95")
    _apron(m, cell, "w167326745", 0, 3.0, "#a8a49a")
    # house plots: paving in front of the doors
    _apron(m, cell, "m2935015726", 2, 2.0, "#a7a297", dz=.05, mat="paving_slab")
    _apron(m, cell, "m2937815722", 0, 2.0, "#aca89e")
    _apron(m, cell, "m2924315733", 3, 1.8, "#aca89e")

    # ---- worn dirt tracks people actually take
    _path(m, [(9262, -4334), (9290, -4327), (9316, -4321), (9330, -4317), (9337, -4308)], 2.2, "gravel", "#8d887d")
    _path(m, [(9295, -4320), (9296, -4300), (9294, -4284), (9293, -4276), (9288, -4262), (9278, -4250), (9265, -4241)], 1.8, "gravel", "#86817a")
    _path(m, [(9246, -4330), (9241, -4312), (9244, -4302), (9246, -4297.5)], 1.8, "gravel", "#8d887d")
    _path(m, [(9238, -4281), (9239, -4276), (9242, -4272.5)], 1.5, "gravel", "#86817a")
    _path(m, [(9325, -4267), (9336, -4260), (9348, -4254), (9360, -4250), (9370, -4252)], 1.8, "gravel", "#8d887d")

    # ---- house plots: wire fence + clothes line
    _fence(m, [(9249.8, -4258.8), (9243, -4257.2), (9236.6, -4259), (9234.6, -4264.6)])
    _clothesline(m, (9238.5, -4259.8), (9244.5, -4258.6), 3, r)
    _fence(m, [(9374.5, -4284.5), (9377.5, -4289.5), (9382, -4292), (9386.5, -4290.5)])

    # ---- transformer hut by the north house (off every lane)
    _mkt_hut(m, 9341, -4263, 110)

    # ---- worn concrete patches where doors meet the yard
    for x, y, s in ((9296, -4318, 2.8), (9268, -4262, 2.4), (9336, -4256, 2.6), (9243, -4274, 2.2)):
        poly = shapely.Point(x, y).buffer(s, 8).intersection(CELLG).difference(LANES)
        if not poly.is_empty and poly.area > .5:
            m.drape("concrete", poly, .045, 2, r.choice(("#a6a298", "#ada99e", "#9e9a90")))


def place(cell):
    _prep(cell)
    g = ground
    r = rng(cell, "place")

    for n, x, y, rot, dz in (
        ("furniture/bench_iron", 9245.3, -4296.2, 160, .04),   # under the tree (9246.5,-4297.4)
        ("furniture/bench_iron", 9320.0, -4285.8, 20, .04),    # tree (9321.7,-4284.4)
        ("furniture/bench_iron", 9384.8, -4289.6, 300, .04),   # tree (9383.3,-4289.8)
        ("furniture/bin_steel", 9304.0, -4324.0, 200, .04),    # market forecourt
        ("furniture/bin_steel", 9288.0, -4327.5, 210, .04),
        ("furniture/bin_steel", 9243.0, -4275.0, 340, .04),    # west houses
        ("furniture/bin_steel", 9251.0, -4244.0, 80, .04),
        ("furniture/bin_steel", 9360.0, -4252.0, 120, .04),    # east track
        ("furniture/trashbag", 9305.3, -4324.7, 0, .04),
        ("furniture/container_green", 9338.0, -4310.0, 100, .04),  # yard behind the market
        ("furniture/bike_rack", 9296.0, -4325.5, 105, .04),    # market front
        # bollards keep vans off the market forecourt paving
        ("furniture/bollard", 9314.4, -4321.8, 0, .04),
        ("furniture/bollard", 9297.3, -4326.2, 0, .04),
        ("furniture/bollard", 9280.2, -4330.7, 0, .04),
        ("furniture/bollard", 9263.1, -4335.1, 0, .04),
        ("furniture/bollard", 9343.7, -4386.1, 0, .04),        # south end by R1
    ):
        yield n, x, y, g(x, y) + dz, rot + r.uniform(-5, 5), .95 + .1 * r.random()