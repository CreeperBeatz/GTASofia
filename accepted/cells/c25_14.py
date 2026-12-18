"""Cell c25_14 (Lozenets North, Sofia): the small things that make the streets usable.

- Café terraces (tables, parasols, planters) in front of the real restaurants and cafes of
  bul. Васил Левски 51-57, Цар Шишман 37-41, Ген. Паренсов 12 and Юрий Венелин 6.
- Market parasols and stalls in front of the "Търговски комплекс Чадърите" on Васил Левски 53.
- Flower beds with kerb edging on the paved plaza of church "Свети Седмочисленици".
- place(): benches on the plaza paving, stone bollards along its street edge, bike racks.

Every candidate spot is checked at run time: never in a traffic lane (ks.roads.in_lane),
never inside a building footprint, never on top of an existing tree/bench/lamp/memorial,
always inside the cell box. Spots that fail are skipped, so the layout follows the real data.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads

CELL = "c25_14"

# ------------------------------------------------------------------ sizes (m)
KERB_W = 0.16          # flower bed kerb width
KERB_H = 0.15          # flower bed kerb height above soil
BED_R = 0.8            # bed corner rounding
TABLE_R = 0.36         # cafe table top radius
TABLE_H = 0.74
CHAIR_S = 0.40         # chair seat square
SEAT_H = 0.44
PARASOL_R = 1.30       # canopy radius
PARASOL_H = 2.40       # pole height
PLANTER = (0.62, 0.62, 0.55)      # planter box w, d, h
STALL = (1.8, 0.8, 0.85)          # market stall table

# muted, sun-faded canvas colours for parasols (nothing saturated)
CANVAS = ("#9c4a33", "#5f6e46", "#46617a", "#a8873d", "#7a5a68")
FLOWERS = ("#8f3b2d", "#c9c2ae", "#6b5a7a", "#b8862f", "#5f7048", "#a04a52")
WOOD = "#8a6f52"
METAL = "#565a5e"

# cafe / restaurant buildings that get a terrace on the pavement in front
CAFES = {
    "w297572887": 2,    # Ген. Паренсов 12, Пицария Парма
    "w297572884": 2,    # бул. Васил Левски 51, La Passione
    "w297572890": 2,    # бул. Васил Левски 53, The holy smokes
    "w297572880": 2,    # бул. Васил Левски 55
    "w297572886": 2,    # бул. Васил Левски 57, Кафе-галерия Synthesis
    "w297515014": 2,    # Цар Шишман 37, The Little Things
    "w458168580": 2,    # Цар Шишман 39, Gentlemen's Roastery Lab
    "w297515005": 1,    # Цар Шишман 39, Мамма Миа (small house)
    "w297515009": 2,    # Цар Шишман 41, Amore Gelati
    "w297624814": 2,    # Юрий Венелин 6, Made in Blue
}
MARKET = "w689056961"   # Търговски комплекс Чадърите

_FOOD = ("cafe", "restaurant", "fast_food", "ice_cream", "bar", "food_court")

_S = {}


def _prep():
    """Per-process caches: surfaces, building union, point obstacles, cell box."""
    if _S: return _S
    sf = surfaces(CELL)
    _S["bld"] = unary_union(sf["building"].geoms) if sf.get("building") is not None and sf["building"].geom_type == "MultiPolygon" else sf.get("building")
    shapely.prepare(_S["bld"])
    _S["box"] = cell_box(CELL).buffer(-1.5)
    pts, trees = [], []
    for kind in ("bench", "light_pole", "memorial", "waste_basket", "waste_disposal", "stop", "bus_stop"):
        for p in D.points.get(kind, []):
            if p["cell"] == CELL: pts.append((p["x"], p["y"]))
    for p in D.points.get("tree", []):
        if p["cell"] == CELL: trees.append((p["x"], p["y"]))
    _S["pts"] = np.array(pts) if pts else np.zeros((0, 2))
    _S["trees"] = np.array(trees) if trees else np.zeros((0, 2))
    _S["used"] = []
    return _S


def _free(x, y, r=0.0, gap=1.8, tree=2.0):
    """A spot we may build on: inside the cell, out of the lanes, out of the buildings,
    clear of existing street furniture, tree trunks and of what we have already placed here."""
    S = _prep()
    if not S["box"].covers(Point(x, y)): return False
    if roads.in_lane(x, y, margin=0.45 + r): return False
    if S["bld"].distance(Point(x, y)) < 0.25 + r: return False
    for K, extra in (("pts", 1.2), ("trees", tree)):
        A = S[K]
        if len(A) and float(np.hypot(A[:, 0] - x, A[:, 1] - y).min()) < extra + r: return False
    for u, v in S["used"]:
        if math.hypot(u - x, v - y) < gap: return False
    return True


def _use(x, y): _prep()["used"].append((x, y))


def _facade_pt(b, poi, out=0.0):
    """Point `out` metres in front of the wall the POI sits on."""
    ring = b["ring"]; i = poi["edge"] % len(ring)
    p0 = np.array(ring[i], float); p1 = np.array(ring[(i + 1) % len(ring)], float)
    d = p1 - p0; L = float(np.hypot(*d))
    if L < 0.1: return None
    d /= L; n = np.array([d[1], -d[0]])               # right of travel = outward for a ccw ring
    mid = p0 + d * min(poi.get("at") or L / 2, L - 0.01)
    if shapely.contains(_prep()["bld"], Point(*(mid + n * 0.4))): n = -n   # sanity: normal really points away
    return mid + n * (0.15 + out), d, n


# ------------------------------------------------------------------ pieces
def _table(m, x, y, z, r, col):
    m.revolve("plastic", [(0.0, 0.0), (0.16, 0.0), (0.05, 0.03), (0.045, TABLE_H - 0.03),
                          (r, TABLE_H - 0.02), (r, TABLE_H), (0.0, TABLE_H)],
              (x, y, z), sides=10, color=col)


def _chair(m, x, y, z, ang, col):
    a = math.radians(ang); c, s = math.cos(a), math.sin(a)
    m.box("plastic", (x, y, z + SEAT_H - 0.02), (CHAIR_S, CHAIR_S, 0.04), rot=ang, color=col)
    for u, v in ((-0.16, -0.16), (0.16, -0.16), (0.16, 0.16), (-0.16, 0.16)):
        m.box("plastic", (x + u * c - v * s, y + u * s + v * c, z + (SEAT_H - 0.04) / 2), (0.03, 0.03, SEAT_H - 0.04), rot=ang, color=col)
    m.box("plastic", (x - 0.17 * c, y - 0.17 * s, z + SEAT_H + 0.19), (0.05, CHAIR_S, 0.38), rot=ang, color=col)


def _parasol(m, x, y, z, r, col, tilt=0.0):
    m.tube("metal_dark", [(x, y, z), (x, y, z + PARASOL_H + 0.05)], 0.025, 6, METAL)
    prof = [(0.0, PARASOL_H + 0.10)]
    for k in range(1, 5):
        prof.append((r * k / 4, PARASOL_H + 0.10 - 0.46 * (k / 4) ** 1.6))
    prof.append((r, PARASOL_H - 0.42))
    m.revolve("fabric", prof, (x, y, z), sides=10, color=col)


def _planter(m, x, y, z, col_bush):
    w, d, h = PLANTER
    m.box("plaster", (x, y, z + h / 2), (w, d, h), color="#a89880")
    m.revolve("flat", [(0.0, 0.0), (0.26, 0.02), (0.30, 0.18), (0.20, 0.34), (0.0, 0.40)],
              (x, y, z + h - 0.02), sides=8, color=col_bush)


def _terrace(m, b, poi, k):
    """A small cafe terrace: 1-2 round tables with chairs, a parasol, planters at the ends.
    The spot is searched on a short spiral around the POI's facade point, nearest-to-outward first,
    so a terrace still appears when an annex or a narrow lane blocks the straight-ahead spot."""
    S = _prep(); r = rng(b["id"], "terrace", poi.get("name") or k)
    hit = _facade_pt(b, poi, out=0.0)
    if hit is None: return
    mid, d, n = hit
    na = math.degrees(math.atan2(n[1], n[0]))
    spot = None
    for rad in (2.4, 3.1, 3.9, 4.8):
        angs = sorted(range(0, 360, 30), key=lambda a: abs(((a - na + 180) % 360) - 180))
        for a in angs:
            x, y = mid[0] + math.cos(math.radians(a)) * rad, mid[1] + math.sin(math.radians(a)) * rad
            if _free(x, y, r=0.65, gap=2.2): spot = (x, y); break
        if spot: break
    if spot is None: return
    px, py = spot
    z = float(ground(px, py))
    ang = math.degrees(math.atan2(d[1], d[0]))
    ntab = max(1, min(k, 2))
    offs = [0.0] if ntab == 1 else [-1.15, 1.15]
    for j, u in enumerate(offs):
        tx, ty = px + d[0] * u, py + d[1] * u
        if not _free(tx, ty, r=0.9, gap=1.4): continue
        _use(tx, ty)
        _table(m, tx, ty, z, TABLE_R, "#d8d2c4")
        for sgn in (-1, 1):                          # chairs on both sides of the table, facing it
            for axis in (n, d):
                cx, cy = tx + axis[0] * 0.62 * sgn, ty + axis[1] * 0.62 * sgn
                if not _free(cx, cy, r=0.3, gap=0.5): continue
                _chair(m, cx, cy, z, math.degrees(math.atan2(-axis[1], -axis[0])) + 8 * sgn, "#7d7466")
                break
        if j == 0 and r.random() < 0.75:
            _parasol(m, tx, ty, z, PARASOL_R * r.uniform(0.9, 1.05), CANVAS[r.randrange(len(CANVAS))])
    for u in (-2.2, 2.2):
        bx, by = px + d[0] * u, py + d[1] * u
        if _free(bx, by, r=0.5, gap=1.0) and r.random() < 0.85:
            _use(bx, by)
            _planter(m, bx, by, z, "#5f7048" if r.random() < 0.7 else "#6d7a4a")


# ------------------------------------------------------------------ market
def _market(m):
    b = D.by_id[MARKET]; r = rng(MARKET, "market")
    cx, cy = b["centre"]
    best = None
    for ang in range(0, 360, 30):
        a = math.radians(ang)
        for out in (3.2, 4.4, 5.6, 6.8):
            x, y = cx + math.cos(a) * out, cy + math.sin(a) * out
            if _free(x, y, r=1.0, gap=2.6): best = (x, y, math.degrees(a)); break
        if best: break
    if best is None: return
    x0, y0, along = best
    a = math.radians(along + 90)                    # row direction, across the street front
    d = np.array([math.cos(a), math.sin(a)])
    z = float(ground(x0, y0))
    for j, u in enumerate((-2.3, 0.0, 2.3)):
        x, y = x0 + d[0] * u, y0 + d[1] * u
        if not _free(x, y, r=1.2, gap=2.0): continue
        _use(x, y)
        _parasol(m, x, y, z, 1.45, CANVAS[(j + 1) % len(CANVAS)])
        sx, sy = x + math.cos(math.radians(along)) * 0.9, y + math.sin(math.radians(along)) * 0.9
        if _free(sx, sy, r=0.9, gap=1.2):
            w, dd, h = STALL
            m.box("wood", (sx, sy, z + h - 0.03), (dd, w, 0.06), rot=along, color=WOOD)
            for u2, v2 in ((-0.3, -0.75), (0.3, -0.75), (0.3, 0.75), (-0.3, 0.75)):
                m.box("wood", (sx + u2 * math.cos(math.radians(along)) - v2 * math.sin(math.radians(along)),
                               sy + u2 * math.sin(math.radians(along)) + v2 * math.cos(math.radians(along)),
                               z + (h - 0.06) / 2), (0.05, 0.05, h - 0.06), rot=along, color="#6e5a44")
            for k in range(3):                      # crates of produce under the light
                m.box("flat", (sx, sy, z + h + 0.10 + 0.001 * k), (0.5, 0.5, 0.2), rot=along + 8 * k,
                      color=("#7a4a2c", "#5f6e46", "#8a7a3a")[k])


# ------------------------------------------------------------------ flower beds
def _bed(m, cx, cy, lx, ly):
    r = rng("c25_14", "bed", cx, cy)
    shape = sbox(cx - lx / 2, cy - ly / 2, cx + lx / 2, cy + ly / 2).buffer(BED_R, join_style=1)
    z = float(ground(cx, cy))
    outer = shape.buffer(KERB_W, join_style=1)
    hole = list(shape.exterior.coords)[:-1]
    m.prism("kerb", list(outer.exterior.coords)[:-1], z - 0.12, z + KERB_H, holes=[hole], color="#b6ae9e")
    m.polygon("soil", hole, lambda xs, ys: ground(xs, ys) + 0.06)
    # clumps of flowers and low shrubs, deterministic
    for _ in range(max(8, int(shape.area * 2.0))):
        x, y = _in_shape(shape, r)
        h = r.uniform(0.20, 0.42); rad = r.uniform(0.22, 0.40)
        col = r.choice(FLOWERS) if r.random() < 0.62 else "#5f7048"
        m.revolve("flat", [(0.0, 0.0), (rad * 0.8, 0.02), (rad, h * 0.55), (rad * 0.55, h * 0.9), (0.0, h)],
                  (x, y, z + 0.04), sides=7, color=col, smooth=False)


def _find_beds(m, n=3):
    """Rounded beds on the church plaza paving, where there is room between the benches and trees."""
    S = _prep(); r = rng(CELL, "beds")
    got = 0
    for cx in np.arange(3208, 3250, 3.5):
        for cy in np.arange(1363, 1398, 3.5):
            if got >= n: break
            lx, ly = r.choice((5.5, 4.5, 6.5)), 1.7
            if _free(cx, cy, r=1.0, gap=5.0, tree=2.4):
                _use(cx, cy); _bed(m, float(cx), float(cy), lx, ly); got += 1
    return got


def _in_shape(shape, r):
    x0, y0, x1, y1 = shape.bounds
    for _ in range(40):
        x, y = r.uniform(x0, x1), r.uniform(y0, y1)
        if shape.contains(Point(x, y)): return x, y
    return shape.representative_point().coords[0]


# ------------------------------------------------------------------ entry points
def build(cell, m, lod):
    if cell != CELL or lod > 0: return m
    _market(m)                                      # first: it owns the little market court
    for bid, k in CAFES.items():
        b = D.by_id.get(bid)
        if b is None or b["cell"] != CELL: continue
        pois = [p for p in (b["pois"] or []) if p["kind"].split("=")[-1] in _FOOD]
        for i, poi in enumerate(pois[:2]):
            _terrace(m, b, poi, k)
    _find_beds(m)
    return m


def place(cell):
    """(name, x, y, z, rot_deg, scale) — benches on the plaza paving, bollards at its edge, bike racks."""
    if cell != CELL: return
    S = _prep(); r = rng(CELL, "place")
    path = surfaces(CELL).get("path_paved")
    # benches: on the church plaza paving, away from the ones the furniture module already put on the grass
    if path is not None:
        P = path.buffer(-0.4)
        spots = []
        x0, y0, x1, y1 = P.bounds
        for gx in np.arange(x0, x1, 3.0):
            for gy in np.arange(y0, y1, 3.0):
                c = Point(gx + 1.5, gy + 1.5)
                if P.contains(c) and _free(c.x, c.y, r=0.8, gap=6.0): spots.append((c.x, c.y))
        for x, y in spots[:5]:
            _use(x, y)
            yield ("furniture/bench", x, y, float(ground(x, y)), r.uniform(0, 360), 1.0)
    # stone bollards: guard the plaza edge next to Цар Шишман
    for x in np.arange(3206, 3252, 4.0):
        y = 1359.6
        if _free(x, y, r=0.3, gap=1.2):
            _use(x, y)
            yield ("furniture/bollard_stone", float(x), y, float(ground(x, y)), 0.0, 1.0)
    # bike racks by the Васил Левски shops and the Парма courtyard
    for x, y, rot in ((3350.0, 1240.0, 0), (3341.0, 1281.5, 90), (3346.0, 1238.5, 0)):
        if _free(x, y, r=0.8, gap=1.5):
            _use(x, y)
            yield ("furniture/bike_rack", x, y, float(ground(x, y)), rot, 1.0)