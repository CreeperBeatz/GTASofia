"""Cell details c-10_03 (Knyazhevo, Karpuzitsa): worn gravel paths from the house doors to
the streets, the kindergarten yard with fence, sand playground and play equipment, garage
aprons, benches and bins, a few cars parked at the kerb. Nothing is invented architecture."""
import math
import shapely
from shapely.geometry import LineString, Point, box as SBox
from ks import D, ground

PATH_W, PATH_DZ, PATH_STEP = 1.5, .03, 2.5


def _box(cell):
    return SBox(*D.cells[cell]["bounds"])


def _drape(m, g, dz, step, mat="gravel", color=None):
    g = g.intersection(_box(_CELL).buffer(1.5))
    if g.is_empty or getattr(g, "area", 0) < .5:
        return
    m.drape(mat, g, dz, step, color)


_CELL = None


def _strip(m, pts, w, dz=PATH_DZ, mat="gravel", step=PATH_STEP):
    _drape(m, LineString(pts).buffer(w / 2, cap_style=2, join_style=2), dz, step, mat)


def _kerb(pts, side, ts, off):
    """(x, y, rot_deg) points offset `off` m to one side of a road polyline at fractions ts."""
    line = LineString(pts); out = []
    for t in ts:
        p = line.interpolate(t, normalized=True)
        q = line.interpolate(min(t + .02, 1), normalized=True)
        dx, dy = q.x - p.x, q.y - p.y; L = math.hypot(dx, dy) or 1
        x, y = p.x - dy / L * off * side, p.y + dx / L * off * side
        out.append((x, y, math.degrees(math.atan2(dy, dx))))
    return out


def _connect(m, cell, maxd=26, w=PATH_W):
    """A worn path from each house towards the nearest street, stopped at its wall."""
    bx = _box(cell).buffer(8)
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(bx)])
    kinds = ("house", "yes", "apartments")
    rr = [r for r in D.roads if LineString(r["pts"]).intersects(_box(cell).buffer(30))]
    for b in D.in_cell("buildings", cell):
        if (b.get("kind") or "") not in kinds:
            continue
        c = b.poly().centroid
        best = None
        for r in rr:
            line = LineString(r["pts"])
            d = line.distance(Point(c))
            if d > maxd or (best and d >= best[0]):
                continue
            t = line.project(Point(c)); q = line.interpolate(t)
            vx, vy = c.x - q.x, c.y - q.y; L = math.hypot(vx, vy) or 1
            p0 = (q.x + vx / L * 3.2, q.y + vy / L * 3.2)          # at the kerb
            pts = [p0]
            hit = LineString([p0, (c.x, c.y)]).intersection(b.poly().exterior)
            gt = getattr(hit, "geom_type", "")
            co = None
            if gt == "Point":
                co = (hit.x, hit.y)
            elif gt == "LineString" and len(hit.coords):
                co = min(hit.coords, key=lambda p: math.dist(p, p0))
            elif gt == "MultiLineString":
                cs = [p for part in hit.geoms for p in part.coords]
                co = min(cs, key=lambda p: math.dist(p, p0)) if cs else None
            if co:
                pts.append((co[0], co[1]))
            else:
                pts.append((p0[0] + vx / L * 4, p0[1] + vy / L * 4))
            g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
            if g.intersection(hs.buffer(-.3)).area > 1.0:
                continue
            best = (d, g)
        if best:
            _drape(m, best[1], PATH_DZ, PATH_STEP)


def _fence(m, pts, gap=None, h=1.05):
    """Metal yard fence: posts every ~2.4 m and two rails; a gap (gate) at `gap` (t along)."""
    line = LineString(pts); L = line.length
    n = max(2, int(L / 2.4))
    posts = [line.interpolate(i / n, normalized=True) for i in range(n + 1)]
    for p in posts:
        if gap and abs(line.project(Point(p)) - gap * L) < 1.0:
            continue                                    # no post across the gate
        m.box("metal_dark", (p.x, p.y, ground(p.x, p.y) + h / 2 - .05), (.05, .05, h), 0, "#5d6166")
    for z in (.45, .95):
        runs, cur = [], []
        for p in posts:
            t = line.project(Point(p))
            if gap and abs(t - gap * L) < 1.1:
                if len(cur) > 1: runs.append(cur)
                cur = []
            else:
                cur.append((p.x, p.y, ground(p.x, p.y) + z))
        if len(cur) > 1: runs.append(cur)
        for run in runs:
            m.tube("metal", run, .018, 4, "#6a6e73")


def build(cell, m, lod):
    global _CELL
    _CELL = cell
    step = PATH_STEP if lod == 0 else 8
    # ---- worn paths house -> street
    _connect(m, cell)
    # ---- kindergarten yard: paving from the kerb through the gate to the sand, fence
    #      kept 5.5 m off the road centreline so no post stands in the traffic lane
    _strip(m, [(-3598.6, -864.2), (-3600.0, -866.6), (-3602.6, -866.2)], 1.8, mat="paving")
    sand = Point(-3604, -866.5).buffer(3.4)
    _drape(m, sand, .05, 2.0, mat="sand")
    # fence only along the street side: south of the yard stands house w442672502
    _fence(m, [(-3611.6, -856.4), (-3603.8, -857.7), (-3598.4, -870.4), (-3598.1, -876.0)], gap=.635)
    # ---- garage aprons: worn concrete in front of the rows
    _strip(m, [(-3783, -994), (-3772, -989), (-3766, -982)], 3.0, mat="concrete", dz=.02)
    _strip(m, [(-3770, -934), (-3765, -931)], 3.0, mat="concrete", dz=.02)
    _strip(m, [(-3612, -955), (-3608, -951)], 2.5, mat="concrete", dz=.02)


def place(cell):
    # kindergarten play equipment and seating (z = ground)
    for n, x, y, rot in (("furniture/slide", -3604.5, -864.6, 200), ("furniture/swing", -3602.6, -868.8, 200),
                         ("furniture/climbing_frame", -3606.2, -870.4, 160), ("furniture/bench", -3606.0, -861.0, 122),
                         ("furniture/bin_steel", -3607.2, -861.2, 0), ("furniture/bin_steel", -3607.6, -863.6, 0)):
        yield n, x, y, ground(x, y), rot, 1.0
    # bench and bin in the yard wedge at the brick block's west corner
    for n, x, y, rot in (("furniture/bench", -3679.5, -931.5, 293), ("furniture/bin_steel", -3678.5, -932.5, 0)):
        yield n, x, y, ground(x, y), rot, 1.0
    # cars at the kerb, never in a lane or in a house
    bx = _box(cell).buffer(8)
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(bx)])
    segs = (([(-3723, -975), (-3693, -962), (-3649, -942), (-3610, -927)], -1, (.30, .62), 4.3),
            ([(-3734, -867), (-3728, -864), (-3710, -875), (-3661, -919), (-3649, -942)], -1, (.42,), 4.3),
            ([(-3722, -816), (-3687, -817), (-3674, -818), (-3635, -826), (-3623, -830)], 1, (.35, .70), 5.2),
            ([(-3797, -918), (-3756, -934)], -1, (.5,), 4.3))
    names = ("hatch", "logan", "punto", "wagon", "saloon", "compact", "vaz", "merc")
    k = 0
    for pts, side, ts, off in segs:
        for x, y, rot in _kerb(pts, side, ts, off):
            if hs.contains(Point(x, y)):
                continue
            yield "vehicles/" + names[k % len(names)], x, y, ground(x, y), rot, 1.0
            k += 1