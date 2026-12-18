"""c-7_03 Karpuzitsa - a villa quarter (machala) cut by Korenyatsite, Mile Popjordanov,
Borovan and Siyanna: 1-2 storey houses with deep gardens, garage rows at the back of the
plots, a few 1990s-2000s apartment blocks and two little shops on Korenyatsite.

The generic modules leave the plots empty; this file fills them:
  - worn dirt/gravel footpaths from the pavement to every front door
  - low garden fences facing the street (plaster wall with coping / wire on concrete posts /
    rusty sheet), with a gate gap where the footpath crosses
  - gravel drives to the garage rows (over the pavement where they meet the street,
    yard tracks where the row sits deeper in the plot)
  - a paved forecourt in front of the two shops
  - place(): waste containers by the garages, bags beside them, two electric cabinets,
    a postbox on Siyanna and bollards in front of the shops
Nothing here stands in a traffic lane or inside a building; heights follow ground(x, y).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, surfaces, rng
from ks import roads as R
from ks import build as B

CELL = "c-7_03"

PATH_W, PATH_DZ = 1.15, 0.095        # worn footpath: above grass (0.06) and apron (0.08)
TRACK_W, TRACK_DZ = 3.0, 0.095       # yard track to a garage, starting at the pavement
DRIVE_W, DRIVE_DZ = 3.2, 0.16        # drive crossing the pavement (kerb top is 0.16)
FORECOURT_D = 3.2                    # paved strip in front of a shop

WALL_T = 0.16                        # plaster garden wall
WALL_H = (0.85, 1.30)
COPING_W, COPING_T = 0.28, 0.07
WIRE_H, WIRE_STEP = 1.30, 3.0        # wire fence: post spacing
SHEET_H = (1.50, 1.80)
GATE_W = 1.9                         # gap where the footpath crosses the fence
FENCE_MAX_DWALL = 22.0               # no street fence deeper than this behind the pavement

PLASTER = ["#cfc4ae", "#d6cbb4", "#c7bba4", "#d0c2a8", "#bfb49e", "#d8cdb8"]
COPING = "#b4b0a5"
CONC_POST = "#b1ada2"
SHEET = ["#8a5f43", "#7c6a54", "#6f7a70", "#94897b", "#7f5638", "#8d8578"]
WOOD = "#7d6b52"
WIRE = "#565b5a"


def _frame(b):
    """(mid, d, n, L) of the street-facing edge: midpoint, unit vector along it, outward normal, length."""
    e = b.main_edge()
    ring = b["ring"]
    p0 = np.asarray(ring[e["i"]], float)
    p1 = np.asarray(ring[(e["i"] + 1) % len(ring)], float)
    d = p1 - p0
    L = float(np.hypot(*d)) or 1e-9
    d = d / L
    n = np.asarray(e["normal"], float)
    n = n / (float(np.hypot(*n)) or 1.0)
    return (p0 + p1) / 2, d, n, L


def _outward(mid, n, poly):
    if poly.contains(Point(*(mid + n * 0.5))):
        return -n
    return n


def _wall_fence(m, a, dv, s0, s1, r):
    """Plaster garden wall with a concrete coping, in pieces that each sit on their own ground."""
    col = PLASTER[r.randrange(len(PLASTER))]
    h = r.uniform(*WALL_H)
    ns = max(1, int(math.ceil((s1 - s0) / 2.6)))
    ang = math.degrees(math.atan2(dv[1], dv[0]))
    for k in range(ns):
        u0 = s0 + (s1 - s0) * k / ns
        u1 = s0 + (s1 - s0) * (k + 1) / ns
        pm = a + dv * ((u0 + u1) / 2)
        seg = (u1 - u0) + 0.02
        g0 = float(ground(pm[0], pm[1]))
        m.box("plaster", (pm[0], pm[1], g0 + h / 2 - 0.09), (seg, WALL_T, h + 0.18), ang, col)
        m.box("concrete", (pm[0], pm[1], g0 + h + COPING_T / 2 - 0.01), (seg, COPING_W, COPING_T), ang, COPING)


def _wire_fence(m, a, dv, s0, s1, r):
    """Wire on concrete posts: 2 rails, posts every WIRE_STEP m."""
    ns = max(1, int(round((s1 - s0) / WIRE_STEP)))
    posts = []
    for k in range(ns + 1):
        p = a + dv * (s0 + (s1 - s0) * k / ns)
        g0 = float(ground(p[0], p[1]))
        posts.append((p, g0))
        m.box("concrete", (p[0], p[1], g0 + WIRE_H / 2 - 0.15), (0.07, 0.07, WIRE_H + 0.15), 0, CONC_POST)
    for h in (0.55, 1.05):
        m.tube("metal_dark", [(p[0], p[1], g0 + h) for p, g0 in posts], 0.012, 4, WIRE)


def _sheet_fence(m, a, dv, s0, s1, r):
    """Rusty sheet panels on wooden posts (the fence around the garage rows)."""
    col = SHEET[r.randrange(len(SHEET))]
    h = r.uniform(*SHEET_H)
    ns = max(1, int(round((s1 - s0) / 3.0)))
    ang = math.degrees(math.atan2(dv[1], dv[0]))
    for k in range(ns):
        u0 = s0 + (s1 - s0) * k / ns
        u1 = s0 + (s1 - s0) * (k + 1) / ns
        p0, p1 = a + dv * u0, a + dv * u1
        pm = (p0 + p1) / 2
        g0 = min(float(ground(*p0)), float(ground(*p1)))
        m.box("metal", (pm[0], pm[1], g0 - 0.15 + (h + 0.15) / 2), ((u1 - u0) + 0.03, 0.05, h + 0.15), ang, col)
    for k in range(ns + 1):
        p = a + dv * (s0 + (s1 - s0) * k / ns)
        g0 = float(ground(p[0], p[1]))
        m.box("wood", (p[0], p[1], g0 + h / 2 - 0.10), (0.09, 0.09, h + 0.20), 0, WOOD)


def build(cell, m, lod):
    if lod > 0:
        return
    bx = D.cells[cell]["bounds"]
    CB = sbox(bx[0] + 0.3, bx[1] + 0.3, bx[2] - 0.3, bx[3] - 0.3)
    sf = surfaces(cell)
    pav = sf.get("pavement")
    pav_b = shapely.boundary(pav) if pav is not None and not pav.is_empty else None
    carr = sf.get("carriageway")
    carr_b = shapely.boundary(carr) if carr is not None and not carr.is_empty else None
    bs = D.in_cell("buildings", cell)
    ko = shapely.union_all([Polygon(b["ring"]) for b in bs])      # keep-out: nothing draped or fenced inside a building
    shapely.prepare(ko)

    for b in bs:
        r = rng(b["id"], "cell703")
        arch = B.arch_of(b)
        poly = Polygon(b["ring"])
        mid, d, n, L = _frame(b)
        n = _outward(mid, n, poly)
        door = mid + n * 0.25
        pathline = None

        # ---- worn footpath from the pavement to the front door
        if arch in ("house", "modern", "brick") and pav_b is not None and b["levels"] >= 1:
            start, _ = nearest_points(pav_b, Point(door))
            ln = LineString([door, start])
            if 1.5 < ln.length < 45:
                g = ln.buffer(PATH_W / 2, cap_style=2).intersection(CB).difference(ko)
                if not g.is_empty:
                    if r.random() < 0.5:
                        m.drape("soil", g, PATH_DZ, 2, "#c9beaa")
                    else:
                        m.drape("gravel", g, PATH_DZ, 2)
                pathline = ln

        # ---- low garden fence facing the street (villas only), gate where the path crosses
        if arch == "house" and pav is not None and b["levels"] <= 3:
            dwall = float(pav.distance(Point(mid)))
            if dwall < FENCE_MAX_DWALL:
                fd = min(max(dwall - 2.2, 2.5), 8.0)
                Lf = L * r.uniform(0.95, 1.12)
                a = mid - d * (Lf / 2) + n * fd
                bq = mid + d * (Lf / 2) + n * fd
                if CB.contains(Point(*a)) and CB.contains(Point(*bq)):
                    fl = LineString([a, bq])
                    t = Lf / 2
                    if pathline is not None:
                        cross = pathline.intersection(fl)
                        pts = getattr(cross, "geoms", [cross])
                        for q in pts:
                            if q.is_empty:
                                continue
                            t = float((np.asarray(q.coords[0]) - a) @ d)
                            break
                    gc = min(max(t, GATE_W / 2 + 0.4), Lf - GATE_W / 2 - 0.4)
                    kind = r.random()
                    for s0, s1 in ((0.0, gc - GATE_W / 2), (gc + GATE_W / 2, Lf)):
                        if s1 - s0 < 0.8:
                            continue
                        if LineString([a + d * s0, a + d * s1]).buffer(0.2).intersects(ko):
                            continue                              # shed or garage sits on the fence line
                        if kind < 0.45:
                            _wall_fence(m, a, d, s0, s1, r)
                        elif kind < 0.78:
                            _wire_fence(m, a, d, s0, s1, r)
                        else:
                            _sheet_fence(m, a, d, s0, s1, r)

        # ---- gravel drive / yard track to the garage rows and the little industry
        if arch == "utility" and (b.get("tags", {}) or {}).get("building") in ("garage", "garages", "industrial"):
            front = mid + n * 0.3
            if carr_b is not None:
                dc = float(carr_b.distance(Point(front)))
                if dc < 14:
                    start, _ = nearest_points(carr_b, Point(front))
                    g = LineString([front, start]).buffer(DRIVE_W / 2, cap_style=2).intersection(CB).difference(ko)
                    if not g.is_empty:
                        m.drape("gravel", g, DRIVE_DZ, 2)
                elif pav_b is not None and dc < 32:
                    start, _ = nearest_points(pav_b, Point(front))
                    g = LineString([front, start]).buffer(TRACK_W / 2, cap_style=2).intersection(CB).difference(ko)
                    if not g.is_empty:
                        m.drape("gravel", g, TRACK_DZ, 2)

        # ---- paved forecourt in front of the shops
        if arch == "retail":
            h = L / 2 + 0.6
            ring = [mid - d * h + n * 0.1, mid + d * h + n * 0.1, mid + d * h + n * FORECOURT_D, mid - d * h + n * FORECOURT_D]
            if not poly.contains(Point(*ring[0])):
                g = Polygon(ring).intersection(CB).difference(ko)
                if not g.is_empty:
                    m.drape("paving", g, 0.132, 2, "#b9b5ab")


# ------------------------------------------------------------------ placed props
def place(cell):
    sf = surfaces(cell)
    pav = sf.get("pavement")
    polys = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]

    def ok(x, y):
        if R.in_lane(x, y):
            x, y = R.push_out(x, y)
            if R.in_lane(x, y):
                return None
        for p in polys:
            if p.contains(Point(x, y)):
                return None
        return x, y

    def z(x, y):
        gz = float(ground(x, y))
        if pav is not None and pav.contains(Point(x, y)):
            gz += 0.13
        return gz

    out = []

    def put(name, x, y, rot=0.0, scale=1.0):
        q = ok(x, y)
        if q is None:
            return
        x, y = q
        out.append((name, x, y, z(x, y), rot, scale))

    # waste corner by the big garage row on Siyanna (w176540955, x -3061..-3046, y -917..-893)
    put("furniture/container", -3044.0, -912.0, 90)
    put("furniture/container", -3044.0, -909.0, 90)
    put("furniture/trashbag", -3042.6, -913.4, 20)
    put("furniture/trashbag", -3042.4, -907.6, 200)
    # the small garage row on Mile Popjordanov (w416595485, x -3130..-3114, y -811..-801)
    put("furniture/container_green", -3111.6, -806.0, 0)
    put("furniture/trashbag", -3110.2, -807.4, 130)
    # electric cabinets at the edge of the pavement
    put("furniture/cabinet", -3090.0, -876.5, 180, 1.0)
    put("furniture/cabinet_s", -3158.0, -816.0, 90, 1.0)
    # postbox on Siyanna
    put("furniture/postbox", -3067.0, -886.0, 270)
    # bollards in front of the two shops on Korenyatsite
    for bid, xs in (("w416595466", -3189.4), ("w416595479", -3186.0)):
        b = D.by_id[bid]
        mid, d, n, L = _frame(b)
        n = _outward(mid, n, Polygon(b["ring"]))
        base = mid + n * 1.1
        for t in (-L / 3, 0.0, L / 3):
            p = base + d * t
            put("furniture/bollard", p[0], p[1])
    return out