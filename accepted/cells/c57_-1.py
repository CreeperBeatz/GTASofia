"""c57_-1 (НПЗ Искър югозапад): yard of big halls along Мюнхен / service roads.
Worn earth ruts where loaders drive, waste containers by the doors, a fenced substation."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

_PAVE = ("pavement", "path_paved", "cycleway", "steps")
_SOFT = ("grass", "wood", "yard", "playground", "pitch", "flowerbed", "bare", "path_unpaved", "industrial")
_cache = {}


def _sf(cell):
    if cell not in _cache:
        sf = surfaces(cell)
        for g in sf.values():
            shapely.prepare(g)
        _cache[cell] = sf
    return _cache[cell]


def _cls(sf, x, y):
    for k, g in sf.items():
        if shapely.contains(g, Point(x, y)):
            return k
    return "bare"


def _dz(sf, x, y):
    c = _cls(sf, x, y)
    if c in _PAVE:
        return .13
    return .06 if c in _SOFT else .03


def _free(sf, x, y, margin=.4):
    for k in ("building", "water", "cut", "carriageway", "tram_bed", "parking"):
        g = sf.get(k)
        if g is not None and shapely.contains(g, Point(x, y)):
            return False
    return not R.in_lane(x, y, margin=margin)


def _bad(sf, x, y, cell):
    """True where nothing tall may stand: in a building, in a traffic lane, on water or off the cell."""
    for k in ("building", "water", "carriageway", "tram_bed", "parking"):
        g = sf.get(k)
        if g is not None and shapely.contains(g, Point(x, y)):
            return True
    if R.in_lane(x, y, margin=.4):
        return True
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    return not (x0 + 1.5 < x < x1 - 1.5 and y0 + 1.5 < y < y1 - 1.5)


def _thin(run, sp=2.4):
    """Resample a polyline to points every ~sp metres (fence posts are not sparser than that)."""
    s = [0.0]
    for p, q in zip(run, run[1:]):
        s.append(s[-1] + math.dist(p, q))
    if s[-1] < .5:
        return []
    n = max(2, round(s[-1] / sp) + 1)
    out = []
    for k in range(n):
        t = s[-1] * k / (n - 1)
        for j in range(len(s) - 1):
            if s[j] <= t <= s[j + 1]:
                f = (t - s[j]) / (s[j + 1] - s[j]) if s[j + 1] > s[j] else 0.0
                out.append((run[j][0] + (run[j + 1][0] - run[j][0]) * f, run[j][1] + (run[j + 1][1] - run[j][1]) * f))
                break
    return out


def wire_fence(m, pts, h=1.6, step=2.6, wire_mat="metal_dark", wire_col="#5d605e", post_col="#8f8b81"):
    """Open polyline: thin steel posts + 3 wires (yard fence of an industrial plot)."""
    pts = list(pts)
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        L = math.hypot(x1 - x0, y1 - y0)
        n = max(1, round(L / step))
        for k in range(n + 1):
            x, y = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
            z = ground(x, y)
            m.box("metal", (x, y, z + h / 2 - .1), (.06, .06, h), math.degrees(math.atan2(y1 - y0, x1 - x0)), post_col)
    for lv in (.35, .8, 1.25):
        P = [(x, y, ground(x, y) + lv) for x, y in pts]
        m.tube(wire_mat, P, .03, 4, wire_col)


def fence_around(m, cell, bid, off=2.4, h=1.6):
    """Wire fence along the plot boundary around a building. Runs that would cross a neighbour,
    a road, water or leave the cell are left out - real industrial yards are not complete."""
    sf = _sf(cell)
    ring = shapely.Polygon(D.by_id[bid].ring).buffer(off, join_style=2)
    ext = list(ring.exterior.coords)[:-1]
    pts = []
    for p, q in zip(ext, ext[1:] + ext[:1]):
        n = max(1, round(math.dist(p, q) / 1.1))
        for k in range(n):
            pts.append((p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n))
    good = [not _bad(sf, x, y, cell) for x, y in pts]
    if all(good):
        t = _thin(pts + [pts[0]])
        if t:
            wire_fence(m, t, h=h)
        return
    if not any(good):
        return
    i = next(j for j, g in enumerate(good) if not g)
    runs, run = [], []
    for j in range(1, len(good)):
        k = (i + j) % len(good)
        if good[k]:
            run.append(pts[k])
        elif run:
            runs.append(run); run = []
    if run:
        runs.append(run)
    for run in runs:
        t = _thin(run)
        if len(t) >= 2:
            wire_fence(m, t, h=h)


def sheet_fence(m, pts, h=1.85, color="#79817f"):
    """Corrugated-steel screen fence between posts: the cheap plot boundary of a workshop yard."""
    pts = list(pts)
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        L = math.hypot(x1 - x0, y1 - y0)
        if L < .2:
            continue
        z0 = ground(x0, y0); z1 = ground(x1, y1)
        m.quad("metal", (x0, y0, z0 - .05), (x1, y1, z1 - .05), (x1, y1, z1 + h), (x0, y0, z0 + h), color)
        n = max(1, round(L / 3.0))
        for k in range(n + 1):
            x, y = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
            m.box("metal_dark", (x, y, ground(x, y) + h / 2 - .1), (.09, .09, h), 0, "#4e5250")


def rut(m, pts, w=1.6, dz=.035):
    """Worn earth strip where vehicles drive across a yard."""
    m.ribbon("soil", pts, w, lambda xs, ys: ground(xs, ys) + dz, color="#a2b6c6")


def build(cell, m, lod):
    if lod > 0:
        return
    # worn ruts: tracks from the service road towards the halls and the little shed
    rut(m, [(9668, -1696), (9658, -1693), (9651, -1690)])
    rut(m, [(9673, -1698), (9662, -1688), (9652, -1682)])
    rut(m, [(9692.5, -1638), (9698, -1632), (9704, -1622)])
    rut(m, [(9648, -1632), (9644, -1643), (9640, -1655)])
    # plot fence of the substation (m2967018343): a full ring around the little diamond
    fence_around(m, cell, "m2967018343", off=2.5, h=1.9)
    # a sheet screen beside the big hall, along the service road (keeps the 176 m wall from
    # reading as one bare sheet): low fenced store of pallets and pipes
    sheet_fence(m, [(9726, -1731), (9738, -1727), (9738, -1719)], h=1.85)
    # gravel yard inside the substation fence, kept off the building itself
    sub = shapely.Polygon(D.by_id["m2967018343"].ring)
    m.drape("gravel", sub.buffer(2.2, join_style=2).difference(sub), .04, 2.0)


def place(cell):
    sf = _sf(cell)
    out = []

    def add(name, x, y, rot=0.0, scale=1.0, dz=None):
        if not _free(sf, x, y):
            return
        z = ground(x, y) + (.03 if dz is None else dz)
        out.append(("furniture/" + name if name in _FURN else "vehicles/" + name, x, y, z, rot, scale))

    # waste containers by the hall doors (wall e7 of w167326407 faces NE at 9704,-1720)
    add("container", 9707.5, -1716.5, -20.4)
    add("trashbag", 9705.0, -1714.5, 40)
    add("trashbag", 9706.2, -1715.6, 120)
    # sawtooth hall w167326869 by the service road
    add("bin_steel", 9641.5, -1777.0, -26.7)
    add("trashbag", 9640.0, -1775.5, 80)
    # workshop w474478854 north face
    add("bin_steel", 9706.5, -1775.5, 24.8)
    add("block", 9703.0, -1777.5, 10)
    # a working van and a car stand by the zigzag hall, off the drive
    add("ducato", 9712.0, -1717.0, -20.4)
    add("wagon", 9698.0, -1741.0, 155)
    return out


_FURN = {"container", "container_green", "bin_steel", "bin_stone", "trashbag", "block", "bench", "bench_iron",
         "cabinet", "cabinet_s", "bollard", "picnic_table", "bike_rack", "hydrant", "bell_blue", "bell_green", "bell_yellow"}