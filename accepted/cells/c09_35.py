"""c09_35 - the west end of zh.k. Nadezhda: block 101 (1976, EPHC-BS 69) with its service
yard, the old house rows along Rizhana / Han Kubrat, the small park to the south and the
courtyard behind the north row. The generic modules draw ground, roads, trees and lamps;
this file adds what they leave empty: worn footpaths through the grass, garden fences and
clothes lines between the house plots, tyre flower beds, transformer huts, a park loop with
benches, the shared north courtyard, and the container corner by block 101.
"""
import math
import shapely
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- sizes (m) ------------------------------------------------------------------
PATH_W = 1.5            # worn footpath width
CLOT_H = 2.1            # clothes line poles
FENCE_H = 1.35          # plank fence
WIRE_H = 1.15           # wire fence posts
TYRE_R = 0.34           # car tyre used as a flower bed edge
HUT = (2.4, 1.7, 2.25)  # transformer hut: length, depth, height

SOIL_TINT = None                     # soil has its own colour
GRAVEL_TINT = "#e9e4d8"              # very light warm tint on the gravel texture
WOOD = "#8a7355"
CONC_POST = "#b3aea2"
SHEET = ["#8a5f43", "#7c6a54", "#6f7a70", "#94897b", "#7f5638"]
TYRE = "#2e2d2b"

_CTX = {}


def _ctx(cell):
    """Surfaces split into 'good' ground for my details and 'bad' (built / paved), plus buildings near."""
    if cell in _CTX: return _CTX[cell]
    s = surfaces(cell)
    box = shapely.box(*D.cells[cell]["bounds"])
    def u(ks):
        gs = [g for k in ks if k in s for g in (s[k].geoms if s[k].geom_type == "MultiPolygon" else [s[k]])]
        return shapely.union_all(gs) if gs else shapely.Point(1e9, 1e9)
    good = u(("grass", "yard", "bare", "industrial"))
    bad = u(("building", "carriageway", "pavement", "path_paved", "path_unpaved", "cycleway", "steps", "water", "parking", "playground", "pitch", "tram_bed", "cut"))
    blds = [b for b in D.buildings if box.buffer(50).contains(shapely.Point(b.centre))]
    hs = shapely.union_all([b.poly().buffer(0.9) for b in blds])
    C = (s, good, bad, hs, box)
    _CTX[cell] = C
    return C


def _free(x, y, hs, lane=0.5):
    """A spot nobody drives on and no wall stands on."""
    if R.in_lane(x, y, lane): return False
    return not hs.contains(shapely.Point(x, y))


def _z(x, y, s):
    """Standing height for props: on top of whatever surface is under the point."""
    for k, dz in (("pavement", .13), ("path_paved", .13), ("steps", .13), ("playground", .06),
                  ("grass", .06), ("yard", .06), ("wood", .06), ("parking", .0), ("bare", .0)):
        g = s.get(k)
        if g is not None and g.contains(shapely.Point(x, y)): return ground(x, y) + dz
    return ground(x, y)


def _path(m, s, good, pts, w=PATH_W, mat="soil", dz=.15, tint=None, step=2):
    """A worn strip laid on the grass only - roads and pavements cut it away."""
    line = shapely.LineString(pts)
    strip = line.buffer(w / 2, cap_style=2, join_style=1).intersection(good)
    if strip.is_empty or strip.area < 2: return
    m.drape(mat, strip, dz, step, tint)


def _fence(m, pts, kind, r):
    """Garden fence: 'plank' solid boards, 'wire' concrete posts + three wires, 'sheet' rusty sheets."""
    line = shapely.LineString(pts)
    L = line.length
    if L < 2: return
    z0 = ground(*line.interpolate(0).coords[0]); z1 = ground(*line.interpolate(1).coords[0])
    if kind == "wire":
        n = max(2, round(L / 3.0))
        for i in range(n + 1):
            x, y = line.interpolate(i / n).coords[0]
            m.box("concrete", (x, y, ground(x, y) + WIRE_H / 2), (.10, .10, WIRE_H), color=CONC_POST)
        for h in (.45, .8, WIRE_H - .05):
            m.tube("metal_dark", [(line.interpolate(t / 8).x, line.interpolate(t / 8).y, ground(line.interpolate(t / 8).x, line.interpolate(t / 8).y) + h) for t in range(9)], .012, 4, "#6d6a63")
        return
    col = r.choice(SHEET) if kind == "sheet" else WOOD
    h = 1.5 if kind == "sheet" else FENCE_H
    n = max(1, round(L / 2.4))
    for i in range(n):
        a = line.interpolate(i / n); b = line.interpolate((i + 1) / n)
        ax, ay = a.coords[0]; bx, by = b.coords[0]
        seg = math.hypot(bx - ax, by - ay); ang = math.degrees(math.atan2(by - ay, bx - ax))
        zz = ground((ax + bx) / 2, (ay + by) / 2)
        m.box("wood" if kind != "sheet" else "metal", ((ax + bx) / 2, (ay + by) / 2, zz + h / 2 - .05), (seg - .06, .05, h), rot=ang, color=col)
    if kind != "sheet":
        for i in range(n + 1):
            x, y = line.interpolate(i / n).coords[0]
            m.box("wood", (x, y, ground(x, y) + (h + .1) / 2), (.09, .09, h + .1), color=WOOD)


def _clothesline(m, x, y, ang, r):
    z = ground(x, y)
    L = 5.5 + 2.0 * r.random()
    dx, dy = math.cos(ang) * L / 2, math.sin(ang) * L / 2
    for s in (1, -1):
        px, py = x + dx * s, y + dy * s
        m.tube("wood", [(px, py, ground(px, py)), (px, py, ground(px, py) + CLOT_H)], .045, 6, WOOD)
    for h in (1.55, 1.95):
        m.tube("pvc", [(x - dx, y - dy, z + h), (x + dx, y + dy, z + h)], .011, 4, "#d9d6cd")


def _tyrebed(m, cx, cy, rad, r):
    g = shapely.Point(cx, cy).buffer(rad)
    m.drape("soil", g, .14, 2)
    n = max(6, round(2 * math.pi * rad / (2 * TYRE_R + .12)))
    for i in range(n):
        a = 2 * math.pi * i / n
        x, y = cx + math.cos(a) * rad, cy + math.sin(a) * rad
        m.tube("rubber", [(x, y, ground(x, y) + .02), (x, y, ground(x, y) + .26)], TYRE_R, 7, TYRE)


def _hut(m, x, y, ang, r):
    l, d, h = HUT
    z = ground(x, y)
    m.box("concrete", (x, y, z + h / 2), (l, d, h), rot=ang, color="#aeaaa0")
    m.box("concrete", (x, y, z + h + .07), (l + .25, d + .25, .14), rot=ang, color="#9c988e")
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    fx, fy = x - s * (d / 2 + .02), y + c * (d / 2 + .02)          # front face centre
    m.box("metal_dark", (fx, fy, z + 1.0), (0.9, .05, 1.9), rot=ang, color="#5d6266")
    for k in (-1, 1):
        vx, vy = x + c * k * l * .3, y + s * k * l * .3
        m.box("metal_dark", (vx - s * (d / 2 + .02), vy + c * (d / 2 + .02), z + h - .5), (.7, .04, .5), rot=ang, color="#3a3d40")


# ---- the fixed layout, worked out from the map ----------------------------------
def _paths():
    """Worn footpaths. Park loop to the south, courtyard links between the plots."""
    P = []
    # park: from the crossing at Han Kubrat / Hristo Silyanov, through the trees, along the block
    P.append([(83, 5474), (76, 5462), (68, 5448), (62, 5434), (58, 5420), (56, 5404)])
    # the loop between Rizhana and Han Kubrat: out along the south edge, back through the middle
    P.append([(85, 5460), (84, 5450), (83, 5442), (86, 5434), (96, 5430), (106, 5426),
              (116, 5425), (122, 5429), (116, 5431), (108, 5434), (98, 5436), (90, 5444), (86, 5448), (85, 5460)])
    # short link up to the bus stop on Han Kubrat and the crossing
    P.append([(98, 5436), (94, 5444), (90, 5452)])
    # the house row south of Rizhana: short worn strips from the plots to the pavement
    for (x0, y0, x1, y1) in ((39, 5424, 40, 5448), (46, 5416, 46.5, 5439), (57, 5433, 57.5, 5436),
                             (78, 5417, 78.5, 5423), (87, 5411, 87.5, 5417), (55, 5421, 56, 5430)):
        P.append([(x0, y0), (x1, y1)])
    # north courtyard between the 1979 blocks and the house row
    P.append([(46, 5566), (56, 5560), (66, 5556), (76, 5552), (84, 5549)])
    P.append([(56, 5560), (58, 5551), (60, 5543)])
    P.append([(30, 5586), (40, 5580), (50, 5576)])
    # west plots towards the bus stop on Han Kubrat
    P.append([(24, 5502), (34, 5505), (44, 5508), (52, 5512)])
    return P


def _fences(r):
    """Garden fences: plot divisions of the south row and the west row, a couple of front yards."""
    F = []
    for x in (16, 30, 43, 52, 65, 78, 84):        # south row plot borders, running north from the houses
        F.append(([(x, 5417), (x + .4, 5425), (x + .8, 5433)], "plank" if r.random() < .5 else "wire"))
    F.append(([(4, 5466), (4, 5456), (5, 5448)], "wire"))          # west row
    F.append(([(12, 5468), (12, 5458), (13, 5450)], "plank"))
    F.append(([(24, 5520), (24, 5510), (25, 5502)], "wire"))
    F.append(([(8, 5528), (16, 5528), (24, 5527)], "plank"))
    F.append(([(36, 5594), (36, 5586), (37, 5578)], "wire"))       # north row gardens
    F.append(([(24, 5588), (24, 5580), (25, 5572)], "plank"))
    F.append(([(94, 5556), (94, 5548), (93, 5540)], "wire"))
    return F


def _lines(r):
    """Clothes lines in the back yards, checked spots between the house and the road."""
    return [(10, 5527, 1.2), (33, 5505, .1), (47, 5468, .5),
            (52, 5588, .9), (68, 5583, .1), (80, 5566, .6),
            (60, 5406, .2), (84, 5417, .8), (55, 5418, .35), (26, 5586, .2)]


def build(cell, m, lod):
    if lod: return                                   # lod 1: far away, nothing extra
    r = rng("c09_35", "details")
    s, good, bad, hs, box = _ctx(cell)
    lane = shapely.union_all([R.line(rd).buffer(rd["width"] / 2 + .4, cap_style=2)
                              for rd in R.drivable() if R.line(rd).intersects(box.buffer(30))])

    for pts in _paths():
        _path(m, s, good, pts)
    for pts, kind in _fences(r):
        if all(_free(x, y, hs) and not lane.contains(shapely.Point(x, y)) for x, y in (pts[0], pts[-1], pts[len(pts) // 2])):
            _fence(m, pts, kind, r)
    for x, y, a in _lines(r):
        if _free(x, y, hs) and not lane.contains(shapely.Point(x, y)):
            _clothesline(m, x, y, a, r)

    # tyre flower beds: two in the park by the loop, one in the north courtyard
    for cx, cy, rad in ((70, 5442, 2.2), (98, 5427, 1.8), (54, 5560, 1.6)):
        if _free(cx, cy, hs) and not lane.contains(shapely.Point(cx, cy)):
            _tyrebed(m, cx, cy, rad, r)

    # transformer huts: one by the garage row, one behind the north row
    for x, y, a in ((31, 5477, 12), (38, 5588, -80)):
        if _free(x, y, hs) and not lane.contains(shapely.Point(x, y)):
            _hut(m, x, y, a, r)

    # a low kerb-edged gravel apron in front of the restaurant (Rай, Hristo Silyanov 152),
    # centred 3.5 m off the long front edge (ring p5->p6, outward normal .75,-.66)
    g = shapely.Point(33.2, 5434.2).buffer(3.2, resolution=8).intersection(good)
    if not g.is_empty: m.drape("gravel", g, .14, 2, GRAVEL_TINT)

    # sand pit in the north courtyard, boxed with boards
    px, py = 52, 5552
    if _free(px, py, hs):
        z = ground(px, py)
        m.drape("sand", shapely.Point(px, py).buffer(2.0, resolution=10), .14, 2)
        for i in range(4):
            a = math.pi / 2 * i + math.pi / 4
            x, y = px + math.cos(a) * 2.1, py + math.sin(a) * 2.1
            m.box("wood", (x, y, z + .18), (2.2, .08, .3), rot=math.degrees(a) + 90, color=WOOD)


def place(cell):
    """Benches under the park trees, bins at the loop, picnic table and sandbox toys in the
    north courtyard, shrubs in the tyre beds, the container corner by block 101.
    Every spot is re-checked against lanes and walls, so a moved building cannot be hit."""
    s, good, bad, hs, box = _ctx(cell)
    r = rng("c09_35", "props")
    Z = lambda x, y: _z(x, y, s)
    ok = lambda x, y: _free(x, y, hs)

    def put(name, x, y, rot, k=1.0, dz=.02):
        if ok(x, y): yield name, x, y, Z(x, y) + dz, rot, k

    # park benches along the loop, a couple of metres off the strip, facing the path
    for x, y, rot in ((72, 5445, 250), (58, 5432, 200), (91, 5430.5, 270), (110, 5423, 270), (118, 5424.5, 300), (104, 5446, 30)):
        yield from put("furniture/bench_iron", x, y, rot)
    # a bin where the footpaths meet the pavement and by the block-101 stop
    for x, y in ((40, 5449), (46, 5440), (119, 5421), (54, 5519), (52, 5521)):
        yield from put("furniture/bin_steel", x, y, r.uniform(0, 360))
    # north courtyard: picnic table, two benches
    yield from put("furniture/picnic_table", 58, 5557, 20)
    yield from put("furniture/bench", 56, 5548, 200)
    yield from put("furniture/bench", 36, 5580, 90)
    # shrubs ring the three tyre beds
    for cx, cy, rad in ((70, 5442, 2.2), (98, 5427, 1.8), (54, 5560, 1.6)):
        for i in range(5):
            a = 2 * math.pi * i / 5 + r.random()
            x, y = cx + math.cos(a) * rad * .45, cy + math.sin(a) * rad * .45
            yield from put("trees/shrub" if r.random() < .6 else "trees/shrub_b", x, y, r.uniform(0, 360), .8 + .5 * r.random())
    # container corner at the service side of block 101: two groups of grey 1.1 m3 boxes
    for gx, gy, ang, n in ((181, 5456, 35, 2), (162, 5440, 35, 1)):
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        for i in range(n):
            x, y = gx + ca * 1.7 * i, gy + sa * 1.7 * i
            yield from put("furniture/container" if r.random() < .7 else "furniture/container_green", x, y, ang + r.uniform(-3, 3))
        if r.random() < .8:
            yield from put("furniture/trashbag", gx + r.uniform(-1, 2), gy - 1.2, r.uniform(0, 360), r.uniform(.85, 1.1))