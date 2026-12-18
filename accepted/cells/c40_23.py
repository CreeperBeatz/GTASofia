"""c40_23 - the Сухата река sports quarter: Т-Маркет shop block (бл.55), the 1965 dorm,
warehouse, sports hall, stadium building and the last village houses along Перловска река.

Hand-made details on top of the shared ground modules:
  - worn desire-lines (dirt) from every building front towards the nearest paved path
  - a worn concrete apron in front of the market and the dorm entrance
  - benches and bins where people actually stand (market, dorm, bus stop side)
"""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

def _clip(g, box):
    return g.intersection(box) if g is not None and not g.is_empty else g

SOIL_TINT = ["#cdd2d6", "#c2c7ca", "#d7dadb"]          # dirt tints: worn earth, only slightly cooled
PAD_COL = ["#c6c2b7", "#beb9ae", "#c9c5ba"]            # worn entrance paving
DORM, MARKET = "w269171442", "r6658919"

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "parking": 0.0, "carriageway": 0.0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


def _cls(S, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = S.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in S.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
    return None


def _doors(b):
    """(x, y, nx, ny) 1.2 m out from the wall for every mapped entrance; ring is CCW."""
    R = b.ring
    out = []
    for en in b.get("entrances") or []:
        i, at = en.get("edge"), en.get("at")
        if i is None or at is None or not isinstance(i, int) or i >= len(R): continue
        p, q = R[i], R[(i + 1) % len(R)]
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy)
        if L < 0.5 or at > L: continue
        t = at / L
        nx, ny = dy / L, -dx / L
        out.append((p[0] + dx * t + nx * 1.2, p[1] + dy * t + ny * 1.2, nx, ny))
    return out


def _front(b, paved):
    """the point of the outline closest to the paved network + its outward normal"""
    if paved is None or paved.is_empty: return None
    best, bd = None, 1e18
    R = b.ring
    for i in range(len(R)):
        p, r = R[i], R[(i + 1) % len(R)]
        seg = LineString([p, r])
        d = paved.distance(seg)
        if d < bd:
            bd = d
            w = nearest_points(paved, seg)[1]
            t = nearest_points(seg, paved)[1]
            best = (t.x, t.y, w, d, i)
    if best is None or bd > 60: return None
    x, y, w, d, i = best
    p, r = R[i], R[(i + 1) % len(R)]
    dx, dy = r[0] - p[0], r[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    nx, ny = dy / L, -dx / L
    if (w.x - x) * nx + (w.y - y) * ny < 0: nx, ny = -nx, -ny     # normal towards the path
    return x + nx * 1.2, y + ny * 1.2, nx, ny, d


def _desire_lines(m, cell, S, r, box):
    parts = [S.get(k) for k in ("path_paved", "pavement") if S.get(k) is not None]
    parts = [p for p in parts if not p.is_empty]
    if not parts: return
    target = shapely.union_all(parts)
    road = S.get("carriageway")
    for b in D.in_cell("buildings", cell):
        if b.get("kind") in ("warehouse", "garages", "grandstand"): continue
        doors = _doors(b) or ([_front(b, target)] if _front(b, target) else [])
        for f in doors:
            x, y, nx, ny = f[0], f[1], f[2], f[3]
            q = nearest_points(Point(x, y), target)[1]
            d = math.hypot(q.x - x, q.y - y)
            if not (2.0 < d < 50): continue
            rib = LineString([(x, y), (q.x, q.y)]).buffer(0.5 + 0.3 * r.random(),
                                                     cap_style=2, join_style=2)
            if road is not None and not road.is_empty:
                rib = rib.difference(road.buffer(0.4))
            rib = _clip(rib, box)
            for p in shapely.get_parts(rib):
                if p.geom_type != "Polygon" or p.area < 0.6: continue
                if not p.intersects(Point(x, y).buffer(1.4)): continue
                m.drape("soil", p, 0.10, 4, r.choice(SOIL_TINT))


def _pads(m, cell, S, r, box):
    """worn paving pads in front of the market and the dorm"""
    parts = [S.get(k) for k in ("path_paved", "pavement") if S.get(k) is not None]
    parts = [p for p in parts if not p.is_empty]
    have = shapely.union_all(parts) if parts else None
    for b in D.in_cell("buildings", cell):
        if b["id"] not in (DORM, MARKET): continue
        f = _front(b, have) if have is not None else None
        if f is None: continue
        x, y, nx, ny = f[0], f[1], f[2], f[3]
        tx, ty = -ny, nx
        w = 4.0 if b["id"] == MARKET else 2.6
        ring = [(x + tx * u + nx * v, y + ty * u + ny * v)
                for u, v in ((-w, -1.4), (w, -1.4), (w, 1.0), (-w, 1.0))]
        pad = shapely.Polygon(ring)
        if have is not None: pad = pad.difference(have.buffer(0.05))
        pad = _clip(pad, box)
        for p in shapely.get_parts(pad):
            if p.geom_type == "Polygon" and p.area > 0.8:
                m.drape("paving_slab", p, 0.13, 4, r.choice(PAD_COL))


def build(cell, m, lod):
    S = surfaces(cell)
    box = cell_box(cell).buffer(1.5)
    if lod == 0:
        _desire_lines(m, cell, S, rng(cell, "detail"), box)
        _pads(m, cell, S, rng(cell, "pad"), box)
    else:
        _desire_lines(m, cell, S, rng(cell, "detail1"), box)


# ------------------------------------------------------------------ props
def place(cell):
    S = surfaces(cell)
    parts = [S.get(k) for k in ("path_paved", "pavement") if S.get(k) is not None]
    parts = [p for p in parts if not p.is_empty]
    paved = shapely.union_all(parts) if parts else None

    def spot(x, y, want):
        for off in (0.0, 0.6, 1.2, 1.8, 2.4):
            for a in range(0 if off == 0 else 8):
                xx = x + off * math.cos(a * math.pi / 4)
                yy = y + off * math.sin(a * math.pi / 4)
                c = _cls(S, xx, yy)
                if c in want and not RO.in_lane(xx, yy, .25):
                    return xx, yy, float(ground(xx, yy)) + _DZ.get(c, 0.06)
        return None

    for b in D.in_cell("buildings", cell):
        rb = rng(b["id"], "furn")
        doors = _doors(b)
        if not doors:
            f = _front(b, paved) if paved is not None else None
            if f is None: continue
            doors = [(f[0], f[1], f[2], f[3])]
        x, y, nx, ny = doors[0]
        rot = math.degrees(math.atan2(ny, nx)) + rb.uniform(-5, 5)
        if b["id"] in (MARKET, DORM):
            # a couple of benches and bins at the two public buildings
            for k, off in enumerate((2.0, 3.2)):
                s = spot(x + nx * off, y + ny * off, ("pavement", "path_paved", "grass", "yard", "parking"))
                if s: yield "furniture/bench_iron", s[0], s[1], s[2], rot, 0.95 + 0.1 * rb.random()
            for off in (1.2, 2.2):
                s = spot(x + nx * off, y + ny * off, ("pavement", "path_paved", "grass", "yard"))
                if s: yield "furniture/bin_steel", s[0], s[1], s[2], rot, 1.0
        elif b.get("kind") in ("house", "apartments", "retail", "service", "office", "dormitory"):
            s = spot(x + nx * 1.3, y + ny * 1.3, ("pavement", "path_paved", "grass", "yard"))
            if s: yield "furniture/bin_steel", s[0], s[1], s[2], rot, 1.0