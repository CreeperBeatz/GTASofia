"""c57_-2 (НПЗ Искър югозапад): the biggest yard of the quarter - Софстрой hall, sawtooth
shops, a market box on Чилов and old houses in between. Worn paths between the gates,
fenced front gardens, containers by the doors."""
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


def wire_fence(m, pts, h=1.3, step=2.4, post_mat="concrete", post_col="#b3afa5", wire_col="#5d605e"):
    """Posts + 3 thin wires: the low fence of a house yard in an industrial plot."""
    pts = list(pts)
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        L = math.hypot(x1 - x0, y1 - y0)
        n = max(1, round(L / step))
        for k in range(n + 1):
            x, y = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
            m.box(post_mat, (x, y, ground(x, y) + h / 2 - .1), (.08, .08, h), math.degrees(math.atan2(y1 - y0, x1 - x0)), post_col)
    for lv in (.35, .75, 1.15):
        m.tube("metal_dark", [(x, y, ground(x, y) + lv) for x, y in pts], .03, 4, wire_col)


def fence_around(m, cell, bid, off=2.4, h=1.3):
    """Wire fence along the plot boundary around a building. Runs that would cross a neighbour,
    a road, water or leave the cell are left out - real house yards are not complete either."""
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


def clothesline(m, p, q, h=1.7):
    for (x, y) in (p, q):
        m.box("metal", (x, y, ground(x, y) + h / 2 - .1), (.05, .05, h), 0, "#8f8b81")
    zm = ground((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) + h - .18
    m.tube("metal_dark", [(p[0], p[1], ground(*p) + h - .02), ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, zm),
                          (q[0], q[1], ground(*q) + h - .02)], .022, 4, "#7a776f")


def rut(m, pts, w=1.7, dz=.035):
    """Worn earth where the loaders drive between the halls."""
    m.ribbon("soil", pts, w, lambda xs, ys: ground(xs, ys) + dz, color="#a2b6c6")


def build(cell, m, lod):
    if lod > 0:
        return
    # worn paths across the industrial pad, starting clear of the service roads
    rut(m, [(9730, -1853), (9712, -1850.5), (9694, -1848.5)])
    rut(m, [(9746, -1817), (9735, -1822), (9718, -1832)])
    # house yards on the Чилов-side lanes: low fences around the plots, gates to the track
    fence_around(m, cell, "w474478840", off=2.4, h=1.3)
    fence_around(m, cell, "m2976618153", off=2.4, h=1.3)
    fence_around(m, cell, "m2967418161", off=2.4, h=1.3)
    clothesline(m, (9760.8, -1851.6), (9769.9, -1854.5))
    clothesline(m, (9680.6, -1836.5), (9671.2, -1833.7))


def place(cell):
    sf = _sf(cell)
    out = []

    def add(name, x, y, rot=0.0, scale=1.0, dz=None):
        if not _free(sf, x, y):
            return
        z = ground(x, y) + (.03 if dz is None else dz)
        out.append((("furniture/" if name in _FURN else "vehicles/") + name, x, y, z, rot, scale))

    # market box on Чилов (w167326762): its Чилов wall stands at the road edge, so the bins
    # gather at the quiet side and at the stop across the road
    add("bin_steel", 9729.7, -1980.6, -25)
    add("bin_steel", 9769.0, -1957.0, 25)
    add("bike_rack", 9771.0, -1955.0, 25)
    # Софстрой hall (w167326386), door wall e9 at 9655,-1920 facing NE
    add("container", 9658.0, -1916.0, -25)
    add("trashbag", 9656.5, -1917.0, 0)
    add("block", 9663.0, -1917.5, 40)
    # sawtooth hall w167326614 by the service road
    add("container_green", 9688.0, -1849.0, 12.5)
    add("trashbag", 9685.0, -1848.0, 60)
    # old brick building m2971618034: a bench and a bin by the corner
    add("bench_iron", 9728.5, -1963.0, 115)
    add("bin_steel", 9727.0, -1966.5, 0)
    # workshop m2970018010: van at the door on the road side
    add("ducato", 9713.4, -1994.1, 70)
    add("wagon", 9763.0, -1838.0, 160)
    # houses: picnic table in one garden, cabinet by the other
    add("picnic_table", 9788.8, -1916.0, 20)
    add("cabinet_s", 9670.0, -1836.0, 55)
    return out


_FURN = {"container", "container_green", "bin_steel", "bin_stone", "trashbag", "block", "bench", "bench_iron",
         "cabinet", "cabinet_s", "bollard", "picnic_table", "bike_rack", "hydrant", "bell_blue", "bell_green", "bell_yellow"}