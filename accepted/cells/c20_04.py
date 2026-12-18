"""c20_04 (south-west Lozenets): the Japanese garden — the courtyard of the Marinela
complex between Червена стена and the boulevard — with its winding gravel walks and
benches, plus worn gravel paths to the front doors of the 1970s–90s blocks along
Любата and Червена стена. The big car park south of the hotel is laid by ground/areas.
Sizes in metres, everything on ground(x, y)."""
import math
from shapely.geometry import Point, Polygon, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c20_04"
CB = sbox(2200.0, -800.0, 2400.0, -600.0)          # cell box x0 y0 x1 y1

GRAV_DZ = 0.085     # gravel over grass (grass drapes sit at .06, pavements at .13)

# Japanese garden (the Marinela courtyard), west half: main walk from the footway at
# (2392,-624) south-west along the wing, then a branch back to the footway at (2385,-647)
GARDEN_MAIN = [(2392, -624), (2380, -627), (2368, -632), (2358, -638),
               (2352, -646), (2350, -654), (2354, -660), (2360, -664)]
GARDEN_BRANCH = [(2368, -632), (2378, -640), (2385, -647)]
BENCHES = [(2364.0, -638.0, 140), (2354.5, -650.0, 185)]     # x, y, rot (facing the walk)


def _gravel(m, pts, width):
    m.ribbon("gravel", pts, width, lambda xs, ys: ground(xs, ys) + GRAV_DZ)


def _courtyards(m):
    """Worn gravel paths from the pavement to the front doors of the small blocks."""
    S = surfaces(CELL)
    keep = ("yard", "grass", "bare")
    forbidden = [Polygon(a["ring"]) for a in D.in_cell("areas", CELL)
                 if a["kind"] in ("landuse=construction", "leisure=park", "leisure=garden",
                                  "amenity=school", "leisure=playground", "amenity=parking",
                                  "leisure=outdoor_seating")]
    roads = [(LineString(r["pts"]), (r.get("width") or 6.0) / 2) for r in D.in_cell("roads", CELL)
             if r.get("kind") in ("residential", "service")]
    blds = [(Polygon(b["ring"], b.get("holes") or ()), b["id"]) for b in D.in_cell("buildings", CELL)]

    def surface_ok(x, y):
        return any(v is not None and not v.is_empty and v.contains(Point(x, y))
                   for k, v in S.items() if k in keep)

    r = rng(CELL, "court")
    starts, n = [], 0
    for p, bid in blds:
        if n >= 6:
            break
        if p.area > 2600:
            continue
        q = p.representative_point()
        best, bd = None, 1e9
        for ln, hw in roads:
            d = p.exterior.distance(ln)
            if d < bd:
                best, bd = ln, d
        if best is None or bd < 4 or bd > 28:
            continue
        a = best.interpolate(best.project(q))
        dx, dy = q.x - a.x, q.y - a.y
        d = math.hypot(dx, dy) or 1.0
        dx, dy = dx / d, dy / d
        start = (a.x + dx * (min(bd, 26) * .35 + 2.2), a.y + dy * (min(bd, 26) * .35 + 2.2))
        end = p.exterior.interpolate(p.exterior.project(Point(start)))
        if not (CB.buffer(-1).contains(Point(start)) and CB.buffer(-1).contains(Point(end))):
            continue
        de = math.hypot(end.x - start[0], end.y - start[1])
        if de < 4 or de > 26:
            continue
        bad = False
        for t in (.25, .5, .75):
            x = start[0] + (end.x - start[0]) * t
            y = start[1] + (end.y - start[1]) * t
            if R.in_lane(x, y, 0.8) or not surface_ok(x, y):
                bad = True
                break
            for other, oid in blds:
                if oid != bid and other.distance(Point(x, y)) < 1.0:
                    bad = True
                    break
            if bad:
                break
            for f in forbidden:
                if f.distance(Point(x, y)) < 0.5:
                    bad = True
                    break
            if bad:
                break
        if bad:
            continue
        if any(math.hypot(sx - start[0], sy - start[1]) < 9 for sx, sy in starts):
            continue
        starts.append(start)
        bend = r.uniform(-2.0, 2.0)
        mid = ((start[0] + end.x) / 2 - dy * bend, (start[1] + end.y) / 2 + dx * bend)
        m.ribbon("gravel", [start, mid, (end.x, end.y)], r.uniform(1.3, 1.7),
                 lambda xs, ys: ground(xs, ys) + GRAV_DZ)
        n += 1


def build(cell, m, lod):
    _gravel(m, GARDEN_MAIN, 1.7)
    _gravel(m, GARDEN_BRANCH, 1.4)
    if lod:
        return
    _courtyards(m)


def place(cell):
    for x, y, rot in BENCHES:
        yield "furniture/bench", x, y, ground(x, y) + 0.06, rot, 1.0
