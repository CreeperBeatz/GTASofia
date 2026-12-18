"""c17_39 — streets and courtyards: the Ген. Никола Жеков tram boulevard with its stops,
Sloboda 6-floor blocks (1964-65) S, the 12-floor бл.401 tower and the 10-floor tower E,
dm and the customer parking SE, the big playground area (equipped automatically — left
alone here), old village houses NE.
Filled here (lod 0 only): worn gravel paths door -> pavement, benches by the tram
stops and the playground, clothes lines in the village gardens, bins at the entrances.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- helpers (the same small set is copied into every cell file) ----------------
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06, "bare": .06,
      "playground": .06, "pitch": .06, "flowerbed": .06, "parking": .0,
      "industrial": .0, "cut": .0}
BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
SOFT = ("grass", "yard", "bare")

def _cls(sf, x, y):
    pt = Point(x, y)
    for k in BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in BLOCK and g is not None and shapely.covers(g, pt): return k
    return None

def _z(sf, x, y):
    return float(ground(x, y)) + DZ.get(_cls(sf, x, y), .06)

def _doors(cell):
    """Front-door points of the big buildings: middle of the longest free edge,
    pushed 1.4 m out. Returns (id, x, y, outward angle deg, kind)."""
    out = []
    for b in D.in_cell("buildings", cell):
        if b["levels"] < 3 and b["kind"] not in ("school", "temple"): continue
        es = [e for e in b.get("edges", ()) if e.get("party", 0) < .5] or b.get("edges", ())
        if not es: continue
        e = max(es, key=lambda e: e["len"])
        i = e["i"]; ring = b["ring"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        nx, ny = e.get("normal") or (0.0, 0.0)
        cx = sum(r[0] for r in ring) / len(ring); cy = sum(r[1] for r in ring) / len(ring)
        if nx * (mx - cx) + ny * (my - cy) < 0: nx, ny = -nx, -ny
        n = math.hypot(nx, ny) or 1.0
        out.append((b["id"], mx + nx / n * 1.4, my + ny / n * 1.4,
                    math.degrees(math.atan2(ny, nx)), b["kind"]))
    return out

def _spot(sf, cx, cy, want, step=1.5, n=14):
    """A standing point near (cx, cy) whose surface is in want and out of the lanes."""
    for i in range(n):
        a = i * 2.4; rad = step * (1 + i * .55)
        x, y = cx + rad * math.cos(a), cy + rad * math.sin(a)
        if _cls(sf, x, y) in want and not R.in_lane(x, y, .4): return x, y
    return None

# ---- worn paths: door -> nearest pavement --------------------------------------
def _worn_paths(m, cell):
    sf = surfaces(cell)
    ok = [sf[k] for k in SOFT if sf.get(k) is not None and not sf[k].is_empty]
    pv = [sf[k] for k in ("pavement", "path_paved", "cycleway", "path_unpaved")
          if sf.get(k) is not None and not sf[k].is_empty]
    if not ok or not pv: return
    ok = shapely.union_all(ok); pave = shapely.union_all(pv)
    bx = cell_box(cell).buffer(-.8)
    r = rng(cell, "worn")
    for _id, x, y, _ang, _kind in _doors(cell):
        q = nearest_points(Point(x, y), pave)[1]
        if q.x is None or math.dist((x, y), (q.x, q.y)) > 50: continue
        g = LineString([(x, y), (q.x, q.y)]).buffer(r.uniform(.5, .78), cap_style=2)
        g = g.intersection(ok).intersection(bx)
        if g.area < 5: continue
        m.drape("gravel", g, .075, 4)

# ---- village clothes lines -------------------------------------------------------
CLOTH = ["#c8c2b2", "#9db2c0", "#b06f58", "#7d8a99", "#d6cfae", "#8a9a7b", "#c9b8a0"]

def _line_ok(sf, x0, y0, x1, y1):
    for t in (0, .33, .66, 1):
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        if _cls(sf, x, y) not in SOFT or R.in_lane(x, y, .5): return False
    return True

def _clothesline(m, x0, y0, x1, y1, r):
    z0, z1 = float(ground(x0, y0)), float(ground(x1, y1))
    for (px, py, pz) in ((x0, y0, z0), (x1, y1, z1)):
        m.tube("wood", [(px, py, pz), (px, py, pz + 2.1)], .035, 5, "#7a6a52")
    dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    pts = [(x0 + dx * t, y0 + dy * t, z0 + (z1 - z0) * t + 2.02 - .16 * math.sin(math.pi * t))
           for t in (0, .25, .5, .75, 1)]
    m.tube("metal_dark", pts, .012, 4, "#8a8f92")
    for _ in range(r.randint(2, 4)):
        t = r.uniform(.15, .85); sag = .16 * math.sin(math.pi * t)
        cx, cy = x0 + dx * t, y0 + dy * t
        cz = z0 + (z1 - z0) * t + 2.0 - sag
        hw, h = r.uniform(.3, .45), r.uniform(.65, 1.0)
        m.quad("fabric", (cx - ux * hw, cy - uy * hw, cz), (cx + ux * hw, cy + uy * hw, cz),
               (cx + ux * hw, cy + uy * hw, cz - h), (cx - ux * hw, cy - uy * hw, cz - h),
               r.choice(CLOTH))

def _village_lines(m, sf):
    r = rng("c17_39", "lines")
    for (x0, y0, x1, y1) in ((1720, 6378, 1726, 6382), (1790, 6367, 1798, 6367)):
        if _line_ok(sf, x0, y0, x1, y1): _clothesline(m, x0, y0, x1, y1, r)

def build(cell, m, lod):
    if lod: return
    sf = surfaces(cell)
    _worn_paths(m, cell)
    _village_lines(m, sf)

def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "props")
    for _id, x, y, ang, kind in _doors(cell):
        a = math.radians(ang); nx, ny = math.cos(a), math.sin(a); tx, ty = -ny, nx
        if kind == "apartments":
            if r.random() < .8:                                  # bench out in the yard, facing the door
                bx_, by_ = x + nx * 4.5, y + ny * 4.5
                if _cls(sf, bx_, by_) in SOFT and not R.in_lane(bx_, by_, .5):
                    yield "furniture/bench", bx_, by_, float(ground(bx_, by_)) + .06, \
                        ang + 180 + r.uniform(-15, 15), 1.0
            if r.random() < .6:                                  # bin near the entrance
                bx2, by2 = x + nx * 2.4 + tx * 1.7, y + ny * 2.4 + ty * 1.7
                if _cls(sf, bx2, by2) in SOFT + ("pavement", "path_paved") and not R.in_lane(bx2, by2, .5):
                    yield "furniture/bin_steel", bx2, by2, _z(sf, bx2, by2), r.uniform(0, 360), 1.0
    # benches on the pavement by the tram stops and the playground
    for (ax, ay) in ((1647, 6298), (1641, 6314), (1668, 6334)):
        p = _spot(sf, ax, ay, ("pavement", "path_paved", "grass", "yard"), step=2.5, n=10)
        if p: yield "furniture/bench", p[0], p[1], _z(sf, *p), r.uniform(0, 360), 1.0
    # village: picnic table by the east house
    p = _spot(sf, 1780, 6360, SOFT, step=2.0)
    if p: yield "furniture/picnic_table", p[0], p[1], float(ground(*p)) + .06, r.uniform(0, 180), 1.0
    # bins by the dm parking and the tower entrance
    for (ax, ay) in ((1732, 6262), (1666, 6246)):
        p = _spot(sf, ax, ay, SOFT + ("pavement", "path_paved"), step=2.0, n=10)
        if p: yield "furniture/bin_steel", p[0], p[1], _z(sf, *p), r.uniform(0, 360), 1.0