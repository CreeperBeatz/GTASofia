"""c47_13 Hristo Botev South-West — dense 1-2 floor villa quarter (1934-2010).

Cell details: the lived-in side of the villas — worn gravel desire-lines from the
back yard to the house, clothes lines with a few sheets, small vegetable patches
and wood piles behind the sheds; benches under the trees of the two communal
greens and steel bins on the pavements of 511-ta / 516-ta.
All spots were picked from the real yard polygons; every tall object is checked
against traffic lanes and building footprints at run time and skipped if it would
stand in the way.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as RO

# ---------------------------------------------------------------- hand-picked yard spots
# (x, y, angle away from the street in deg, house id) — computed from the yard/grass
# polygons of the cell, 8-17 m behind each house, >= 1.5 m clear of any building.
LINES = [  # clothes lines
    (7684.3, 1045.8, -23.9, 'w477571574'), (7612.4, 1077.3, -119.1, 'w474248292'),
    (7718.8, 1120.9, 156.4, 'w474924666'), (7676.8, 1163.0, 156.4, 'w474248166'),
    (7712.2, 1110.7, 156.4, 'w474924621'), (7642.5, 1130.5, 156.4, 'w474248259'),
    (7779.9, 1173.5, 162.2, 'w474924556'), (7655.5, 1154.7, 156.4, 'w474248238'),
    (7673.8, 1178.8, 156.4, 'w474248151'), (7770.0, 1165.0, 72.5, 'w474924693'),
]
VEG = [  # vegetable patches
    (7632.4, 1067.5, 52.0, 'w474248141'), (7672.4, 1021.7, 55.5, 'w477571523'),
    (7746.0, 1178.2, -23.6, 'w474924667'), (7664.3, 1103.6, 60.9, 'w474248266'),
    (7623.8, 1067.2, -119.1, 'w474248143'), (7790.3, 1010.7, -110.1, 'w477571656'),
]
CLOTH = ("#b8b0a4", "#8fa3ad", "#c7c2b6", "#9c5a4d", "#7d8ca3", "#5d6e5a", "#d3cec2")

# benches under the trees of the communal greens (x, y, facing in deg)
BENCHES = [(7664.0, 1155.5, 90), (7641.5, 1140.0, 0), (7694.0, 1155.5, 270),
           (7666.5, 1107.0, 0), (7678.5, 1158.0, 180), (7746.5, 1179.0, 45),
           (7767.5, 1180.0, 135)]
# roads whose pavements get a steel bin (road id, anchor point on the road in the cell)
BINS = [("w259277157", 7653, 1060), ("w259277157", 7682, 1116), ("w221367131", 7690, 1135),
        ("w221367118", 7741, 1102), ("w268907285", 7630, 1103)]


def _guards(cell):
    """Traffic-lane and building buffers; a tall object may stand in neither."""
    near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in RO.drivable() if not r["tunnel"] and not r["bridge"]
                              and RO.line(r).intersects(near)] or [shapely.Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.in_cell("buildings", cell)]
                           or [shapely.Point(1e7, 1e7)])
    return lane, hs


def _free(lane, hs, x, y, r=.3):
    q = Point(x, y)
    return not lane.contains(q) and not hs.contains(q) and not hs.buffer(r).contains(q.buffer(r * .6))


def _line(m, x, y, ang, r, g=None):
    """Two wooden posts, a wire and a few sheets of laundry."""
    g = ground(x, y) if g is None else g
    a = math.radians(ang + 90)
    ux, uy = math.cos(a), math.sin(a)
    for s in (-2.2, 2.2):
        px, py = x + ux * s, y + uy * s
        m.tube("wood", [(px, py, g - .05), (px, py, g + 2.1)], .045, 5, color="#6d5138")
    m.tube("metal_dark", [(x - ux * 2.2, y - uy * 2.2, g + 2.0),
                          (x + ux * 2.2, y + uy * 2.2, g + 2.0)], .015, 4, color="#3f4245")
    n = r.randint(3, 5)
    for i in range(n):
        t = -1.7 + 3.4 * (i + .5) / n + r.uniform(-.15, .15)
        cx, cy = x + ux * t, y + uy * t
        w, h = r.uniform(.55, .8), r.uniform(.7, 1.0)
        col = r.choice(CLOTH)
        m.quad("fabric", (cx - ux * w / 2, cy - uy * w / 2, g + 1.98),
               (cx + ux * w / 2, cy + uy * w / 2, g + 1.98),
               (cx + ux * w / 2 - uy * .07, cy + uy * w / 2 + ux * .07, g + 1.98 - h),
               (cx - ux * w / 2 - uy * .07, cy - uy * w / 2 + ux * .07, g + 1.98 - h), color=col)


def _veg(m, x, y, ang, r):
    """Four soil beds with low rows of greens, beside the house."""
    g = ground(x, y)
    a = math.radians(ang + 90)
    ux, uy, vx, vy = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
    rot = ang + 90
    for i in range(4):
        off = (i - 1.5) * .95 + r.uniform(-.06, .06)
        cx, cy = x + vx * off, y + vy * off
        m.box("soil", (cx, cy, g + .05), (4.0, .72, .14), rot=rot)
        m.box("grass", (cx, cy, g + .15), (3.7, .4, .18), rot=rot)


def _path(m, x, y, tx, ty, r):
    """Worn gravel desire-line from the yard spot towards the house."""
    dx, dy = tx - x, ty - y
    L = math.hypot(dx, dy)
    if L < 5:
        return
    ux, uy = dx / L, dy / L
    vx, vy = -uy, ux
    n = 8
    pts = []
    for i in range(n + 1):
        t = L * .82 * i / n
        o = r.uniform(-.3, .3) * math.sin(i * 1.7 + .4)
        pts.append((x + ux * t + vx * o, y + uy * t + vy * o))
    m.ribbon("gravel", pts, r.uniform(.8, 1.2), ground(*pts[len(pts) // 2]) + .02)


def _wood(m, x, y, r):
    """A wood pile: six logs stacked 3-2-1."""
    g = ground(x, y)
    a = math.radians(r.uniform(0, 180))
    ux, uy = math.cos(a), math.sin(a)
    for li, n in enumerate((3, 2, 1)):
        for i in range(n):
            off = (i - (n - 1) / 2) * .19
            z = g + .09 + li * .165
            bx, by = x - uy * off, y + ux * off
            m.tube("bark", [(bx - ux * .42, by - uy * .42, z), (bx + ux * .42, by + uy * .42, z)],
                   .085, 6, color="#6a4c31")


def build(cell, m, lod):
    if lod > 1:
        return
    lane, hs = _guards(cell)
    bs = {b.id: b for b in D.in_cell("buildings", cell)}
    rc = rng(cell, "court")
    for x, y, ang, hid in LINES:
        if not _free(lane, hs, x, y, .8):
            continue
        _line(m, x, y, ang, rng(hid, "line"))
        b = bs.get(hid)
        if b is not None and lod == 0:
            c = b.poly().centroid
            _path(m, x, y, c.x, c.y, rng(hid, "path"))
    for x, y, ang, hid in VEG:
        if not _free(lane, hs, x, y, .8):
            continue
        _veg(m, x, y, ang, rng(hid, "veg"))
        b = bs.get(hid)
        if b is not None and lod == 0:
            c = b.poly().centroid
            _path(m, x + 3 * math.cos(math.radians(ang)), y + 3 * math.sin(math.radians(ang)),
                  c.x, c.y, rng(hid, "path2"))
    if lod == 0:  # wood piles beside the sheds
        sheds = [b for b in D.in_cell("buildings", cell) if b.get("kind") in ("shed", "garage")]
        rc.shuffle(sheds)
        n = 0
        for b in sheds:
            if n >= 6:
                break
            c = b.poly().centroid
            a = rc.uniform(0, 2 * math.pi)
            x, y = c.x + 2.6 * math.cos(a), c.y + 2.6 * math.sin(a)
            if not _free(lane, hs, x, y, .9):
                continue
            _wood(m, x, y, rng(b.id, "wood"))
            n += 1


def place(cell):
    lane, hs = _guards(cell)
    S = surfaces(cell)
    pav = S["pavement"]
    for x, y, rot in BENCHES:
        if _free(lane, hs, x, y, .4):
            yield "furniture/bench", x, y, ground(x, y), rot, 1.0
    rbs = {r["id"]: r for r in RO.by_id().values()}
    for rid, ax, ay in BINS:
        r = rbs.get(rid)
        if r is None:
            continue
        L = RO.line(r)
        s = L.project(Point(ax, ay))
        p = L.interpolate(s)
        a1 = L.interpolate(max(0.0, s - .5))
        a2 = L.interpolate(min(L.length, s + .5))
        vx, vy = a2.x - a1.x, a2.y - a1.y
        vl = math.hypot(vx, vy) or 1
        for sgn in (1, -1):  # either side of the carriageway, on the pavement
            x = p.x - vy / vl * 3.8 * sgn
            y = p.y + vx / vl * 3.8 * sgn
            if pav.contains(Point(x, y)) and _free(lane, hs, x, y, .3):
                yield "furniture/bin_steel", x, y, ground(x, y) + .13, rng(rid, "bin").uniform(0, 360), 1.0
                break
    # hydrant at the 511-ta / 516-ta junction, postbox near the kiosk
    for name, jx, jy, rads in (("furniture/hydrant", 7702, 1162, (4.5, 5.5, 6.5)),
                               ("furniture/postbox", 7638, 1043, (5.0, 6.0, 7.0))):
        done = False
        for rad in rads:
            if done:
                break
            for a in range(0, 360, 30):
                x, y = jx + rad * math.cos(math.radians(a)), jy + rad * math.sin(math.radians(a))
                if pav.contains(Point(x, y)) and _free(lane, hs, x, y, .3):
                    yield name, x, y, ground(x, y) + .13, float(a), 1.0
                    done = True
                    break