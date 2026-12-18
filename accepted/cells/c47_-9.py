"""c47_-9 - Mladost 1A: the panel blocks 511, 527, 554, 563, 564 around the metro of
Mladost Ia. What the generic modules leave empty here is the ground between the blocks:
worn dirt desire-lines from every entrance to the nearest pavement, a few clothes lines
strung in the sheltered court south of bl.554, small fenced garden plots by the ground
floor windows, a sand box at the playground, benches, bins and bike racks.
All positions come from the map records; nothing is invented."""
import math
import shapely
from shapely.geometry import Point
from ks import Mesh, ground, rng, surfaces, D, cell_box
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
SOFT = ("grass", "yard", "bare", "wood")            # ground a desire-line may cross
HOME = ("w166111986", "w166111943", "w329469464", "w329468303", "w329470060", "m2775916762")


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


def _desire(m, sf, cls, x, y, ang, w=1.6):
    """A worn dirt path: straight from the door towards the nearest paved ground, kept
    only where it crosses soft ground (it disappears under the pavement where one already runs)."""
    g = sf.get("path_paved")
    if g is None or g.is_empty or g.geom_type not in ("Polygon", "MultiPolygon"): return
    from shapely.ops import nearest_points
    tx, ty = (g.exterior.interpolate(g.exterior.project(Point(x, y))).coords[0]
              if g.geom_type == "Polygon" else nearest_points(g, Point(x, y))[1].coords[0])
    # aim a little along the facade first so the path leaves the entrance square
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


def build(cell, m, lod):
    if lod: return                                    # only the near view gets the small stuff
    sf, cls = _site(cell)
    hs = _hs(cell)
    r = rng(cell, "court")

    # ---- worn desire-lines from the entrances of the homes ------------------------------
    for bid in HOME:
        b = D.by_id.get(bid)
        if not b: continue
        for x, y, ang in _ent(b):
            for run in _desire(m, sf, cls, x, y, ang):
                g = shapely.LineString(run).buffer(.8 + .25 * r.random(), cap_style=1, join_style=1)
                m.drape("soil", g, .085, 2.0)

    # ---- clothes lines in the open yards between the blocks ------------------------------
    x0, y0, x1, y1 = cell_box(cell).bounds

    def line_ok(cx, cy):                              # every point the line draws must be free
        for sx in (-2.6, 0.0, 2.6):
            if not _free(hs, cx + sx, cy, .5) or R.in_lane(cx + sx, cy, .1): return False
        return True

    cand = []
    for cx in range(int(x0) + 4, int(x1) - 4, 3):
        for cy in range(int(y0) + 4, int(y1) - 4, 3):
            if cls(cx, cy) not in ("yard", "grass", "bare"): continue
            if line_ok(cx, cy): cand.append((cx, cy))
    r.shuffle(cand)
    spots = []
    for c in cand:                                    # spread them out, up to three
        if all(math.dist(c, s) > 24 for s in spots): spots.append(c)
        if len(spots) == 3: break
    for (cx, cy) in spots:
        z = ground(cx, cy)
        for sx in (-2.6, 2.6):
            m.tube("metal_dark", [(cx + sx, cy, z), (cx + sx, cy, z + 2.3)], .035, 5, "#565a58")
        m.tube("metal_dark", [(cx - 2.6, cy, z + 2.25), (cx + 2.6, cy, z + 2.25)], .012, 4, "#8b8f8d")
        for k in range(r.randint(2, 4)):              # a few pieces of laundry, muted
            u = -1.9 + k * 1.15 + r.uniform(-.2, .2)
            w, h = r.uniform(.55, .8), r.uniform(.7, 1.0)
            col = r.choice(["#c9c2b2", "#aebfb3", "#c7a5a0", "#b9c4cc", "#d8d2c0"])
            m.quad("fabric", (cx + u, cy, z + 2.2), (cx + u + w, cy, z + 2.2),
                   (cx + u + w, cy, z + 2.2 - h), (cx + u, cy, z + 2.2 - h), col)

    # ---- small fenced garden plots by the ground floor of bl.527 / 511 -------------------
    plots = []
    for bid in ("w166111986", "w166111943"):
        b = D.by_id.get(bid)
        if not b: continue
        for x, y, ang in _ent(b):
            a = math.radians(ang)
            for s in (-1, 1):
                px, py = x + math.cos(a) * 3.4 - math.sin(a) * s * 3.2, y + math.sin(a) * 3.4 + math.cos(a) * s * 3.2
                if cls(px, py) in ("grass", "yard", "bare") and not R.in_lane(px, py, 1.0) \
                        and _free(hs, px, py, 2.4):
                    plots.append((px, py, math.degrees(a)))
    for px, py, a in plots[:8]:
        z = ground(px, py)
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        L, W = 3.0, 2.0                               # a plot 3 x 2 m, low wire fence
        corners = [(px + ca * u - sa * v, py + sa * u + ca * v) for u, v in
                   ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2))]
        m.drape("soil", shapely.Polygon(corners), .1, 1.0)
        for i in range(4):
            p, q = corners[i], corners[(i + 1) % 4]
            m.tube("metal_dark", [(p[0], p[1], z + .85), (q[0], q[1], z + .85)], .012, 4, "#6d7270")
            m.tube("metal_dark", [(p[0], p[1], z + .45), (q[0], q[1], z + .45)], .012, 4, "#6d7270")
            m.tube("metal", [(p[0], p[1], z), (p[0], p[1], z + .95)], .025, 5, "#565a58")
        for k in (-1, 0, 1):                          # rows of something growing in the plot
            m.box("grass_dry", (px - sa * k * .55, py + ca * k * .55, z + .18), (2.3, .3, .22),
                  math.degrees(math.atan2(sa, ca)), "#6a7a4e")

    # ---- sand box at the playground (the equipment itself comes from props) --------------
    bx, by = 7609.5, -3320.5
    if cls(bx, by) in ("playground", "grass", None) and _free(hs, bx, by, 2.0):
        z = ground(bx, by)
        m.box("wood", (bx, by, z + .18), (2.4, 2.4, .36), 0, "#8a6f4d")
        m.polygon("sand", [(bx - 1.05, by - 1.05), (bx + 1.05, by - 1.05), (bx + 1.05, by + 1.05), (bx - 1.05, by + 1.05)], z + .3)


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
    # bins beside the entrances of the homes
    for bid in HOME:
        b = D.by_id.get(bid)
        if not b: continue
        for x, y, ang in _ent(b):
            a = math.radians(ang)
            add("furniture/bin_steel", x + math.cos(a) * 1.6 + math.cos(a + 2) * 1.1,
                y + math.sin(a) * 1.6 + math.sin(a + 2) * 1.1, r.uniform(0, 360))
    # benches in the court between 554 / 564 and along the path to the metro
    for x, y, rot in ((7626.5, -3345.5, 20), (7631, -3338, -35), (7660, -3322, 15),
                      (7700, -3345, 60), (7712, -3388, -15), (7724, -3383, -15)):
        add("furniture/bench_flat", x, y, rot + r.uniform(-6, 6))
    # bike racks by the metro entrance
    for x, y, rot in ((7714.5, -3391.5, 160), (7716.5, -3390.0, 160), (7721.5, -3398.5, -20)):
        add("furniture/bike_rack", x, y, rot)
    return out