"""c44_22 - a villa quarter of Vasil Levski west: 1-3 floor houses of the 1940s-80s
with gardens, a few 2000s apartment blocks on the corner streets, garages along the
service lanes. The generic modules leave the yards bare, so this file adds what a
resident's eye expects: worn dirt paths from every gate to the pavement, gravel
drives to the garage rows, paved entrance paths and bins/benches at the blocks,
clothes lines between the houses, small fenced vegetable plots and low hedges
framing the front gardens. Nothing in a traffic lane, nothing floating."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

CELL = "c44_22"

PATH_W, PAVE_W, DRIVE_W = 1.15, 1.8, 2.6      # worn path / paved entrance / gravel drive
Z_PATH, Z_PAVE, Z_GRAVEL = .09, .105, .085    # above yard(0.06) and grass, under pavement(0.13)
HEDGE_H = .85                                 # low clipped hedge, front gardens

CLOTH = ["#c8d3d6", "#d6c9c2", "#b9c4ad", "#d9d2c0", "#aebfc9", "#c9b8b0", "#d3c6a8"]
WOOD = "#8a7458"

_SF = {}
def _cls(x, y):
    """Ground class at x, y (memoised per cell)."""
    sf = _SF.get("sf")
    if sf is None:
        sf = _SF["sf"] = surfaces(CELL)
    p = Point(x, y)
    for k in ("carriageway", "pavement", "building", "path_paved", "path_unpaved", "cycleway", "parking", "tram_bed", "water", "steps"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, p): return k
    for k in ("yard", "grass", "bare", "wood", "flowerbed", "playground", "industrial"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, p): return k
    return None

def _free(x, y, margin=1.0):
    """True where a person-sized object may stand: inside the cell, off the roads, not in a building."""
    if not (7000 + margin <= x <= 7200 - margin and 2800 + margin <= y <= 3000 - margin): return False
    if R.in_lane(x, y, .35): return False
    return _cls(x, y) in ("yard", "grass", "bare", "pavement", "path_paved")

def _line_free(x0, y0, x1, y1, margin=1.0, n=7):
    """True where the whole segment stays free (for clothes lines and hedges)."""
    return all(_free(x0 + (x1 - x0) * k / (n - 1), y0 + (y1 - y0) * k / (n - 1), margin) for k in range(n))

def _z(x, y, paved=.06):
    c = _cls(x, y)
    return float(ground(x, y)) + (.13 if c in ("pavement", "path_paved", "steps") else .06)

def _ribbon(m, pts, w, mat, dz, r=None, wob=.0):
    """A worn strip along pts, draped on the ground."""
    if len(pts) < 2: return
    zz = lambda xs, ys: ground(xs, ys) + dz
    if wob and r is not None:
        pts = [(x + r.uniform(-wob, wob), y + r.uniform(-wob, wob)) for x, y in pts]
    m.ribbon(mat, pts, w, zz)

def _walk(m, b, r, width, mat, dz, maxm=26.0, stop=("carriageway", "pavement", "building", "path_paved", "path_unpaved")):
    """Path from the middle of the building's street-facing edge, wandering outward
    until it meets a street, a pavement or another building."""
    me = b.main_edge()
    if not me: return
    ring = b.ring; i = me["i"] % len(ring)
    p = np.asarray(ring[i], float); q = np.asarray(ring[(i + 1) % len(ring)], float)
    n = np.asarray(me["normal"], float)
    if np.hypot(*n) < 1e-6: return
    n /= np.hypot(*n)
    mid = (p + q) / 2
    a = math.atan2(n[1], n[0])
    x, y = mid + n * .5
    pts = [(float(x), float(y))]
    step = 1.2
    for _ in range(int(maxm / step)):
        a += r.uniform(-.22, .22)
        x += math.cos(a) * step; y += math.sin(a) * step
        if not (7001 <= x <= 7199 and 2801 <= y <= 2999): break
        if _cls(x, y) in stop: break
        pts.append((float(x), float(y)))
    if len(pts) >= 3:
        _ribbon(m, pts, width, mat, dz, r, wob=.12 if mat == "soil" else 0)

# ------------------------------------------------------------------ small things

def _clothesline(m, x, y, ang, r):
    """Two posts and a line with a few pieces of laundry, in a yard."""
    z = float(ground(x, y)) + .06
    ca, sa = math.cos(ang), math.sin(ang)
    L = r.uniform(5.5, 8.0)
    h = 2.25
    ends = []
    for s in (-.5, .5):
        px, py = x + ca * L * s, y + sa * L * s
        # smooth painted pole: the wood grain texture stripes a post this thin into a ladder
        m.box("pvc", (px, py, z + h / 2), (.07, .07, h), math.degrees(ang), WOOD)
        ends.append((px, py, z + h - .06))
    mid = ((ends[0][0] + ends[1][0]) / 2, (ends[0][1] + ends[1][1]) / 2, (ends[0][2] + ends[1][2]) / 2 - .07)
    m.tube("rail", [ends[0], mid, ends[1]], .012, 4, "#4a4a48")     # a loaded line sags
    for k in range(r.randint(2, 4)):
        u = r.uniform(.15, .85); wd = r.uniform(.7, 1.2); hh = r.uniform(.9, 1.35)
        cx, cy = x + ca * L * (u - .5), y + sa * L * (u - .5)
        nx, ny = -sa * .06, ca * .06
        m.quad("fabric", (cx - ca * wd / 2, cy - sa * wd / 2, z + h - .12),
               (cx + ca * wd / 2, cy + sa * wd / 2, z + h - .12),
               (cx + ca * wd / 2 + nx, cy + sa * wd / 2 + ny, z + h - .12 - hh),
               (cx - ca * wd / 2 + nx, cy - sa * wd / 2 + ny, z + h - .12 - hh),
               r.choice(CLOTH))

def _bed(m, cx, cy, w, d, r):
    """A small vegetable plot: soil rectangle with a low hedge all round."""
    ca = r.uniform(0, math.pi)
    u = np.array([math.cos(ca), math.sin(ca)]); v = np.array([-u[1], u[0]])
    c = np.array([cx, cy])
    ring = [tuple(c + u * a * w / 2 + v * b * d / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    m.drape("soil", shapely.Polygon(ring), .075, 1.0)
    zz = [float(ground(x, y)) + .075 for x, y in ring]
    kit.hedge(m, ring + [ring[0]], zz + [zz[0]], HEDGE_H * .62, 0, rng("bed", round(cx), round(cy)), half=.3)

def _hedges_flanking(m, b, r):
    """Two short hedge rows framing the worn path of a front garden."""
    me = b.main_edge()
    if not me: return
    ring = b.ring; i = me["i"] % len(ring)
    p = np.asarray(ring[i], float); q = np.asarray(ring[(i + 1) % len(ring)], float)
    n = np.asarray(me["normal"], float); n /= np.hypot(*n)
    e = q - p; L = float(np.hypot(e[0], e[1]))
    if L < 6: return
    u = e / L
    mid = (p + q) / 2
    for s in (-1, 1):
        c0 = mid + u * (s * 1.6) + n * 1.0
        c1 = mid + u * (s * min(L / 2 - .5, 5.2)) + n * 1.0
        pts = []
        for k in range(5):
            x, y = c0 + (c1 - c0) * (k / 4)
            if _free(x, y, .6): pts.append((x, y))
        if len(pts) >= 2:
            zz = [float(ground(x, y)) + .06 for x, y in pts]
            kit.hedge(m, pts, zz, HEDGE_H, 0, rng("hedge", b["id"], s), half=.32)

# ------------------------------------------------------------------ main build

def build(cell, m, lod):
    if lod: return                                  # far views: the ground modules are enough
    r = rng(CELL, "details")
    bs = D.in_cell("buildings", cell)
    blocks, houses, garages = [], [], []
    for b in bs:
        k = b["kind"]; lv = b["levels"] or 1
        if k in ("apartments", "retail") or lv >= 4: blocks.append(b)
        elif k in ("garage", "garages") or (lv <= 1 and b["area"] < 42 and k in ("yes", "house")): garages.append(b)
        else: houses.append(b)

    # --- worn dirt paths gate -> pavement, for the houses
    for b in houses:
        me = b.main_edge()
        if me and me.get("road_dist", 99) < 26 and (me.get("party") or 0) < .5:
            _walk(m, b, rng(b["id"], "path"), PATH_W, "soil", Z_PATH, maxm=min(26, me["road_dist"] + 8))
    # --- paved entrance paths for the apartment / shop blocks
    for b in blocks:
        me = b.main_edge()
        if me and me.get("road_dist", 99) < 30:
            _walk(m, b, rng(b["id"], "epath"), PAVE_W, "paving_slab", Z_PAVE, maxm=min(30, me["road_dist"] + 10))
    # --- gravel drives to the garages
    for b in garages:
        if b["kind"] in ("garage", "garages"):
            _walk(m, b, rng(b["id"], "drive"), DRIVE_W, "gravel", Z_GRAVEL, maxm=22)

    # --- clothes lines in the yards between houses
    n = 0
    for b in sorted(houses, key=lambda b: b["id"]):
        if n >= 6: break
        c = np.asarray(b["centre"], float)
        best = None
        for o in houses:
            if o is b: continue
            d = float(np.hypot(*(np.asarray(o["centre"], float) - c)))
            if 12 < d < 30 and (best is None or d < best[0]): best = (d, o)
        if not best: continue
        o = best[1]
        mx, my = (c + np.asarray(o["centre"], float)) / 2
        if not (_free(mx, my, 2.0) and _cls(mx, my) in ("yard", "grass")): continue
        ang = math.atan2(float((np.asarray(o["centre"], float) - c)[1]), float((np.asarray(o["centre"], float) - c)[0])) + math.pi / 2
        L = 7.0
        ca, sa = math.cos(ang), math.sin(ang)
        if not _line_free(mx - ca * L / 2, my - sa * L / 2, mx + ca * L / 2, my + sa * L / 2, 1.2): continue
        _clothesline(m, mx, my, ang, rng(b["id"], "line"))
        n += 1

    # --- vegetable plots out at the quiet edges of the quarter
    placed = 0
    for b in sorted(houses, key=lambda b: -b["area"]):
        if placed >= 3: break
        c = np.asarray(b["centre"], float)
        x, y = c + np.array([r.uniform(-14, 14), r.uniform(-14, 14)])
        if not (_free(x, y, 3.0) and _cls(x, y) in ("yard", "grass")): continue
        if not all(_free(x + dx, y + dy, 2.5) for dx in (-2.5, 2.5) for dy in (-1.8, 1.8)): continue
        _bed(m, x, y, r.uniform(3.5, 5.0), r.uniform(2.2, 3.0), rng(b["id"], "bed"))
        placed += 1

    # --- low hedges framing the front gardens of the houses on the two main lanes
    front = [b for b in houses if (b.main_edge() or {}).get("road") in ("Иван Чушков", "Константин Фотинов", "Велбъжд")]
    for b in front[:7]:
        _hedges_flanking(m, b, rng(b["id"], "hf"))

# ------------------------------------------------------------------ props

def place(cell):
    """Benches and bins where people actually stand: at the block entrances,
    by the shop, under the big trees along the lanes."""
    r = rng(CELL, "place")
    bs = D.in_cell("buildings", cell)
    for b in bs:
        k = b["kind"]; lv = b["levels"] or 1
        if not (k in ("apartments", "retail") or lv >= 4): continue
        me = b.main_edge()
        if not me: continue
        ring = b.ring; i = me["i"] % len(ring)
        p = np.asarray(ring[i], float); q = np.asarray(ring[(i + 1) % len(ring)], float)
        n = np.asarray(me["normal"], float); n /= np.hypot(*n)
        u = (q - p); L = float(np.hypot(u[0], u[1])); u = u / L
        mid = (p + q) / 2
        road = me.get("road")
        # direction along the street, away from the door: towards the nearer end
        e1, e2 = mid + u * 6, mid + u * (L / 2)
        for k2, bin_at in (("bin_steel", 2.6), ("bench", 6.5)):
            x, y = mid + n * (2.2 if k2 == "bin_steel" else 2.2) + u * bin_at
            if not _free(x, y, 1.2): continue
            if k2 == "bin_steel":
                yield "furniture/bin_steel", x, y, _z(x, y), r.uniform(0, 360), 1.0
            else:
                ang = math.degrees(math.atan2(n[1], n[0]))     # bench looks at the street
                yield "furniture/bench", x, y, _z(x, y), ang, 1.0
    # benches under the big trees beside the lanes
    n = 0
    for t in D.points.get("tree", []):
        if n >= 6: break
        if t.get("cell") != cell: continue
        if (t.get("h") or 0) < 9 or (t.get("crown") or 0) < 5: continue
        x, y = t["x"], t["y"]
        best = None
        for rr in np.arange(2.0, 7.1, 1.0):
            for a in np.arange(0, 2 * math.pi, math.pi / 4):
                xx, yy = x + math.cos(a) * rr, y + math.sin(a) * rr
                if _cls(xx, yy) in ("pavement", "path_paved") and not R.in_lane(xx, yy, .5):
                    best = (xx, yy); break
            if best: break
        if not best: continue
        xx, yy = best
        # face the tree
        yield "furniture/bench", xx, yy, _z(xx, yy), math.degrees(math.atan2(y - yy, x - xx)), 1.0
        n += 1
    # the shop row gets a bin and a bench of its own
    for b in bs:
        if b["kind"] != "retail": continue
        me = b.main_edge()
        if not me: continue
        ring = b.ring; i = me["i"] % len(ring)
        p = np.asarray(ring[i], float); q = np.asarray(ring[(i + 1) % len(ring)], float)
        nrm = np.asarray(me["normal"], float); nrm /= np.hypot(*nrm)
        mid = (p + q) / 2
        x, y = mid + nrm * 2.4
        if _free(x, y, 1.2):
            yield "furniture/bin_steel", x, y, _z(x, y), 20.0, 1.0
        e = q - p; le = float(np.hypot(e[0], e[1]))
        x, y = mid + nrm * 2.4 + e / le * 5
        if _free(x, y, 1.2):
            yield "furniture/bench", x, y, _z(x, y), math.degrees(math.atan2(nrm[1], nrm[0])), 1.0