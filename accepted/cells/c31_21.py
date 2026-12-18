"""c31_21: the factory block south of the rail corridor - Меджидие on the west, the service
road on the east, warehouses and workshops between. The generic ground leaves the yards
empty, so this module adds:
  * a worn gravel track along the construction hoarding and a dirt road across the bare
    ground inside the site;
  * a gravel apron in front of the two warehouses at 4575-4599, 2729-2757;
  * skips, bags and an electric cabinet where the workshops dump.
The one mapped lamp pole (4591.6, 2664.5) sits inside the office w393502598, so it is
nudged out to the roadside like the generic lights do for poles on the carriageway.
Colours stay muted: dusty gravel, worn concrete, galvanised steel.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as R

GRAVEL_TINT = "#c6c2b6"        # worn gravel track
DIRT_TINT = "#c9c0ae"          # construction-site dirt
CONC = "#a5a199"
Z = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "grass": .06, "wood": .06,
     "yard": .06, "bare": .05, "industrial": .05, "parking": .0}
OK = ("industrial", "yard", "bare", "pavement", "path_paved", "grass", "path_unpaved")

SITE = "w1484029206"           # the construction hoarding, 4457-4530, 2724-2828
OFFICE = "w393502598"          # the office the mapped lamp pole fell inside
SHEDS = ("w393502571", "w182314933", "w182314937", "w393502585")   # workshops with yard walls
WAREHOUSES = ("w393502596", "w393502583")
POLE = (4591.6, 2664.5, 7.0, -14.5)      # x, y, h, arm_dir - inside the office footprint
CAB = (4583.0, 2727.0)                    # where the electric cabinet wants to stand


def _ctx(cell):
    bx = D.cells[cell]["bounds"]
    near = SBox(*bx).buffer(30)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                              and R.line(r).intersects(near)] or [Point(1e7, 1e7)])
    bld = shapely.union_all([Polygon(b["ring"]) for b in D.buildings
                             if Polygon(b["ring"]).intersects(near)] or [Point(1e7, 1e7)])
    shapely.prepare(lane); shapely.prepare(bld)
    return bx, lane, bld, surfaces(cell)


def _open(sf, lane, bld, x, y, m_lane=.4, m_bld=.5):
    pt = Point(x, y)
    if lane.buffer(m_lane).contains(pt) or bld.buffer(m_bld).contains(pt): return None
    for k in OK:
        g = sf.get(k)
        if g is not None and g.contains(pt): return k
    return None


def _parts(g, min_area=6):
    return [q for q in shapely.get_parts(g) if q.geom_type == "Polygon" and q.area >= min_area]


def _bezier(a, m, b, n=9):
    return [((1 - t / n) ** 2 * a[0] + 2 * (1 - t / n) * (t / n) * m[0] + (t / n) ** 2 * b[0],
             (1 - t / n) ** 2 * a[1] + 2 * (1 - t / n) * (t / n) * m[1] + (t / n) ** 2 * b[1])
            for t in range(n + 1)]


def _ribbon(pts, w):
    left, right = [], []
    for i, p in enumerate(pts):
        q = pts[min(i + 1, len(pts) - 1)]; o = pts[max(i - 1, 0)]
        d = np.array([q[0] - o[0], q[1] - o[1]]); d = d / (np.hypot(*d) or 1)
        left.append((p[0] - d[1] * w / 2, p[1] + d[0] * w / 2)); right.append((p[0] + d[1] * w / 2, p[1] - d[0] * w / 2))
    return Polygon(left + right[::-1])


def _ring_spots(ring, off, step):
    """points `off` metres outside the ring, `step` apart along the walls"""
    cs = list(Polygon(ring).exterior.coords)[:-1]
    out = []
    for i in range(len(cs)):
        a = np.array(cs[i]); b = np.array(cs[(i + 1) % len(cs)])
        d = b - a; L = float(np.hypot(*d))
        if L < 3: continue
        u = d / L; n = np.array([u[1], -u[0]])
        for s in np.arange(1.5, L - 1.0, step):
            p = a + u * s + n * off
            out.append((float(p[0]), float(p[1])))
    return out


def _ribbon_w(pts, w, rr, jit=.3):
    """a ribbon with the centre wobbling and the width wandering, so the edge is not a
    clean machine-cut arc"""
    n = len(pts) - 1
    left, right = [], []
    for i, p in enumerate(pts):
        q = pts[min(i + 1, n)]; o = pts[max(i - 1, 0)]
        d = np.array([q[0] - o[0], q[1] - o[1]]); d = d / (np.hypot(*d) or 1)
        ww = w * rr.uniform(1 - jit * .5, 1 + jit * .5)
        lat = rr.uniform(-jit, jit)
        cx, cy = p[0] - d[1] * lat, p[1] + d[0] * lat
        left.append((cx - d[1] * ww / 2, cy + d[0] * ww / 2))
        right.append((cx + d[1] * ww / 2, cy - d[0] * ww / 2))
    return Polygon(left + right[::-1])


def _fan(x, y, r, rr, k=3):
    """a worn patch: a few overlapping circles around one spot, edges broken up"""
    g = Point(x, y).buffer(r * .72)
    for _ in range(k - 1):
        a = rr.uniform(0, 2 * math.pi); d = rr.uniform(.25, .6) * r
        g = g.union(Point(x + math.cos(a) * d, y + math.sin(a) * d).buffer(r * rr.uniform(.4, .62)))
    return g


# ------------------------------------------------------------------ worn ground
def _worn(m, cell, sf, lane, bld, lod):
    clip = lane.buffer(.25).union(bld.buffer(.35))
    rr = rng(cell, "worn")
    site = Polygon(D.by_id[SITE]["ring"])
    tracks = []
    # gravel strip along the construction hoarding's south fence, from the road west
    road = LineString([(4523, 2671), (4540, 2738), (4554, 2800)])
    s = road.project(Point(4536, 2712)); p0 = road.interpolate(s)
    a = (p0.x + 3.0, p0.y - 1.0)
    strip = _bezier(a, (4500, 2718), (4468, 2722), n=13)
    tracks.append((_ribbon_w(strip, 2.6, rr), "gravel", GRAVEL_TINT))
    # worn where wheels turn in from the road and where the strip meets the site gate
    tracks.append((_fan(p0.x + 2.2, p0.y - 1.6, rr.uniform(2.6, 3.4), rr), "gravel", GRAVEL_TINT))
    tracks.append((_fan(4470, 2723, rr.uniform(2.8, 3.6), rr), "gravel", GRAVEL_TINT))
    # a dirt road across the bare ground inside the site (the hoarding is a fence:
    # the track crosses it at the gate; drapes sit below the 20 cm check height)
    for q in _parts(_ribbon(_bezier((4466, 2740), (4492, 2752), (4516, 2768)), 3.4).difference(lane.buffer(.25)), 5):
        m.drape("gravel", q, .08, 2.0 if not lod else 8.0, DIRT_TINT)
    tracks.append((_fan(4468, 2742, rr.uniform(2.4, 3.0), rr), "gravel", DIRT_TINT))
    # gravel apron in front of the two warehouses (south faces)
    tracks.append((_ribbon_w(_bezier((4576, 2727), (4586, 2726), (4597, 2730), n=7), 3.0, rr, .25), "gravel", GRAVEL_TINT))
    # worn fan at the service-road end where the workshops meet it
    tracks.append((_fan(4585, 2718, rr.uniform(3.0, 3.8), rr), "gravel", GRAVEL_TINT))
    for g, mat, tint in tracks:
        g = g.difference(clip)
        for q in _parts(g, 5):
            m.drape(mat, q, .08, 2.0 if not lod else 8.0, tint)


# ------------------------------------------------------------------ module entry
def build(cell, m, lod):
    _bx, lane, bld, sf = _ctx(cell)
    _worn(m, cell, sf, lane, bld, lod)


def place(cell):
    """the nudged lamp pole, an electric cabinet by the warehouses, and skip groups at
    the workshop walls"""
    bx, lane, bld, sf = _ctx(cell)
    rr = rng(cell, "place")
    out = []

    # ---- the mapped pole, pushed out of the office to the nearest open spot
    x, y, h, rot = POLE
    svc = LineString([(4571, 2644), (4588, 2714), (4590, 2715), (4592, 2717), (4596, 2718), (4609, 2714)])
    best = None
    for off in np.arange(1.0, 20.0, .5):
        for ang in np.arange(0, 360, 15):
            xx, yy = x + math.cos(math.radians(ang)) * off, y + math.sin(math.radians(ang)) * off
            if not (bx[0] + 1 < xx < bx[2] - 1 and bx[1] + 1 < yy < bx[3] - 1): continue
            c = _open(sf, lane, bld, xx, yy, .3, .4)
            if c: best = (xx, yy, c); break
        if best: break
    if best:
        xx, yy, c = best
        q = svc.interpolate(svc.project(Point(xx, yy)))       # re-aim the arm over the road
        if math.hypot(q.x - xx, q.y - yy) > .3:
            rot = math.degrees(math.atan2(q.y - yy, q.x - xx))
        out.append(("lights/lamp_steel", xx, yy, ground(xx, yy) + Z.get(c, 0.0), rot, min(max(h / 7.2, .62), 1.45)))

    # ---- electric cabinet near the warehouse apron
    c = None
    for dx in np.arange(0, 8, 1.0):
        for ang in np.arange(0, 360, 30):
            xx = CAB[0] + math.cos(math.radians(ang)) * dx; yy = CAB[1] + math.sin(math.radians(ang)) * dx
            c = _open(sf, lane, bld, xx, yy)
            if c: break
        else:
            continue
        break
    if c:
        out.append(("furniture/cabinet_s", xx, yy, ground(xx, yy) + Z.get(c, 0.0), rr.uniform(0, 360), 1.0))

    # ---- skip groups at the workshop walls
    groups = []
    for bid in SHEDS:
        ring = D.by_id[bid]["ring"]
        for x, y in _ring_spots(ring, 2.4, 5.0):
            if _open(sf, lane, bld, x, y) is None: continue
            if any(math.hypot(x - g[0], y - g[1]) < 10 for g in groups): continue
            groups.append((x, y))
            break
    for x, y in groups[:3]:
        ang = rr.uniform(0, 180)
        for i in range(rr.choice((1, 2, 2, 3))):
            xx = x + math.cos(math.radians(ang)) * 1.7 * i; yy = y + math.sin(math.radians(ang)) * 1.7 * i
            c = _open(sf, lane, bld, xx, yy)
            if c is None: continue
            nm = "furniture/container_green" if rr.random() < .2 else "furniture/container"
            out.append((nm, xx, yy, ground(xx, yy) + Z.get(c, 0.0), ang + rr.uniform(-6, 6), 1.0))
        for i in range(rr.choice((1, 2, 3))):
            xx = x + rr.uniform(-1.6, 1.6); yy = y + rr.uniform(-1.6, 1.6)
            c = _open(sf, lane, bld, xx, yy)
            if c is None: continue
            out.append(("furniture/trashbag", xx, yy, ground(xx, yy) + Z.get(c, 0.0), rr.uniform(0, 360), rr.uniform(.8, 1.15)))

    for o in out: yield o