"""c15_39 — streets and courtyards: Nadezhda 4 slab rows (1961-86), the flower market
"Пазар на цветята" SW, school 102. ОУ „Панайот Волов" NE, church and old village houses N.
What the generic modules leave empty, filled here (lod 0 only):
  - worn gravel paths from every block / school / church / market door to the pavement
  - flower-market stalls with muted canopies and flower crates on the yard by the market
  - a flagpole in the school yard, benches and bins by the block entrances
  - clothes lines in the village gardens N, a picnic table, a small playground at the
    mapped playground point (no area there, so no equipment comes automatically)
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

# ---- flower market stalls -------------------------------------------------------
CANOPY = ["#7d8a99", "#8a9a7b", "#a8695a", "#bda95e", "#9a8f7b", "#8496a0"]
BLOOM = ["#a8544a", "#c2a355", "#d8d2c2", "#7d9a6b", "#b06f83", "#c98a4a"]

def _stall(m, x, y, r, canopy):
    z = float(ground(x, y))
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.tube("wood", [(x + sx * 1.1, y + sy * 1.4, z), (x + sx * 1.1, y + sy * 1.4, z + 2.2)],
                   .04, 5, "#7a6a52")
    m.box("fabric", (x, y, z + 2.27), (2.5, 3.1, .07), color=canopy)
    m.box("wood", (x, y - .3, z + .43), (2.0, .85, .86), color="#8a6a42")     # table
    for i in range(r.randint(3, 5)):                                            # flower crates
        bx = x + r.uniform(-.75, .75); by = y - .3 + r.uniform(-.22, .22)
        m.box("wood", (bx, by, z + .95), (.42, .34, .18), color="#9a7a4e")
        m.box("plastic", (bx, by, z + 1.12), (.36, .28, .2), color=r.choice(BLOOM))
    for i in range(r.randint(1, 3)):                                            # sacks / pots
        m.box("plastic", (x + r.uniform(-1.0, 1.0), y + r.uniform(.6, 1.2), z + .16),
              (.4, .4, .32), color=r.choice(BLOOM))

def _market_stalls(m, sf, bx):
    r = rng("c15_39", "market")
    spots = [(1220, 6256), (1226, 6262), (1221, 6267), (1229, 6254),
             (1225, 6273), (1232, 6260), (1218, 6262), (1227, 6268), (1235, 6266), (1224, 6250)]
    taken = []
    for (x, y) in spots:
        if _cls(sf, x, y) not in ("yard", "parking", "grass", "bare"): continue
        if R.in_lane(x, y, .6): continue
        foot = shapely.box(x - 1.35, y - 1.65, x + 1.35, y + 1.65)      # the whole stall must be clear
        if any(sf.get(k) is not None and foot.intersects(sf[k])
               for k in ("building", "cut", "carriageway", "tram_bed", "water")): continue
        if any(math.dist((x, y), t) < 4.2 for t in taken): continue
        taken.append((x, y))
        _stall(m, x, y, r, r.choice(CANOPY))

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
    r = rng("c15_39", "lines")
    for (x0, y0, x1, y1) in ((1262, 6379, 1269, 6383), (1361, 6375, 1368, 6375),
                             (1346, 6363, 1353, 6363), (1330, 6357, 1338, 6357)):
        if _line_ok(sf, x0, y0, x1, y1): _clothesline(m, x0, y0, x1, y1, r)

# ---- school yard: flagpole -------------------------------------------------------
def _flagpole(m, sf, cell):
    for _id, x, y, ang, kind in _doors(cell):
        if kind != "school": continue
        a = math.radians(ang)
        p = _spot(sf, x + math.cos(a) * 7, y + math.sin(a) * 7, SOFT, step=2.0)
        if p is None: continue
        x, y = p; z = float(ground(x, y))
        m.tube("metal", [(x, y, z), (x, y, z + 8)], .06, 6, "#9aa0a3")
        for i, col in enumerate(("#e8e6df", "#5d7d54", "#b0574a")):      # white-green-red
            m.box("fabric", (x + .78, y, z + 7.7 - i * .3), (1.5, .03, .29), color=col)
        return

# ---- small playground at the mapped point ---------------------------------------
def _play_mound(m, sf, bx, px, py):
    if _cls(sf, px, py) not in SOFT: return
    g = Point(px, py).buffer(5.5, resolution=8).intersection(bx)
    if not g.is_empty: m.drape("sand", g, .085, 4)

def build(cell, m, lod):
    if lod: return
    sf = surfaces(cell)
    bx = cell_box(cell).buffer(-.8)
    _worn_paths(m, cell)
    _market_stalls(m, sf, bx)
    _village_lines(m, sf)
    _flagpole(m, sf, cell)
    _play_mound(m, sf, bx, 1302, 6269)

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
    # church: one bench in the yard
    p = _spot(sf, 1210, 6355, SOFT, step=2.0)
    if p: yield "furniture/bench", p[0], p[1], float(ground(*p)) + .06, 250.0, 1.0
    # village: picnic table, playground set at the mapped point
    p = _spot(sf, 1330, 6370, SOFT, step=2.0)
    if p: yield "furniture/picnic_table", p[0], p[1], float(ground(*p)) + .06, r.uniform(0, 180), 1.0
    for nm, dx, dy, rot in (("furniture/swing", -2.4, -.5, 0), ("furniture/slide", 2.6, 1.0, 160),
                            ("furniture/spring_rider", .5, -3.0, 90)):
        p = _spot(sf, 1302 + dx, 6269 + dy, SOFT + ("playground",), step=1.5, n=8)
        if p: yield nm, p[0], p[1], float(ground(*p)) + .09, rot, .9
    # market: a green container at the yard edge by the parking
    p = _spot(sf, 1238, 6249, SOFT, step=2.0)
    if p: yield "furniture/container_green", p[0], p[1], float(ground(*p)) + .06, 20.0, 1.0