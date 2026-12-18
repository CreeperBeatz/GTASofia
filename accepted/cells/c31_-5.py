"""c31_-5 — the Student town dorm campus (бл. 34 / бл. 35), two construction plots and the
kindergarten "Смърфовете" (in Академик Жак Натан 34A).

Hand-made here: a wire construction fence around the two new plots (with a container, material
piles and trash bags inside), a palissade kindergarten yard on the grass wedge between the
service road and the building — sand pit, slide, swing, parent bench — plus benches, bins and
bike racks along the dorm paths and at the wood edge, and worn gravel paths.
All coordinates verified against surfaces("c31_-5"); everything follows ground(x, y).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---------------------------------------------------------------- site helpers
_DZ = {"carriageway": 0.0, "parking": 0.0, "tram_bed": 0.0, "pavement": .13, "path_paved": .13,
       "cycleway": .13, "steps": .13, "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
       "flowerbed": .06, "playground": .06, "pitch": .06, "bare": .04, "water": -.6}
_ORDER = ("building", "carriageway", "pavement", "path_paved", "path_unpaved", "steps", "grass",
          "yard", "bare", "wood", "flowerbed", "parking", "playground", "pitch", "water")
_FREE = ("yard", "grass", "bare", "pavement", "path_paved", "path_unpaved", "wood")


class Site:
    def __init__(self, cell):
        self.cell = cell
        self.sf = surfaces(cell)
        self.cb = cell_box(cell)

    def cls(self, x, y):
        pt = Point(x, y)
        for k in _ORDER:
            g = self.sf.get(k)
            if g is not None and shapely.covers(g, pt):
                return k
        return None

    def z(self, x, y):
        return float(ground(x, y)) + _DZ.get(self.cls(x, y), 0.0)

    def free(self, x, y):
        return self.cls(x, y) in _FREE and not R.in_lane(x, y, .3)

    def land(self, g):
        """keep only the part of g that stands on yard / grass / bare ground"""
        out = []
        for k in ("yard", "grass", "bare", "wood"):
            s = self.sf.get(k)
            if s is not None:
                q = g.intersection(s)
                out.extend(shapely.get_parts(q)) if q.geom_type.startswith("Multi") else ([q] if not q.is_empty else [])
        return shapely.unary_union([p for p in out if p.geom_type == "Polygon" and p.area > .5]) if out else None


def _resample(pts, step=2.5):
    P = [tuple(pts[0])]
    for a, b in zip(pts[:-1], pts[1:]):
        d = math.dist(a, b)
        n = max(1, int(math.ceil(d / step)))
        for k in range(1, n + 1):
            t = k / n
            P.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return np.asarray(P)


def _fence(m, pts, h=1.15, kind="palissade", color="#79a988", closed=True):
    """Low garden fence following the terrain: steel/wood posts + painted boards or wire."""
    P = _resample(list(pts) + ([pts[0]] if closed else []))
    Z = ground(P[:, 0], P[:, 1])
    wood = kind == "palissade"
    acc = 0.0
    for i in range(len(P) - 1):
        seg = math.dist(P[i], P[i + 1])
        acc += seg
        if acc < 2.5 and i < len(P) - 2:
            continue
        acc = 0.0
        x, y = P[i]
        m.box("wood", (x, y, Z[i] + (h + .2) / 2), (.09, .09, h + .2), color="#6d5842" if wood else "#7d8388")
    if wood:                                     # painted boards, one double-sided quad every .45 m
        for i in range(len(P) - 1):
            a, b = P[i], P[i + 1]
            d = math.dist(a, b)
            if d < 1e-6:
                continue
            n = max(1, int(d / .45))
            for k in range(n):
                t0, t1 = k / n, (k + .72) / n
                x0, y0 = a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0
                x1, y1 = a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1
                z0, z1 = ground(x0, y0) + .05, ground(x1, y1) + h
                m.quad("wood", (x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1), color)
                m.quad("wood", (x1, y1, z0), (x0, y0, z0), (x0, y0, z1), (x1, y1, z1), color)
    else:                                        # 3 wires
        for hv in (.35, .72, 1.05):
            zz = Z + hv
            m.tube("metal", np.column_stack([P, zz]), .012, 4, caps=False)


def _worn(m, site, pts, w=1.6, color="#8d8271"):
    """Worn gravel path, drawn only where yard/grass/bare ground is."""
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(site.cb)
    q = site.land(g)
    if q is not None:
        m.drape("gravel", q, .08, 2.0, color)


def _fence_runs(m, dense, ok, **kw):
    """Fence each contiguous run of acceptable points; gaps (roads, buildings) stay open."""
    idx = np.where(ok)[0]
    if len(idx) < 3:
        return
    for run in np.split(idx, np.where(np.diff(idx) > 1)[0] + 1):
        if len(run) >= 3:
            _fence(m, dense[run], **kw)


# ---------------------------------------------------------------- the places
_CONSTR = ("w1134534443", "w1457452163")        # the two new plots north-west of the campus
_KIND_KEY = box(4528, -2474, 4561, -2408)       # search window for the kindergarten yard wedge
_SAND = Point(4555, -2461)                      # sand pit centre, inside the wedge
_SLIDE = (4545.5, -2441)
_SWING = (4542, -2431)
_BENCH = (4548, -2447)                          # parent bench by the entrance
_BIN = (4549, -2450)
_BENCHES = [(4523, -2492), (4521, -2512), (4523, -2533)]      # along the dorm path
_WOOD_BENCHES = [(4470, -2570), (4480, -2560), (4490, -2555)]  # at the wood edge
_BIN_STEEL = [(4522, -2502), (4519, -2545), (4478, -2562)]
_RACKS = [(4524, -2527)]
_SHRUBS = [(4526, -2495), (4527, -2508), (4541, -2428), (4543, -2436), (4546, -2444)]
_CONSTRUCT_PROPS = [(4432, -2448, 40), (4436, -2443, None), (4440, -2471, None)]   # container, blocks, blocks
_PICNIC = (4475, -2565)


def _constr_fence_poly(S):
    """The two construction plots buffered 3.5 m, clipped to the cell, minus the roads, eroded
    so the fence line stands clear of the lane."""
    rings = [Polygon(b["ring"]) for b in D.buildings if b["id"] in _CONSTR and b["cell"] == "c31_-5"]
    if not rings:
        return None
    fp = shapely.unary_union(rings).buffer(3.5, join_style=2).intersection(S.cb)
    g = S.sf.get("carriageway")
    if g is not None:
        fp = fp.difference(g.buffer(.25))
    return fp.buffer(-.4, join_style=2)


def _kind_wedge(S):
    """The grass wedge between the service road and the kindergarten building."""
    g = S.sf.get("grass")
    if g is None:
        return None
    best = None
    for p in shapely.get_parts(g.intersection(_KIND_KEY)):
        if p.geom_type == "Polygon" and p.area > 40 and shapely.covers(p, _SAND):
            if best is None or p.area > best.area:
                best = p
    return best


def place(cell):
    S = Site(cell)
    r = rng(cell, "cellprops")
    fp = _constr_fence_poly(S)
    # ---- construction site: container, material piles, trash bags (only inside the fence)
    for x, y, rot in _CONSTRUCT_PROPS:
        if fp is None or not shapely.contains(fp, Point(x, y)) or not S.free(x, y):
            continue
        if rot is None:
            yield "furniture/block", x, y, S.z(x, y), r.uniform(0, 180), 1.0
        else:
            yield "furniture/container", x, y, S.z(x, y), rot + r.uniform(-5, 5), 1.0
            for k in range(3):
                bx, by = x + r.uniform(-2.2, 2.2), y + r.uniform(-1.6, 1.6)
                if S.free(bx, by):
                    yield "furniture/trashbag", bx, by, S.z(bx, by), r.uniform(0, 360), .9 + .2 * r.random()
    # ---- kindergarten yard: slide, swing, parent bench, bin
    wedge = _kind_wedge(S)
    if wedge is not None:
        for name, (x, y) in (("furniture/slide", _SLIDE), ("furniture/swing", _SWING)):
            if shapely.covers(wedge, Point(x, y)):
                yield name, x, y, S.z(x, y), r.uniform(0, 360), 1.0
        if shapely.covers(wedge, Point(*_BENCH)):
            yield "furniture/bench_iron", _BENCH[0], _BENCH[1], S.z(*_BENCH), r.uniform(-30, -10), 1.0
        if shapely.covers(wedge, Point(*_BIN)):
            yield "furniture/bin_steel", _BIN[0], _BIN[1], S.z(*_BIN), r.uniform(0, 360), 1.0
    # ---- dorm campus: benches facing the building, bins, racks, shrubs
    for x, y in _BENCHES:
        if S.free(x, y):
            yield "furniture/bench" if r.random() < .6 else "furniture/bench_iron", x, y, S.z(x, y), 180 + r.uniform(-12, 12), .95 + .1 * r.random()
    for x, y in _WOOD_BENCHES:
        if S.free(x, y):
            yield "furniture/bench_iron_flat" if r.random() < .5 else "furniture/bench", x, y, S.z(x, y), r.uniform(0, 360), 1.0
    if S.free(*_PICNIC):
        yield "furniture/picnic_table", _PICNIC[0], _PICNIC[1], S.z(*_PICNIC), r.uniform(0, 180), 1.0
    for x, y in _BIN_STEEL:
        if S.free(x, y):
            yield "furniture/bin_steel", x, y, S.z(x, y), r.uniform(0, 360), 1.0
    for x, y in _RACKS:
        if S.free(x, y):
            yield "furniture/bike_rack", x, y, S.z(x, y), r.uniform(0, 180), 1.0
    for x, y in _SHRUBS:
        if S.free(x, y):
            yield "trees/shrub" if r.random() < .6 else "trees/shrub_b", x + r.uniform(-.2, .2), y + r.uniform(-.2, .2), S.z(x, y), r.uniform(0, 360), .8 + .4 * r.random()


def build(cell, m, lod):
    if lod > 0:
        return
    S = Site(cell)
    r = rng(cell, "cellbuild")
    # ---- construction fence: galvanised wire on steel posts, following the buffered plots
    fp = _constr_fence_poly(S)
    if fp is not None:
        h = 1.7
        for p in shapely.get_parts(fp):
            if p.geom_type != "Polygon" or p.area < 30:
                continue
            ring = _resample(list(p.exterior.coords)[:-1], 1.2)
            ring = np.vstack([ring, ring[:1]])
            ok = np.asarray([not R.in_lane(x, y, .25) and S.cls(x, y) != "building" for x, y in ring])
            idx = np.where(ok)[0]
            if len(idx) < 3:
                continue
            for run in np.split(idx, np.where(np.diff(idx) > 1)[0] + 1):
                if len(run) < 3:
                    continue
                P, Z = ring[run], ground(ring[run][:, 0], ring[run][:, 1])
                for (x, y), zz in zip(P, Z):
                    m.box("metal_dark", (x, y, zz + (h + .15) / 2), (.07, .07, h + .15))
                for hv in (.3, .68, 1.06, 1.44):
                    m.tube("metal", np.column_stack([P, Z + hv]), .013, 4, caps=False)
    # ---- kindergarten yard: palissade on the outer sides (the building is the fourth side),
    #      sand pit at the south end
    wedge = _kind_wedge(S)
    if wedge is not None:
        wedge = wedge.buffer(-.5, join_style=2)
        parts = [p for p in shapely.get_parts(wedge) if p.geom_type == "Polygon" and p.area > 20]
        wedge = max(parts, key=lambda p: p.area) if parts else None
    if wedge is not None:
        bldg = None
        for b in D.buildings:
            if b["id"] == "w395740809" and b["cell"] == "c31_-5":
                bldg = Polygon(b["ring"])
        ring = list(wedge.exterior.coords)[:-1]
        dense = _resample(ring + [ring[0]], .5)
        if bldg is not None:
            ok = np.asarray([shapely.distance(Point(p), bldg) > .35 and not R.in_lane(p[0], p[1], .25) for p in dense])
        else:
            ok = np.ones(len(dense), bool)
        _fence_runs(m, dense, ok, h=1.0, kind="palissade", color="#84a892", closed=False)
        sand = _SAND.buffer(2.0, join_style=2).intersection(wedge)
        q = shapely.unary_union([p for p in shapely.get_parts(sand) if p.geom_type == "Polygon" and p.area > 2])
        if q is not None and not q.is_empty:
            m.drape("sand", q, .09, 1.0)
    # ---- worn gravel paths
    _worn(m, S, [(4549, -2447), (4552, -2453), (4554, -2460)], 1.3)          # kindergarten gate to the sand pit
    _worn(m, S, [(4522, -2534), (4512, -2542), (4505, -2551)], 1.4)          # dorm path bend towards the wood
    _worn(m, S, [(4518, -2555), (4506, -2557), (4494, -2556), (4482, -2559), (4470, -2563)], 1.5)   # campus to the wood