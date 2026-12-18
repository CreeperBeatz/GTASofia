"""Cell c32_14 — Sredets East, Sofia (Цар Иван Асен II / Ивац войвода / Светослав Тертер).

Dense 1920-50s quarter: brick apartment rows, lime-plastered villas, garages at the
Момчил войвода end, the Милосърдие hospital and a corner bar ("Баш бар").

Details the shared modules leave empty, from the map data of this cell:
  * the terrace of the bar on Цар Иван Асен II 31 (tables, chairs, parasol, board),
  * the forecourt of the Милосърдие hospital: paving, parking bays, an entrance sign,
  * paved plazas around the two memorials (Иван Батаклиев, проф. Ничев),
  * worn dirt paths + clothes lines across the courtyard gaps behind the rows,
  * concrete aprons, a barrel and tyre stacks at the garages,
  * planters beside a few ground-floor shop entrances.

lod 0: everything.  lod 1: the flat pads only (forecourt, aprons, plazas).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, kit, roads

CELL = "c32_14"

# ---- colours (muted, sun-faded) ------------------------------------------------
CONC = "#a5a196"          # courtyard / forecourt concrete
CONC_D = "#948f85"
LINE_W = "#c6c3b9"        # worn parking-bay paint
DIRT = "#9c8b6e"          # worn dirt path
WOOD = "#8a7355"
METAL = "#7d8388"
POST = "#6f7570"
BOARD = "#b5b0a4"
WHITE = "#d9d5c9"
RED = "#a84a36"
CLOTH = ["#a8564a", "#5b7d9a", "#c2b055", "#7a8f6a", "#a09498", "#8a6a42"]

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


# ---- small helpers (copied, this file stands alone) ----------------------------
def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
    return None


def _z(sf, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0)


def _frame(b, i):
    """(p, unit dir d, outward normal n, length) of outline edge i."""
    ring = b.ring
    p = np.array(ring[i], float); q = np.array(ring[(i + 1) % len(ring)], float)
    d = q - p; L = float(np.hypot(*d))
    if L < 1e-6: return p, np.array([1.0, 0.0]), np.array([0.0, 1.0]), 0.0
    d /= L
    n = np.array(b.edges[i]["normal"], float)
    n = n / max(1e-9, float(np.hypot(*n)))
    return p, d, n, L


def _at(b, i, u, off):
    """point off metres outwards from edge i, u metres along it"""
    p, d, n, L = _frame(b, i)
    return p + d * u + n * off


def _rot_to(fx, fy, tx, ty):
    """yaw (deg) so that a prop facing +x looks from (fx,fy) at (tx,ty)"""
    return math.degrees(math.atan2(ty - fy, tx - fx))


def _free(sf, x, y, margin=.3):
    """standing somewhere sensible: not in a lane, not inside a building"""
    c = _cls(sf, x, y)
    if c in _BLOCK: return False
    return not roads.in_lane(x, y, margin)


def _bld(cell, bid):
    for b in D.buildings:
        if b.id == bid: return b
    return None


# ===============================================================================
#  build
# ===============================================================================
def build(cell, m, lod):
    if lod > 1: return
    sf = surfaces(cell)
    pads = (lod == 1)

    _hospital(m, sf, lod, pads)                  # Милосърдие forecourt + parking bays
    for p in D.points.get("memorial", []):       # paved plazas round the memorials
        if p.get("cell") != CELL: continue
        _plaza(m, sf, p["x"], p["y"], pads)
    if pads: return
    _gaps(m, sf, lod)                            # worn paths + clothes lines
    _garages(m, sf, lod)                         # aprons, barrel, tyres
    _shop_planters(m, sf, lod)                   # planters by shop entrances


# ------------------------------------------------------------------ hospital
def _hospital(m, sf, lod, pads):
    b = _bld(CELL, "w286616879")
    if b is None: return
    ie = b.main_edge()["i"]                  # entrance side (canopy, steps from arch/public);
    p, d, n, L = _frame(b, ie)               # a detached house stands 3.4 m off this face, so the
    g = Polygon([_at(b, ie, 0.0, 0.9), _at(b, ie, L, 0.9),
                 _at(b, ie, L, 3.1), _at(b, ie, 0.0, 3.1)])
    m.drape("concrete", g, 0.09, color=CONC)          # entrance only gets a shallow service pad
    is_ = 2                                   # the street front is edge 2 (Светослав Тертер, 10.5 m)
    p2, d2, n2, L2 = _frame(b, is_)
    g2 = Polygon([_at(b, is_, -0.5, 0.9), _at(b, is_, L2 + 0.5, 0.9),
                  _at(b, is_, L2 + 0.5, 7.0), _at(b, is_, -0.5, 7.0)])
    m.drape("concrete", g2, 0.09, color=CONC)
    if pads: return
    # five parking bays on the street side, worn paint lines
    ie = is_
    p, d, n, L = p2, d2, n2, L2
    for k in range(3):
        u0 = 0.8 + k * 2.5
        for u in (u0, u0 + 2.3):
            a = _at(b, ie, u, 1.2); c = _at(b, ie, u, 6.2)
            t = np.array([-d[1], d[0]]) * 0.055
            za, zc = float(ground(a[0], a[1])) + .11, float(ground(c[0], c[1])) + .11
            m.quad("marking", (a[0] - t[0], a[1] - t[1], za), (a[0] + t[0], a[1] + t[1], za),
                   (c[0] + t[0], c[1] + t[1], zc), (c[0] - t[0], c[1] - t[1], zc), LINE_W)
    # entrance sign on the street side (Светослав Тертер), edge 2
    i2 = 2
    p2, d2, n2, L2 = _frame(b, i2)
    if L2 > 3:
        t = _at(b, i2, 0.6, 8.3)                # by the pavement, clear of the bays
        if _free(sf, t[0], t[1]):
            z = float(ground(t[0], t[1]))
            m.tube("metal", [(t[0], t[1], z), (t[0], t[1], z + 2.5)], 0.045, 6, POST)
            a = math.radians(_rot_to(t[0], t[1], p2[0] + d2[0] * L2 / 2, p2[1] + d2[1] * L2 / 2) + 90)
            s, c = math.sin(a), math.cos(a)
            w, h = 0.45, 0.35
            zb, zt = z + 1.7, z + 1.7 + h
            m.quad("plastic", (t[0] - s * w, t[1] + c * w, zb), (t[0] + s * w, t[1] - c * w, zb),
                   (t[0] + s * w, t[1] - c * w, zt), (t[0] - s * w, t[1] + c * w, zt), WHITE)
            # red cross on the face: vertical bar + horizontal bar, 1 cm proud
            o = 0.012
            zh = z + 1.7 + h / 2                        # board centre height
            ox, oy = n2[0] * o, n2[1] * o
            bw, bh = 0.07, 0.16                         # half-width / half-height of the bars
            m.quad("plastic", (t[0] - s * bw + ox, t[1] + c * bw + oy, zh - bh),
                   (t[0] + s * bw + ox, t[1] - c * bw + oy, zh - bh),
                   (t[0] + s * bw + ox, t[1] - c * bw + oy, zh + bh),
                   (t[0] - s * bw + ox, t[1] + c * bw + oy, zh + bh), RED)
            m.quad("plastic", (t[0] - s * bh + ox, t[1] + c * bh + oy, zh - bw),
                   (t[0] + s * bh + ox, t[1] - c * bh + oy, zh - bw),
                   (t[0] + s * bh + ox, t[1] - c * bh + oy, zh + bw),
                   (t[0] - s * bh + ox, t[1] + c * bh + oy, zh + bw), RED)


# ------------------------------------------------------------------ memorials
def _plaza(m, sf, x, y, pads):
    # shrink the plaza until it clears every neighbouring footprint
    polys = [Polygon(b.ring) for b in D.buildings if b.cell == CELL]
    rad = 3.4
    for _ in range(3):
        ring = [(x + rad * math.cos(a), y + rad * math.sin(a)) for a in
                [2 * math.pi * k / 20 for k in range(20)]]
        if not any(p.intersects(Polygon(ring)) for p in polys): break
        rad -= 0.6
    else:
        return
    m.drape("concrete", Polygon(ring), 0.09, color=CONC)
    if pads: return
    # a darker inner ring, 2 cm proud of the plaza
    ring2 = [(x + (rad - .5) * math.cos(a), y + (rad - .5) * math.sin(a)) for a in
             [2 * math.pi * k / 20 for k in range(20)]]
    ring1 = [(x + (rad - .62) * math.cos(a), y + (rad - .62) * math.sin(a)) for a in
             [2 * math.pi * k / 20 for k in range(20)]]
    for k in range(20):
        k2 = (k + 1) % 20
        za = float(ground(ring1[k][0], ring1[k][1])) + .11
        zb = float(ground(ring2[k][0], ring2[k][1])) + .11
        m.quad("concrete", (ring1[k][0], ring1[k][1], za), (ring2[k][0], ring2[k][1], zb),
               (ring2[k2][0], ring2[k2][1], zb), (ring1[k2][0], ring1[k2][1], za), CONC_D)
    for k in (3, 11):                              # two planter boxes at the plaza edge
        a = 2 * math.pi * k / 20 + 0.3
        px, py = x + (rad - .9) * math.cos(a), y + (rad - .9) * math.sin(a)
        if not _free(sf, px, py): continue
        z = float(ground(px, py))
        rot = math.degrees(a)
        m.box("concrete", (px, py, z + 0.22), (1.1, 0.45, 0.44), rot, CONC_D)
        kit.add(m, "tree/shrub", 1, (px, py, z + 0.44), rot)


# ------------------------------------------------------------------ courtyards
def _gaps(m, sf, lod):
    """worn paths across the narrow gaps behind the rows + a clothes line in one yard"""
    bs = [b for b in D.buildings if b.cell == CELL and b.area > 50]
    polys = {b.id: Polygon(b.ring) for b in bs}
    gaps = []
    for ia in range(len(bs)):
        for ib in range(ia + 1, len(bs)):
            pa, pc = polys[bs[ia].id], polys[bs[ib].id]
            dist = pa.distance(pc)
            if dist < 2.2 or dist > 9.0: continue
            q = nearest_points(pa, pc)
            qa, qc = np.array([q[0].x, q[0].y]), np.array([q[1].x, q[1].y])
            gaps.append((dist, qa, qc, rng(q[0].x, q[1].y, "gap").random()))
    gaps.sort(key=lambda g: -g[3])
    n = 0
    for dist, qa, qc, rr in gaps:
        if n >= 7: break
        mx, my = (qa[0] + qc[0]) / 2, (qa[1] + qc[1]) / 2
        if _cls(sf, mx, my) in ("pavement", "path_paved", "carriageway"): continue
        if not _free(sf, mx, my): continue
        dd = np.array([qc[0] - qa[0], qc[1] - qa[1]]); dd /= max(1e-9, float(np.hypot(*dd)))
        side = np.array([-dd[1], dd[0]])
        # worn path across the slot: a straight strip, pulled 0.5 m off both walls
        a = qa + dd * 0.5; c = qc - dd * 0.5
        m.drape("soil", Polygon([a + side * .45, c + side * .45, c - side * .45, a - side * .45]),
                0.09, color=DIRT)
        n += 1
        if rr < 0.55: continue                      # clothes line in the slot, along the row
        ax = np.array([mx, my]) + side * 3.2; bx = np.array([mx, my]) - side * 3.2
        if _cls(sf, ax[0], ax[1]) not in ("yard", "grass", "bare", None): continue
        if _cls(sf, bx[0], bx[1]) not in ("yard", "grass", "bare", None): continue
        za, zb = float(ground(ax[0], ax[1])), float(ground(bx[0], bx[1]))
        m.tube("metal", [(ax[0], ax[1], za), (ax[0], ax[1], za + 1.9)], 0.03, 6, POST)
        m.tube("metal", [(bx[0], bx[1], zb), (bx[0], bx[1], zb + 1.9)], 0.03, 6, POST)
        m.tube("metal", [(ax[0], ax[1], za + 1.85), (bx[0], bx[1], zb + 1.85)], 0.012, 4, METAL)
        for k in range(3):                          # hung laundry
            t = 0.25 + 0.25 * k
            hx = ax[0] + (bx[0] - ax[0]) * t; hy = ax[1] + (bx[1] - ax[1]) * t
            hz = za + (zb - za) * t + 1.82
            w = 0.55 + 0.2 * rng(hx, hy, "cloth").random()
            h = 0.75 + 0.3 * rng(hx, hy, "cloth2").random()
            sw = side * w / 2
            m.quad("fabric", (hx - sw[0], hy - sw[1], hz), (hx + sw[0], hy + sw[1], hz),
                   (hx + sw[0] + dd[0] * .06, hy + sw[1] + dd[1] * .06, hz - h),
                   (hx - sw[0] + dd[0] * .06, hy - sw[1] + dd[1] * .06, hz - h),
                   CLOTH[int(rng(hx, hy, "col").random() * len(CLOTH)) % len(CLOTH)])


# ------------------------------------------------------------------ garages
def _garages(m, sf, lod):
    for bid in ("w678180176", "w678180177", "w328411984"):
        b = _bld(CELL, bid)
        if b is None: continue
        ie = min(range(len(b.edges)), key=lambda i: b.edges[i].get("road_dist") or 999)
        p, d, n, L = _frame(b, ie)
        if L < 2: continue
        g = Polygon([_at(b, ie, 0.1, 0.15), _at(b, ie, L - 0.1, 0.15),
                     _at(b, ie, L - 0.1, 1.9), _at(b, ie, 0.1, 1.9)])
        m.drape("concrete", g, 0.09, color=CONC_D)
        if lod: continue
        r = rng(bid, "garage")
        u = 0.7 if r.random() < .5 else L - 0.7
        t = _at(b, ie, u, 1.2)
        if _free(sf, t[0], t[1]):
            z = float(ground(t[0], t[1]))
            m.revolve("metal", [(0.0, 0.0), (0.30, 0.0), (0.30, 0.85), (0.0, 0.85)],
                      (t[0], t[1], z), 8, r.choice(["#7d6b55", "#6e7a72", "#8a8f8c"]))
        u2 = L - 0.7 if u < 1 else 0.7
        t2 = _at(b, ie, u2, 1.3)
        if _free(sf, t2[0], t2[1]):
            z = float(ground(t2[0], t2[1]))
            for k in range(2 + int(r.random() * 2)):
                m.revolve("rubber", [(0.0, 0.0), (0.36, 0.0), (0.36, 0.22), (0.0, 0.22)],
                          (t2[0], t2[1], z + k * 0.23), 10, "#3c3c3a")


# ------------------------------------------------------------------ shops
def _shop_planters(m, sf, lod):
    made = 0
    for b in D.buildings:
        if b.cell != CELL or made >= 4: continue
        for poi in b.pois or []:
            if not poi.get("kind", "").startswith("shop="): continue
            if (poi.get("level") or 0) != 0: continue
            i = poi.get("edge")
            if i is None or i >= len(b.edges): continue
            e = b.edges[i]
            if not e.get("road") or (e.get("road_dist") or 99) > 25: continue
            p, d, n, L = _frame(b, i)
            if not (1.2 < poi["at"] < L - 1.2): continue
            r = rng(b.id, "planter")
            s = 1.35 if r.random() < .5 else -1.35
            t = _at(b, i, poi["at"] + s, 1.4)
            if not _free(sf, t[0], t[1]): continue
            z = float(ground(t[0], t[1]))
            rot = math.degrees(math.atan2(n[1], n[0]))
            m.box("concrete", (t[0], t[1], z + 0.21), (1.05, 0.42, 0.42), rot, CONC_D)
            kit.add(m, "tree/shrub", min(lod, 1), (t[0], t[1], z + 0.42), rot)
            made += 1
            break


# ===============================================================================
#  place: props the kit instancing already knows
# ===============================================================================
def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "place")
    placed = []

    # benches: one or two facing each memorial
    for p in D.points.get("memorial", []):
        if p.get("cell") != CELL: continue
        x, y = p["x"], p["y"]
        for a in (0.6, 2.6):
            bx, by = x + 2.5 * math.cos(a), y + 2.5 * math.sin(a)
            if not _free(sf, bx, by): continue
            yield "furniture/bench_iron", bx, by, _z(sf, bx, by), _rot_to(bx, by, x, y) + r.uniform(-6, 6), 1.0

    # two benches on the hospital street-side forecourt, facing the wall
    b = _bld(cell, "w286616879")
    if b is not None:
        ie = 2
        p, d, n, L = _frame(b, ie)
        for u in (2.0, L - 2.0):
            t = _at(b, ie, u, 4.5)
            e = _at(b, ie, u, 1.0)
            if not _free(sf, t[0], t[1]): continue
            yield "furniture/bench", t[0], t[1], _z(sf, t[0], t[1]), _rot_to(t[0], t[1], e[0], e[1]), 1.0

    # benches under three street trees
    roads_line = [LineString(rr["pts"]) for rr in D.in_cell("roads", cell)
                  if rr.get("kind") in ("primary", "secondary", "tertiary", "residential")]
    trees = sorted([p for p in D.points.get("tree", []) if p.get("cell") == CELL],
                   key=lambda p: (p["x"] // 60, p["y"] // 60))
    taken = 0
    for t in trees[::7]:
        if taken >= 3: break
        x, y = t["x"], t["y"]
        if _cls(sf, x, y) not in ("grass", "yard", "bare", None): continue
        if not roads_line: continue
        near = min(roads_line, key=lambda L: L.distance(Point(x, y)))
        if near.distance(Point(x, y)) > 12: continue
        q = near.interpolate(near.project(Point(x, y)))
        dd = np.array([q.x - x, q.y - y]); dd /= max(1e-9, float(np.hypot(*dd)))
        bx, by = x + dd[0] * 1.7, y + dd[1] * 1.7
        if not _free(sf, bx, by): continue
        yield "furniture/bench_iron", bx, by, _z(sf, bx, by), _rot_to(bx, by, x, y), 0.95
        taken += 1

    # waste containers at three yard corners, away from each other
    made = 0
    for p in D.points.get("tree", []):
        if made >= 3: break
        if p.get("cell") != CELL: continue
        x, y = p["x"], p["y"]
        if _cls(sf, x, y) not in ("yard", "grass"): continue
        bx, by = x + 1.5, y - 1.5
        if not _free(sf, bx, by, .5): continue
        if any(math.dist((bx, by), o) < 12 for o in placed): continue
        placed.append((bx, by))
        yield "furniture/container_green", bx, by, _z(sf, bx, by), r.uniform(0, 360), 1.0
        made += 1