"""Cell details c-9_03 (Knyazhevo, Milе Popйорданов): worn gravel paths from the house doors to
the streets, concrete aprons at the garages, benches and bins at the bus stop and the panel
block's yard, a few cars parked at the kerb. Nothing is invented architecture."""
import math
import shapely
from shapely.geometry import LineString, Point, box as SBox
from ks import D, ground

PATH_W, PATH_DZ, PATH_STEP = 1.5, .03, 2.5
_CELL = None


def _box(cell):
    return SBox(*D.cells[cell]["bounds"])


def _drape(m, g, dz, step, mat="gravel", color=None):
    g = g.intersection(_box(_CELL).buffer(1.5))
    if g.is_empty or getattr(g, "area", 0) < .5:
        return
    m.drape(mat, g, dz, step, color)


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
    kinds = ("house", "yes", "apartments", "garage")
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


def build(cell, m, lod):
    global _CELL
    _CELL = cell
    step = PATH_STEP if lod == 0 else 8
    # ---- worn paths house -> street
    _connect(m, cell, maxd=30)
    # ---- garage aprons: worn concrete in front of the two garage rows
    _strip(m, [(-3596, -995), (-3592, -986)], 3.0, mat="concrete", dz=.02)
    _strip(m, [(-3490, -806), (-3486, -802)], 2.5, mat="concrete", dz=.02)
    _strip(m, [(-3414, -988), (-3409, -984)], 2.5, mat="concrete", dz=.02)
    # ---- worn path across the yard between the panel block and the service road
    _strip(m, [(-3516, -976), (-3508, -968), (-3499, -962)], 1.6, mat="gravel")


def place(cell):
    # bus stop on Княжевска: bench and bin a step off the lane
    for n, x, y, rot in (("furniture/bench_iron", -3585.5, -894.0, 180), ("furniture/bin_steel", -3586.0, -896.5, 0)):
        yield n, x, y, ground(x, y), rot, 1.0
    # panel block w176766067 yard (strip between its wall and the service road)
    for n, x, y, rot in (("furniture/bench", -3506.2, -976.3, 115), ("furniture/bin_steel", -3507.0, -974.7, 0),
                         # w416596976 front yard along the service road
                         ("furniture/bench", -3491.8, -928.3, 26), ("furniture/bin_steel", -3493.2, -929.0, 0),
                         ("furniture/container_green", -3494.0, -983.0, 35)):
        yield n, x, y, ground(x, y), rot, 1.0
    # cars at the kerb, never in a lane or in a house
    bx = _box(cell).buffer(8)
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(bx)])
    segs = (([(-3597, -925), (-3579, -924), (-3565, -922), (-3458, -868)], -1, (.18, .55), 4.3),
            ([(-3591, -888), (-3595, -908)], 1, (.7,), 5.2),
            ([(-3435, -998), (-3383, -950), (-3365, -932)], 1, (.3, .6), 4.3))
    names = ("hatch", "logan", "punto", "wagon", "saloon", "compact", "vaz", "merc")
    k = 0
    for pts, side, ts, off in segs:
        for x, y, rot in _kerb(pts, side, ts, off):
            if hs.contains(Point(x, y)):
                continue
            yield "vehicles/" + names[k % len(names)], x, y, ground(x, y), rot, 1.0
            k += 1