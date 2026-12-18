"""Cell c55_-15 (Горубляне-север, western industrial strip along Инж. Георги Белов /
service roads): old single-storey warehouses and workshops of the 70-80s with concrete
loading aprons in front of their doors, worn dirt tracks between them, the little
house + shop pair by the bend of the road with a fenced yard and a clothes line,
a transformer hut by the workshop group, bins by the doors and a few street lamps
on the unnamed service road.  Nothing tall near a carriageway."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, Point
from ks import D, ground, rng

BOX = None                     # set in build from D.cells
LANES = None                   # union of drivable lanes
CELLG = None                   # cell box polygon


def _prep(cell):
    global BOX, LANES, CELLG
    b = D.cells[cell]["bounds"]
    CELLG = shapely.box(*b)
    ls = []
    for r in D.in_cell("roads", cell):
        if r["kind"] in ("footway", "steps", "cycleway", "rail_tram", "rail_subway"):
            continue
        ls.append(LineString([p[:2] for p in r["pts"]]).buffer((r.get("width") or 4) / 2 - .1, cap_style=2, join_style=1))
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
    d = Polygon([P(.15, .8, 0)[:2], P(.95, .8, 0)[:2], P(.95, .84, 0)[:2], P(.15, .84, 0)[:2]])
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

    # ---- concrete aprons in front of the workshop / warehouse doors (data: door walls)
    _apron(m, cell, "w167326656", 3, 3.5, "#a8a49a")
    _apron(m, cell, "w431257750", 3, 3.0, "#a5a197")
    _apron(m, cell, "w167326516", 1, 3.0, "#aba79c")
    _apron(m, cell, "w167326456", 2, 3.5, "#a8a49a")
    _apron(m, cell, "w167326454", 0, 3.5, "#a39f95")
    _apron(m, cell, "w260758636", 3, 3.0, "#a8a49a")
    # the little shop: paving in front of its two counters
    _apron(m, cell, "m2928215548", 0, 2.6, "#a7a297", dz=.05, mat="paving_slab")
    _apron(m, cell, "m2928115536", 3, 2.0, "#a7a297", dz=.05, mat="paving_slab")

    # ---- worn dirt tracks people actually take
    _path(m, [(9272, -4472), (9277, -4466), (9280, -4459), (9282, -4452)], 2.0, "gravel", "#8d887d")
    _path(m, [(9275, -4458), (9283, -4456), (9291, -4454), (9298, -4449)], 2.5, "gravel", "#8d887d")
    _path(m, [(9258, -4425), (9270, -4431), (9284, -4438), (9295, -4443)], 2.5, "gravel", "#86817a")
    _path(m, [(9368, -4521), (9361, -4517), (9356, -4514)], 1.8, "gravel", "#8d887d")
    _path(m, [(9343, -4455), (9330, -4452), (9318, -4448)], 1.8, "gravel", "#8d887d")

    # ---- yard of the little house (m2928115536): low wire fence on the east court,
    #      clothes line inside (the road runs along the south, so the yard is north)
    _fence(m, [(9286.5, -4459.3), (9293.2, -4459.3), (9293.2, -4463.5)])
    _clothesline(m, (9288.5, -4464.5), (9292.5, -4463.5), 3, r)

    # ---- transformer hut by the workshop group (off every lane)
    _mkt_hut(m, 9291, -4507, 205)

    # ---- a few worn concrete patches + gravel dumps where doors meet the yard
    for x, y, s in ((9310, -4590, 3.2), (9362, -4545, 2.6), (9246, -4486, 2.8), (9279, -4456, 2.2)):
        poly = shapely.Point(x, y).buffer(s, 8).intersection(CELLG).difference(LANES)
        if not poly.is_empty and poly.area > .5:
            m.drape("concrete", poly, .045, 2, r.choice(("#a6a298", "#ada99e", "#9e9a90")))


def place(cell):
    _prep(cell)
    g = ground
    r = rng(cell, "place")
    names = sorted({rd["tags"]["name"] for rd in D.roads
                    if rd["tags"].get("name") and rd["kind"] in ("primary", "secondary", "tertiary", "residential", "unclassified")
                    and (rd.get("width") or 0) >= 3})
    lamp = "lights/street_%03d" % r.randrange(0, len(names)) if names else "lights/lamp_steel"

    for n, x, y, rot, dz in (
        ("furniture/bin_steel", 9277.5, -4458.5, 160, .04),      # the shop pair
        ("furniture/bin_steel", 9295.0, -4455.0, 20, .04),
        ("furniture/bin_steel", 9302.0, -4455.0, 300, .04),      # warehouse doors
        ("furniture/bin_steel", 9366.0, -4556.0, 210, .04),
        ("furniture/bin_steel", 9253.5, -4485.0, 30, .04),
        ("furniture/container_green", 9296.5, -4443.5, 35, .04), # by the parking
        ("furniture/trashbag", 9294.8, -4442.6, 0, .04),
        ("furniture/bench_iron", 9270.3, -4446.2, 235, .04),     # under the tree (9272,-4448)
        ("furniture/bike_rack", 9281.5, -4458.5, 105, .04),
        ("furniture/bollard", 9273.2, -4457.8, 0, .04),          # keep vans off the shop front
        ("furniture/bollard", 9288.5, -4454.6, 0, .04),
    ):
        yield n, x, y, g(x, y) + dz, rot + r.uniform(-5, 5), .95 + .1 * r.random()
    # no extra lamps here: the data light poles along Инж. Георги Белов are placed by the engine