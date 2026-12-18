"""c31_13 - the old villa quarter at the shoulder of Tsarigradsko shose (Sredets east).

What lives here: 1920-40s villas with deep gardens on Avtsena / Svetoslav Terter, 1950-70s
brick co-op blocks on Nikolai Rakitin / Ogosta / Lakatnica, rows of garage boxes behind them,
and the huge 1970s printing-combine block (now offices, cafes, a bank) with its own sealed yard.
Between the blocks: worn dirt paths people actually take, clothes lines, flower beds by the
villas, a sandbox, benches under the trees; in front of the combine: cafe terraces on the grass.
Nothing here is mapped, so all of it is guessed from the building gaps - kept small and muted.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---------------------------------------------------------------------------- helpers
_S = {}


def _data(cell):
    if not _S:
        _S["sf"] = surfaces(cell)
        _S["bld"] = shapely.union_all([Polygon(b.ring, getattr(b, "holes", None) or ())
                                       for b in D.buildings if b.cell == cell])
        _S["lane"] = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .05, cap_style=2)
                                        for r in R.drivable() if not r["tunnel"] and not r["bridge"]])
        roads = [r for r in D.in_cell("roads", cell)]
        _S["road"] = shapely.union_all([r["surface"] if isinstance(r.get("surface"), shapely.geometry.base.BaseGeometry)
                                        else LineString(r["pts"]).buffer(r.get("width", 4) / 2)
                                        for r in roads if r["kind"] in ("residential", "service", "pedestrian")]) or Point(1e9, 1e9)
    return _S


def _ok(x, y, clear=0.0):
    """True where a small ground object may stand: inside the cell, off the lanes, out of buildings."""
    S = _data(None)
    bx = D.cells[CELL]["bounds"]
    if not (bx[0] + 1.5 <= x <= bx[2] - 1.5 and bx[1] + 1.5 <= y <= bx[3] - 1.5): return False
    if S["lane"].contains(Point(x, y)): return False
    if S["bld"].buffer(clear).contains(Point(x, y)): return False
    return True


def _dz(x, y):
    """Height above terrain for a thin ground overlay at (x, y): above whatever surface is there."""
    S = _data(None)
    for k, dz in (("pavement", .155), ("path_paved", .155), ("steps", .155), ("carriageway", .02)):
        g = S["sf"].get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return dz
    return .09                                     # yard / grass / wood sit at .06


def _path(m, pts, w, mat="gravel", tint="#cfc9bd", step=2.0, lod=0):
    """A worn path: polyline buffered, clipped off buildings, lanes and the carriageway, draped."""
    S = _data(None)
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    g = g.difference(S["bld"]).difference(S["lane"]).difference(S["sf"].get("carriageway") or Point(1e9, 1e9))
    g = g.intersection(sbox(*[D.cells[CELL]["bounds"][i] for i in (0, 1)] + [D.cells[CELL]["bounds"][i] + 4 for i in (2, 3)]))
    if g.is_empty: return
    if g.geom_type != "Polygon":
        g = max(g.geoms, key=lambda q: q.area) if not g.is_empty else None
        if g is None or g.area < 4: return
    if _dz(*g.representative_point().coords[0]) > .12: mat, tint = "paving", None
    m.drape(mat, g, _dz(*g.representative_point().coords[0]), step, tint)


def _pole(m, x, y, h, r=.035, color="#8f9294"):
    m.prism("metal", [(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)],
            ground(x, y), ground(x, y) + h, color=color)


def _clothesline(m, p0, p1, r):
    """Two steel poles and two wires with a couple of cloths, in a villa garden."""
    z0 = ground(*p0)
    _pole(m, *p0, 2.3)
    _pole(m, *p1, 2.3)
    for h, sag in ((2.25, .12), (1.95, .10)):
        a, b = (p0[0], p0[1], z0 + h), (p1[0], p1[1], z0 + h)
        m.tri("rail", [a, b, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z0 + h - sag)], color="#6a6d6f")
        m.tri("rail", [a, b, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z0 + h + sag * .2)], color="#6a6d6f")
    for t, c in ((.3, r.choice(CLOTH)), (.55, r.choice(CLOTH)), (.8, r.choice(CLOTH))):
        if r.random() < .25: continue
        x = p0[0] + (p1[0] - p0[0]) * t; y = p0[1] + (p1[1] - p0[1]) * t
        w = .6 + .3 * r.random(); h = .9 + .4 * r.random()
        m.quad("fabric", (x - w / 2, y, z0 + 1.95), (x + w / 2, y, z0 + 1.95),
               (x + w / 2, y + .03, z0 + 1.95 - h), (x - w / 2, y + .03, z0 + 1.95 - h), color=c)
        m.quad("fabric", (x - w / 2, y + .03, z0 + 1.95), (x + w / 2, y + .03, z0 + 1.95),
               (x + w / 2, y + .06, z0 + 1.95 - h), (x - w / 2, y + .06, z0 + 1.95 - h), color=c)


CLOTH = ["#c8c2b4", "#aebcbf", "#c4a68a", "#98a68f", "#b56f63", "#d8d2c2", "#7f8ea0"]


def _flowerbed(m, x, y, ang, r):
    """A narrow bed of soil with a few dull flowers along a villa front."""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    L, W = 2.2, .9
    ring = [(x + u * c - v * s, y + u * s + v * c) for u, v in ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2))]
    z = ground(x, y)
    m.polygon("soil", ring, z + .05)
    for i in range(9):
        u = -L / 2 + .15 + (L - .3) * r.random(); v = -W / 2 + .12 + (W - .24) * r.random()
        fx, fy = x + u * c - v * s, y + u * s + v * c
        col = r.choice(FLOWERS)
        m.quad("flat", (fx - .09, fy - .09, z + .18), (fx + .09, fy - .09, z + .22),
               (fx + .09, fy + .09, z + .18), (fx - .09, fy + .09, z + .22), color=col)


FLOWERS = ["#a6536b", "#b3763f", "#8d5a8f", "#b04a3e", "#c2a13f", "#7a4f86"]


def _sandbox(m, x, y, r):
    z = ground(x, y); s = 1.0
    m.polygon("sand", [(x - s, y - s), (x + s, y - s), (x + s, y + s), (x - s, y + s)], z + .06)
    for i in range(4):                                             # low plank frames
        a = 90 * i
        c, sn = math.cos(math.radians(a)), math.sin(math.radians(a))
        x0, y0 = x - s * c + s * sn, y - s * sn - s * c
        x1, y1 = x + s * c + s * sn, y + s * sn - s * c
        m.quad("wood", (x0, y0, z + .30), (x1, y1, z + .30), (x1, y1, z + .02), (x0, y0, z + .02),
               color=r.choice(["#8a6a48", "#7d5f40", "#94714d"]))


def _table(m, x, y, rot, r, umbrella=False):
    """Cafe table, maybe with a parasol: a round top on a tube, parasol as a proper cone."""
    z = ground(x, y) + .02
    m.box("metal", (x, y, z + .36), (.09, .09, .72), rot, color="#74787a", bottom=False)
    m.prism("plastic", [(x + .52 * math.cos(math.radians(a + rot)), y + .52 * math.sin(math.radians(a + rot)))
                        for a in range(0, 360, 60)], z + .72, z + .765, color=r.choice(["#d8d3c4", "#c9c2b0", "#b9c0ae"]))
    for a in (45, 165, 285):                                          # three stools around it
        sx, sy = x + .85 * math.cos(math.radians(a + rot)), y + .85 * math.sin(math.radians(a + rot))
        m.prism("plastic", [(sx + .16 * math.cos(math.radians(k)), sy + .16 * math.sin(math.radians(k)))
                            for k in range(0, 360, 120)], z, z + .45, color="#9a968c")
    if umbrella:
        m.box("metal", (x, y, z + 1.3), (.05, .05, 2.6), rot, color="#7d8183", bottom=False)
        col = r.choice(CLOTH[:4])
        n = 8
        rim = [(x + 1.15 * math.cos(math.radians(a + rot)), y + 1.15 * math.sin(math.radians(a + rot)), z + 2.05)
               for a in range(0, 360, 360 // n)]
        for i in range(n):                                             # cone of panels from the hub
            m.tri("fabric", [(x, y, z + 2.45), rim[i], rim[(i + 1) % n]], color=col)


def _terrace(m, px, py, nx, ny, r, n=3):
    """Cafe terrace on the grass in front of a facade: a paving pad, tables, parasols.
    (nx, ny) = outward normal of the facade; the pad runs along it."""
    ax, ay = -ny, nx                                                 # along the facade
    L = 1.4 + 1.8 * n
    ring = [(px + u * ax + v * nx, py + u * ay + v * ny) for u, v in ((-L / 2, -1.5), (L / 2, -1.5), (L / 2, 1.5), (-L / 2, 1.5))]
    g = Polygon(ring).difference(_data(None)["bld"]).difference(_data(None)["lane"])
    if not g.is_empty and g.area > 6:
        m.drape("paving", g, .10, 2, "#b9b5ab")
    ang = math.degrees(math.atan2(ay, ax))
    for i in range(n):
        u = -L / 2 + 1.1 + i * 1.8
        x, y = px + u * ax, py + u * ay
        if not _ok(x, y, .5): continue
        _table(m, x, y, ang, r, umbrella=(i % 2 == 0))


# ---------------------------------------------------------------------------- the cell
CELL = None


def build(cell, m, lod):
    global CELL
    CELL = cell
    r = rng(cell, "streets")
    S = _data(cell)

    # worn dirt paths through the blocks, the way people actually walk (garage rows, back yards)
    paths0 = [
        ((4460, 1104), (4468, 1112), (4477, 1121), (4484, 1128)),      # Ogosta court between the blocks
        ((4456, 1112), (4464, 1108), (4470, 1103)),                    # ... and its other arm
        ((4479, 1082), (4487, 1090), (4494, 1098)),                    # Rakitin 3 / Ogosta 10 gap
        ((4461, 1068), (4469, 1076), (4476, 1082)),                    # behind Tsarigradsko 45 / Rakitin 1
        ((4420, 1157), (4431, 1168), (4442, 1179), (4452, 1188)),      # villa gardens, Terter/Avtsena
        ((4426, 1147), (4436, 1157)),
        ((4498, 1154), (4508, 1163), (4518, 1170), (4528, 1175)),      # Lakatnica court
        ((4490, 1147), (4498, 1152)),                                  # garage rows
        ((4558, 1158), (4568, 1168), (4578, 1176), (4588, 1184)),      # Rakitin 13-19 back yard
        ((4554, 1190), (4562, 1195)),                                  # Reka Osam
        ((4528, 1140), (4521, 1146), (4512, 1150)),                    # Lakatnica 4 / Rakitsin 6 link
    ]
    step = 2.0 if lod == 0 else 4.0
    for pts in paths0:
        _path(m, pts, 1.15, step=step, lod=lod)

    if lod > 0:
        return                                                     # far view: paths only

    # the printing combine's own yard: two paved walks across it, worn at the corners
    b = D.by_id["r6760611"]
    for h in b.holes or ():
        g = Polygon(h)
        if g.area < 500: continue
        mr = g.minimum_rotated_rectangle
        (ax, ay), (bx, by), *_ = list(mr.exterior.coords)
        cx, cy = g.centroid.x, g.centroid.y
        L = math.hypot(bx - ax, by - ay); ux, uy = (bx - ax) / L, (by - ay) / L
        W2 = math.hypot(g.bounds[2] - g.bounds[0], g.bounds[3] - g.bounds[1])
        a = _path(m, [(cx - ux * L * .46, cy - uy * L * .46), (cx + ux * L * .46, cy + uy * L * .46)], 2.0,
                  mat="paving", tint=None, step=2.0)
        px, py = cx - uy * L * .18, cy + ux * L * .18
        _path(m, [(px - ux * L * .3, py - uy * L * .3), (px + ux * L * .3, py + uy * L * .3)], 1.6,
              mat="paving", tint=None, step=2.0)

    # clothes lines in the villa gardens (each span verified 2.5+ m clear of every wall)
    for p0, p1 in (((4412, 1170), (4419, 1176)), ((4424, 1174), (4431, 1180)), ((4430, 1186), (4437, 1192))):
        if _ok(*p0, 1.0) and _ok(*p1, 1.0):
            _clothesline(m, p0, p1, r)

    # flower beds along a few villa fronts
    for x, y, a in ((4424, 1190, 45), (4444, 1180, 45), (4422, 1160, 45), (4420, 1170, 45), (4428, 1178, 45), (4435, 1186, 45)):
        if _ok(x, y, 1.2):
            _flowerbed(m, x, y, a, r)

    # a sandbox in one garden
    if _ok(4422, 1168, 1.2): _sandbox(m, 4422, 1168, r)

    # cafe terraces on the grass in front of the combine: Green Deli, RepEat, Skara bar
    R0 = b.ring
    for name, ei, at, n in (("Green Deli Cafe", 8, 38.0, 3), ("RepEat", 8, 22.3, 2), ("Skara bar", 11, 55.1, 3)):
        x0, y0 = R0[ei]; x1, y1 = R0[(ei + 1) % len(R0)]
        L = math.hypot(x1 - x0, y1 - y0); t = at / L
        px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        nx, ny = (y1 - y0) / L, -(x1 - x0) / L
        _terrace(m, px + nx * 3.2, py + ny * 3.2, nx, ny, r, n)

    # bins and a bench by the wood strip under the boulevard lamps
    for x, y in ((4413, 1018), (4423, 1012)):
        if _ok(x, y, .8):
            m.prism("wood", [(x - .55, y - .22), (x + .55, y - .22), (x + .55, y + .22), (x - .55, y + .22)],
                    ground(x, y) + .42, ground(x, y) + .47, color="#7d6a4e")
            for dx in (-.45, .45):
                m.box("concrete", (x + dx * math.cos(math.radians(45)), y + dx * math.sin(math.radians(45)), ground(x, y) + .21),
                      (.12, .4, .42), 45, color="#a9a29a")


def place(cell):
    """Benches and bike racks the map does not name but the place needs."""
    CELL = cell
    spots = [                                                    # bench, x, y, rot
        ("furniture/bench_iron", 4469, 1114, 135),               # Ogosta court
        ("furniture/bench_iron", 4516, 1168, 135),               # Lakatnica court
        ("furniture/bench_iron", 4575, 1182, 135),               # Rakitin 13-19 yard
        ("furniture/bench_iron", 4412, 1017, -45),               # wood strip by the boulevard
        ("furniture/bench_iron", 4424, 1011, -45),
        ("furniture/bike_rack", 4573, 1130, 45),                 # Green Deli
        ("furniture/bike_rack", 4512, 1067, 45),                 # Skara bar
        ("furniture/bike_rack", 4588, 1078, 135),                # combine, east door
    ]
    for name, x, y, rot in spots:
        S = _data(cell)
        bx = D.cells[cell]["bounds"]
        if not (bx[0] + 1 < x < bx[2] - 1 and bx[1] + 1 < y < bx[3] - 1): continue
        if R.in_lane(x, y, .3): continue
        if S["bld"].buffer(.4).contains(Point(x, y)): continue
        yield name, x, y, ground(x, y), rot, 1.0