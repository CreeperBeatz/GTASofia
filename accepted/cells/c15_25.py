"""c15_25 — the old housing quarter south of the warehouse yard (Banishora side).

What is here, from the map and from how this part of Sofia actually looks:
  * south: 1930s one-storey plastered houses with tile roofs along Габър and Алдомировска,
    a 1935 four-storey brick block and a 1961 six-storey panel on бул. Ген. Столетов;
    front gardens are bare lawn -> worn dirt paths to the doors, clothes lines, tyre planters.
  * west: the "Арест Майор Георги Векилски" pre-trial compound: sober office blocks behind
    mapped plaster walls; anti-vehicle bollards at the two gates, nothing festive.
  * north: the commercial/industrial fringe: long warehouse halls, a 2-storey trading centre
    with shops; open yard -> gravel aprons round the halls, cart tracks, containers, vans.
Only ground-level detail; buildings come from arch/* with gen/overrides/c15_25.json.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ------------------------------------------------------------------ sizes (m)
PATH_W = 1.15          # worn footpath to a front door
TRACK_W = 2.6          # cart track in the yard
APRON = 3.5            # gravel apron round a warehouse wall
SOIL_DZ = 0.10         # worn surface: above the yard patches (<=.06) and the apron (.08) + 2 cm
GRVEL_DZ = 0.10
DETAIL_DZ = 0.025      # a second layer on top of a first one keeps 2.5 cm clear
FENCE_H = 1.05         # low wire garden fence
POST_R = 0.025
WIRE_R = 0.006
TYRE_R = 0.36

_TREES = {"lime": 16.2, "poplar_b": 24.4, "shrub": 2.0, "chestnut": 15.4}


def _cls_at(sf, x, y):
    for k, g in sf.items():
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return k
    return None


def _z(sf, x, y, extra=0.0):
    c = _cls_at(sf, x, y)
    base = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
            "wood": .06, "flowerbed": .06, "playground": .06, "path_unpaved": .02,
            "parking": .0, "carriageway": .0}.get(c, .06)
    return float(ground(x, y)) + base + extra


def _free(sf, x, y, margin=0.0):
    """True where a person/object may stand: not on a drive, not in a building."""
    if R.in_lane(x, y, .3 + margin):
        return False
    c = _cls_at(sf, x, y)
    return c not in ("building", "carriageway", "tram_bed", "water", "cut")


def _houses(cell):
    return [b for b in D.in_cell("buildings", cell) if b.levels <= 2 and b.area < 200
            and b.centre[1] < 3465 and b.centre[0] > 1280]


def _front(b):
    """(midpoint, outward unit normal, road distance) of the wall that faces the street."""
    E = [e for e in (b.edges or []) if e["party"] < .5 and e.get("road_dist", 99) < 45]
    if not E:
        return None
    e = min(E, key=lambda e: e["road_dist"])
    r = b.ring
    p0 = np.asarray(r[e["i"]][:2], float); p1 = np.asarray(r[(e["i"] + 1) % len(r)][:2], float)
    M = (p0 + p1) / 2
    d = p1 - p0; L = float(np.hypot(*d)) or 1.0
    n = np.asarray(e["normal"][:2], float)
    n = n / (np.hypot(*n) or 1)
    if b.poly().contains(Point(*(M + n * .5))):
        n = -n
    return M, n, e.get("road_dist", 8.0), d / L


def _drape(m, mat, g, dz, step=2.0, color=None):
    if g.is_empty:
        return
    for part in getattr(g, "geoms", [g]):
        if part.geom_type == "Polygon" and part.area > .05:
            m.drape(mat, part, dz, step, color)


# ------------------------------------------------------------------ geometry
def build(cell, m, lod, _none=None):
    sf = surfaces(cell)
    bx = cell_box(cell).bounds
    keep = shapely.box(bx[0] - 1.5, bx[1] - 1.5, bx[2] + 1.5, bx[3] + 1.5)
    hard = shapely.union_all([sf[k] for k in ("carriageway", "pavement", "path_paved", "path_unpaved",
                                              "tram_bed", "water", "cut", "cycleway") if sf.get(k) is not None and not sf[k].is_empty]
                             or [Polygon()])
    built = shapely.union_all([Polygon(b.ring) for b in D.in_cell("buildings", cell)] or [Polygon()])
    open_ground = shapely.union_all([sf[k] for k in ("yard", "industrial", "grass", "bare") if sf.get(k) is not None and not sf[k].is_empty]
                                    or [Polygon()])

    # ---- 1. worn footpaths from the pavement to every front door that faces a street
    # (houses whose nearest road is far away or on the other side of the cell keep no path)
    keep = shapely.box(bx[0] - 1.5, bx[1] - 1.5, bx[2] + 1.5, bx[3] + 1.5)
    for b in _houses(cell):
        f = _front(b)
        if not f:
            continue
        M, n, rd, _d = f
        if rd > 12.0:
            continue
        ln = max(1.5, min(rd - 1.2, 14.0))
        a = M + n * .5
        line = LineString([a, a + n * ln])
        g = line.buffer(PATH_W / 2, cap_style=2).difference(hard.buffer(.15)).difference(built.buffer(.3)).intersection(keep)
        if g.is_empty or g.area < 1.0:
            continue
        _drape(m, "soil", g, SOIL_DZ, 4.0 if lod else 2.0, "#6a5a44")

    if lod:                                                  # far: only the long paths survive
        return

    # ---- 2. yard detail in the housing quarter: clothes lines, tyre planters, flower beds
    r = rng(cell, "garden")
    hs = _houses(cell)
    for i, b in enumerate(hs):
        f = _front(b)
        if not f:
            continue
        M, n, rd, d = f
        if rd > 12.0:
            continue
        u = r.random()
        if u < .34:                                          # clothes line in the side yard
            c = M + n * max(1.6, min(rd - 2.0, 6.0)) + d * (r.uniform(-4.5, 4.5))
            ax = c - d * 1.9; bx2 = c + d * 1.9
            if keep.contains(Point(*c)) and _free(sf, *ax) and _free(sf, *bx2) and not R.in_lane(*c, 1.0):
                za = _z(sf, *ax); zb = _z(sf, *bx2)
                for p, z in ((ax, za), (bx2, zb)):
                    m.tube("metal_dark", [(p[0], p[1], z), (p[0], p[1], z + 1.75)], POST_R, 5)
                pts = [(ax[0] + (bx2[0] - ax[0]) * t, ax[1] + (bx2[1] - ax[1]) * t,
                        za + 1.7 - .22 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 7)]
                m.tube("metal_dark", pts, WIRE_R, 4)
        elif u < .55:                                        # tyres as planters by the wall
            c = M + n * max(1.4, min(rd - 2.0, 5.0)) + d * (r.uniform(-5, 5))
            if not keep.contains(Point(*c)):
                continue
            for k in range(r.randint(2, 3)):
                x, y = c[0] + r.uniform(-.5, .5), c[1] + r.uniform(-.5, .5)
                if not _free(sf, x, y):
                    continue
                z = _z(sf, x, y)
                m.revolve("rubber", [(TYRE_R * .5, 0), (TYRE_R, .03), (TYRE_R, .11), (TYRE_R * .5, .14)], (x, y, z), 10)
                m.revolve("soil", [(0, .12), (TYRE_R * .5, .12)], (x, y, z), 10)
        elif u < .72:                                        # flower bed under the front windows
            c = M + n * 1.1
            g = LineString([c - d * 2.2, c + d * 2.2]).buffer(.55, cap_style=2).difference(hard.buffer(.2)).difference(built.buffer(.2)).intersection(keep)
            if g.is_empty or g.area < .5:
                continue
            _drape(m, "soil", g, SOIL_DZ + DETAIL_DZ, 2.0, "#6b5b45")

    # ---- 3. the prison gates: anti-vehicle bollards across the entrance, outside the wall
    walls = [l for l in D.in_cell("lines", cell) if (l.get("kind") or "").endswith("wall")]
    pc = np.mean([[b.centre[0], b.centre[1]] for b in D.in_cell("buildings", cell)
                  if b.centre[0] < 1265 and 3400 < b.centre[1] < 3520] or [[1200., 3455.]], 0)
    for gp in [p for p in D.points.get("gate", []) if p.get("cell") == cell]:
        gx, gy = np.array([gp["x"], gp["y"]])
        d = out = None
        for l in walls:
            P = np.asarray([p[:2] for p in l["pts"]])
            if len(P) < 2:
                continue
            A, E = P[:-1], P[1:] - P[:-1]
            t = np.clip(np.einsum('ij,ij->i', (gx, gy) - A, E) / np.maximum((E ** 2).sum(1), 1e-9), 0, 1)
            q = A + E * t[:, None]
            k = int(np.argmin(((q - (gx, gy)) ** 2).sum(1)))
            if float(np.hypot(*(q[k] - (gx, gy)))) < 6.0:
                d = E[k] / (float(np.hypot(*E[k])) or 1.)     # along the wall
                out = np.array([-d[1], d[0]])                 # across it
                if float((pc - (gx, gy)) @ out) > 0:
                    out = -out                                # away from the compound
                break
        if d is None:
            continue
        for s in (-1.15, 0.0, 1.15):
            x, y = gx + out[0] * 1.7 + d[0] * s, gy + out[1] * 1.7 + d[1] * s
            if _free(sf, x, y, .2):
                z = _z(sf, x, y)
                m.tube("metal_dark", [(x, y, z - .05), (x, y, z + .95)], .09, 8)
                m.revolve("metal_dark", [(.09, .95), (.02, 1.02)], (x, y, z), 8)

    # ---- 4. north yard: gravel aprons round the big halls
    for b in D.in_cell("buildings", cell):
        if b.area < 500 or b.centre[1] < 3490:
            continue
        g = Polygon(b.ring).buffer(APRON, join_style=2).difference(built.buffer(.3)).difference(hard.buffer(.3)).intersection(open_ground)
        _drape(m, "gravel", g, GRVEL_DZ, 3.0, "#a89f8d")

    # ---- 5. cart tracks through the yard (dirt, cut where a car drives)
    tracks = [
        [(1298, 3502), (1292, 3522), (1288, 3543), (1284, 3556)],           # service road -> trading centre
        [(1284, 3556), (1262, 3566), (1240, 3576)],                         # -> market hall / industrial
        [(1300, 3552), (1322, 3540), (1338, 3522), (1352, 3505)],           # -> long slab, round to the east
        [(1216, 3560), (1236, 3552), (1256, 3546)],                         # -> west hall
    ]
    for pts in tracks:
        line = LineString(pts)
        g = line.buffer(TRACK_W / 2, cap_style=2).difference(hard.buffer(.25))
        _drape(m, "soil", g, SOIL_DZ, 2.5, "#6a5a44")
        r2 = rng(cell, "track", pts[0])
        for _ in range(6):                                               # ruts and patches along it
            t = r2.random(); p = line.interpolate(t * line.length)
            q = np.array([p.x, p.y]) + np.array([r2.uniform(-.8, .8), r2.uniform(-.8, .8)])
            gg = Point(q).buffer(r2.uniform(.5, 1.3)).difference(hard.buffer(.25))
            _drape(m, "soil", gg, SOIL_DZ + DETAIL_DZ, 2.0, "#5f5040")

    # ---- 6. paved working court in front of the trading centre
    b = D.by_id.get("w166920038")
    if b:
        f = _front(b)
        if f:
            M, n, rd, d = f
            c = M + n * (rd * .45)
            g = LineString([c - d * 16, c + d * 16]).buffer(4.5, cap_style=2).difference(hard.buffer(.2)).intersection(open_ground)
            _drape(m, "paving_slab", g, GRVEL_DZ, 3.0, "#b0aa9c")

    # ---- 7. flower beds at the two representative entrances (brick 1935, panel 1961)
    for bid in ("w166924049", "w166922761"):
        b = D.by_id.get(bid)
        if not b:
            continue
        f = _front(b)
        if not f:
            continue
        M, n, rd, d = f
        for s in (-3.4, 3.4):
            c = M + n * .9 + d * s
            g = LineString([c - d * 1.5, c + d * 1.5]).buffer(.6, cap_style=2).difference(hard.buffer(.2)).difference(built.buffer(.15)).intersection(keep)
            if g.is_empty or g.area < .5:
                continue
            _drape(m, "soil", g, SOIL_DZ + DETAIL_DZ, 2.0, "#6b5b45")


# ------------------------------------------------------------------ props
def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "place")

    def ok(x, y, m=0.0):
        return _free(sf, x, y, m)

    # benches on the boulevard pavement and by the panel
    for x, y, rot in [(1349, 3452, 55), (1317, 3414, 200)]:
        if ok(x, y, .3):
            yield "furniture/bench", x, y, _z(sf, x, y), rot, 1.0
    # bins by the kiosks and the trading centre
    for x, y in [(1386, 3412), (1281, 3557), (1263, 3577)]:
        if ok(x, y, .3):
            yield "furniture/bin_steel", x, y, _z(sf, x, y), r.uniform(0, 360), 1.0
    # waste containers in the yard, near the halls
    for x, y, rot in [(1272, 3549, 35), (1276, 3552, 35), (1247, 3571, 125), (1338, 3517, 55)]:
        if ok(x, y, .4):
            yield "furniture/container" if r.random() < .7 else "furniture/container_green", x, y, _z(sf, x, y), rot + r.uniform(-5, 5), 1.0
    for x, y in [(1274, 3546), (1249, 3574)]:
        if ok(x, y, .3):
            yield "furniture/trashbag", x, y, _z(sf, x, y), r.uniform(0, 360), r.uniform(.85, 1.1)
    # electrical cabinets by the halls
    for x, y, rot in [(1310, 3556, 55), (1222, 3566, 20)]:
        if ok(x, y, .3):
            yield "furniture/cabinet", x, y, _z(sf, x, y), rot, 1.0
    # concrete blocks and a hydrant in the yard
    for x, y in [(1305, 3568), (1309, 3571), (1352, 3512)]:
        if ok(x, y, .3):
            yield "furniture/block", x, y, _z(sf, x, y), r.uniform(0, 180), 1.0
    if ok(1345, 3448, .3):
        yield "furniture/hydrant", 1345, 3448, _z(sf, 1345, 3448), 20, 1.0
    # work vans parked in the yard, not in a lane
    for x, y, rot in [(1258, 3543, 125), (1344, 3508, 55), (1233, 3583, 200)]:
        if ok(x, y, .8):
            yield "vehicles/ducato" if r.random() < .6 else "vehicles/minivan", x, y, _z(sf, x, y, .0), rot, 1.0
    # a few more street trees where the map leaves empty grass
    for x, y, sp, h in [(1240, 3562, "lime", 15.0), (1332, 3592, "lime", 14.0), (1362, 3556, "poplar_b", 21.0),
                        (1226, 3594, "poplar_b", 22.0), (1300, 3497, "lime", 13.0), (1383, 3478, "lime", 14.5)]:
        if ok(x, y, 1.2):
            yield "trees/" + sp, x, y, _z(sf, x, y), r.uniform(0, 360), h / _TREES[sp]
    # shrubs at the brick block entrance
    for x, y in [(1349, 3437), (1353, 3438), (1321, 3411), (1325, 3411)]:
        if ok(x, y, .2):
            yield "trees/shrub", x, y, _z(sf, x, y), r.uniform(0, 360), r.uniform(.8, 1.2)