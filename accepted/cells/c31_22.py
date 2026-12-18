"""c31_22: the workshop yard between Горна Студена and the rail - garages, sheds and
the old oil factory, with a paved yard the trucks turn around in. The generic ground
leaves it plain, so this module adds:
  * a worn asphalt track the trucks actually drive, across the west strip of the yard
    and along the service road to the oil factory;
  * a worn gravel link from the shop pavement into the yard;
  * skips, bags and concrete blocks where the workshops dump;
  * bins by the shop row and a bike rack at the bicycle shop.
Colours stay muted: dusty asphalt, worn gravel, galvanised steel.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as R

ASPHALT = "#8f8d86"            # twenty winters of truck traffic
GRAVEL_TINT = "#c6c2b6"
Z = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "grass": .06, "wood": .06,
     "yard": .06, "bare": .05, "industrial": .05, "parking": .0}
OK = ("industrial", "yard", "bare", "pavement", "path_paved", "grass", "path_unpaved")

YARD_SHEDS = ("w303513353", "w303513356", "w1198043126", "w303513350")   # walls that see dumping
SHOP = "w1210807273"          # the commercial block on Горна Студена
BIKE_SHOP = "w166928930"      # shop=bicycle at 4503-4526, 2897-2917
OIL = "w166928908"            # Маслена фабрика, behind the service road
SVC = LineString([(4570, 2873), (4585, 2929), (4588, 2933), (4591, 2935), (4595, 2935), (4603, 2932)])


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


def _open(sf, lane, bld, x, y, m_lane=.4, m_bld=.5, ok=OK):
    pt = Point(x, y)
    if lane.buffer(m_lane).contains(pt) or bld.buffer(m_bld).contains(pt): return None
    for k in ok:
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
    """a ribbon like _ribbon but with the centre wobbling and the width wandering, so the
    edge is not a clean machine-cut arc"""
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
    """a worn fan: a few overlapping circles around one spot, edges broken up"""
    g = Point(x, y).buffer(r * .72)
    for _ in range(k - 1):
        a = rr.uniform(0, 2 * math.pi); d = rr.uniform(.25, .6) * r
        g = g.union(Point(x + math.cos(a) * d, y + math.sin(a) * d).buffer(r * rr.uniform(.4, .62)))
    return g


# ------------------------------------------------------------------ worn ground
def _worn(m, cell, sf, lane, bld, lod):
    rr = rng(cell, "worn")
    clip = lane.buffer(.25).union(bld.buffer(.35))
    step = 2.0 if not lod else 8.0
    # the worn track may cross any open ground, not just the mapped "yard": a rut does
    # not stop at the surface-class boundary
    open_g = shapely.union_all([sf[k] for k in OK if sf.get(k) is not None
                                and k not in ("pavement", "path_paved")] or [Point(1e7, 1e7)])
    # the truck track: west strip of the yard, from the garage row north to the sheds
    track = _ribbon_w(_bezier((4517, 2814), (4521, 2834), (4524, 2850), n=13), 3.6, rr)
    track = track.union(_ribbon_w(_bezier((4524, 2848), (4528, 2858), (4532, 2866), n=7), 3.2, rr))
    for q in _parts(track.intersection(open_g).difference(clip), 12):
        m.drape("asphalt_old", q, .08, step, ASPHALT)
    # a worn fan where it meets the shed doors
    for q in _parts(_fan(4533, 2872, rr.uniform(3.0, 3.8), rr).difference(clip), 8):
        m.drape("asphalt_old", q, .08, step, ASPHALT)
    # gravel link from the shop pavement into the yard
    link = _ribbon_w(_bezier((4516, 2824), (4524, 2830), (4532, 2840), n=9), 2.0, rr, .25)
    for q in _parts(link.intersection(open_g).difference(clip), 5):
        m.drape("gravel", q, .08, step, GRAVEL_TINT)
    # gravel apron along the service road west of the oil factory
    apron = _ribbon_w(_bezier((4572, 2880), (4577, 2903), (4581, 2922), n=9), 2.6, rr, .25)
    for q in _parts(apron.difference(clip), 5):
        m.drape("gravel", q, .08, step, GRAVEL_TINT)


# ------------------------------------------------------------------ module entry
def build(cell, m, lod):
    _bx, lane, bld, sf = _ctx(cell)
    _worn(m, cell, sf, lane, bld, lod)


def place(cell):
    """skip groups at the shed walls, blocks in the yard, bins by the shop row and a
    bike rack at the bicycle shop"""
    bx, lane, bld, sf = _ctx(cell)
    rr = rng(cell, "place")
    out = []

    # ---- skip groups at the shed walls
    groups = []
    for bid in YARD_SHEDS:
        for x, y in _ring_spots(D.by_id[bid]["ring"], 2.4, 5.0):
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

    # ---- concrete blocks stacked at the yard edge
    for x, y in ((4535, 2876), (4538, 2877), (4586, 2858)):
        c = _open(sf, lane, bld, x, y)
        if c is None: continue
        out.append(("furniture/block", x, y, ground(x, y) + Z.get(c, 0.0), rr.uniform(0, 90), 1.0))

    # ---- bins by the shop row on Горна Студена
    bins = 0
    for bid in (SHOP, BIKE_SHOP):
        for x, y in _ring_spots(D.by_id[bid]["ring"], 1.8, 6.0):
            c = _open(sf, lane, bld, x, y, ok=("pavement", "path_paved", "yard", "grass", "bare"))
            if c is None: continue
            if bins >= 2: break
            if any(math.hypot(x - o[1], y - o[2]) < 8 for o in out): continue
            out.append(("furniture/bin_steel", x, y, ground(x, y) + Z.get(c, 0.0), rr.uniform(0, 360), 1.0))
            bins += 1
            break

    # ---- bike rack at the bicycle shop, hoops along the wall
    for x, y in _ring_spots(D.by_id[BIKE_SHOP]["ring"], 2.0, 4.0):
        c = _open(sf, lane, bld, x, y, ok=("pavement", "path_paved", "yard", "grass"))
        if c is None: continue
        if any(math.hypot(x - o[1], y - o[2]) < 3 for o in out): continue
        out.append(("furniture/bike_rack", x, y, ground(x, y) + Z.get(c, 0.0), rr.uniform(0, 180), 1.0))
        break

    for o in out: yield o