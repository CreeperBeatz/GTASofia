"""c54_-9 - Druzhba 2, the court between the curved slabs 280 / 280A / 280B and bl.281A:
worn dirt desire-lines from the two mapped entrances to the paved court path, a second
worn line from the lift gate and one between the two playgrounds, a sand box in the big
playground, benches and bins around the court, waste containers at the ends of the blocks
and bike racks by the entrances. Positions from the map records; nothing invented."""
import math
import shapely
from shapely.geometry import Point
from ks import Mesh, ground, rng, surfaces, D, cell_box
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
SOFT = ("grass", "yard", "bare", "wood", "playground", "path_unpaved")
# entrances mapped: 280A w992216129 (two), 280B w1291524312 (one)
HOMES = ("w992216129", "w1291524312")


def _site(cell):
    sf = surfaces(cell)

    def cls(x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = sf.get(k)
            if g is not None and shapely.covers(g, pt): return k
        for k, g in sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
        return None
    return sf, cls


_HS = {}
def _hs(cell):
    """Every building footprint near this cell (neighbours included), the way the
    checker sees them - geometry may not stand inside one of those."""
    if cell not in _HS:
        x0, y0, x1, y1 = cell_box(cell).bounds
        near = shapely.box(x0 - 30, y0 - 30, x1 + 30, y1 + 30)
        _HS[cell] = shapely.union_all(
            [b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)]
            or [shapely.Point(1e9, 1e9)])
    return _HS[cell]


def _free(hs, x, y, gap=.4):
    return shapely.distance(hs, Point(x, y)) > gap


def _ent(b):
    """(x, y, outward angle deg) of every mapped entrance of a building."""
    out = []
    ring = b["ring"]
    for e in b.get("entrances") or []:
        i = e.get("edge")
        if i is None or not (0 <= i < len(ring)): continue
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p, q)
        if L < .3: continue
        t = min(max((e.get("at") or 0) / L, 0), 1)
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])) - 90   # outward for a CCW ring
        out.append((x, y, ang))
    return out


def _desire(m, sf, cls, x, y, ang, targets=("path_paved", "path_unpaved", "pavement"),
            mat="soil", dz=.085, w=1.6):
    """A worn dirt path: straight from the door towards the nearest paved / mown
    ground, kept only where it crosses soft ground."""
    g = shapely.union_all([sf[k] for k in targets if sf.get(k) is not None
                           and not sf[k].is_empty]) if any(
        sf.get(k) is not None and not sf[k].is_empty for k in targets) else None
    if g is None: return
    from shapely.ops import nearest_points
    tx, ty = (g.exterior.interpolate(g.exterior.project(Point(x, y))).coords[0]
              if g.geom_type == "Polygon" else nearest_points(g, Point(x, y))[1].coords[0])
    sx, sy = x + math.cos(math.radians(ang)) * 2.2, y + math.sin(math.radians(ang)) * 2.2
    pts = [(sx, sy)]
    n = 30
    for i in range(1, n + 1):
        t = i / n
        pts.append((sx + (tx - sx) * t, sy + (ty - sy) * t))
    run = []
    for p in pts:
        if cls(*p) in SOFT: run.append(p)
        else:
            if len(run) > 3: yield run
            run = []
    if len(run) > 3: yield run


def _line(m, cls, pts, w=.95, mat="soil", dz=.085):
    """A worn path along fixed points, only kept over soft ground."""
    run = [p for p in pts if cls(*p) in SOFT]
    if len(run) < 2: return
    g = shapely.LineString(run).buffer(w, cap_style=1, join_style=1)
    m.drape(mat, g, dz, 2.0, color="#c9bfa8")


def build(cell, m, lod):
    if lod: return                                    # only the near view gets the small stuff
    sf, cls = _site(cell)
    hs = _hs(cell)
    r = rng(cell, "court")

    # ---- worn desire-lines from the mapped entrances -------------------------------
    for bid in HOMES:
        b = D.by_id.get(bid)
        if not b: continue
        for x, y, ang in _ent(b):
            for run in _desire(m, sf, cls, x, y, ang):
                g = shapely.LineString(run).buffer(.8 + .25 * r.random(), cap_style=1, join_style=1)
                m.drape("soil", g, .085, 2.0, color="#c9bfa8")

    # ---- worn lines where the court is crossed but nothing is mapped ---------------
    _line(m, cls, [(9119, -3322), (9128, -3318), (9138, -3316), (9148, -3318)])   # lift gate -> court
    _line(m, cls, [(9176, -3336), (9168, -3331), (9158, -3327)])                  # playground B -> court
    _line(m, cls, [(9186, -3330), (9180, -3333), (9176, -3336)])                  # playground A -> B

    # ---- sand box in the big playground (the equipment itself comes from props) ----
    bx, by = 9186.0, -3329.5
    if cls(bx, by) in ("playground", "grass", None) and _free(hs, bx, by, 2.0) \
            and not R.in_lane(bx, by, 1.0):
        z = ground(bx, by)
        m.box("wood", (bx, by, z + .18), (2.4, 2.4, .36), 0, "#8a6f4d")
        m.polygon("sand", [(bx - 1.05, by - 1.05), (bx + 1.05, by - 1.05),
                           (bx + 1.05, by + 1.05), (bx - 1.05, by + 1.05)], z + .3)


def place(cell):
    sf, cls = _site(cell)
    hs = _hs(cell)
    out = []

    def add(name, x, y, rot=0.0):
        c = cls(x, y)
        if c in _BLOCK or not _free(hs, x, y, .3): return
        if R.in_lane(x, y, .35):
            q = R.push_out(x, y, .7)
            if q is None: return
            x, y = q
        z = ground(x, y) + _DZ.get(cls(x, y), .02)
        out.append((name, round(x, 2), round(y, 2), round(z, 2), round(rot, 1), 1.0))

    r = rng(cell, "place")
    # bins and bike racks beside the mapped entrances
    for bid in HOMES:
        b = D.by_id.get(bid)
        if not b: continue
        for x, y, ang in _ent(b):
            a = math.radians(ang)
            add("furniture/bin_steel", x + math.cos(a) * 1.6 + math.cos(a + 2) * 1.1,
                y + math.sin(a) * 1.6 + math.sin(a + 2) * 1.1, r.uniform(0, 360))
            add("furniture/bike_rack", x + math.cos(a) * 2.6 - math.cos(a + 1.6) * 2.0,
                y + math.sin(a) * 2.6 - math.sin(a + 1.6) * 2.0, math.degrees(a))
    # bins by the two playgrounds and the tower shops
    for x, y in ((9179.5, -3324.5), (9169.5, -3339.5), (9174.5, -3236.5)):
        add("furniture/bin_steel", x, y, r.uniform(0, 360))
    # benches: facing the playgrounds and along the court
    for x, y, rot in ((9175.0, -3341.5, 90), (9188.5, -3339.0, 180), (9150.0, -3324.0, 0),
                      (9132.0, -3322.5, 30), (9162.0, -3302.0, -45), (9124.0, -3310.0, 60)):
        add("furniture/bench_flat", x, y, rot + r.uniform(-6, 6))
    # waste containers at the ends of the blocks, back to the wall
    for x, y, rot in ((9167.0, -3352.0, 90), (9117.0, -3344.0, 30)):
        add("furniture/container", x, y, rot + r.uniform(-4, 4))
    return out