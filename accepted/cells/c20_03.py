"""c20_03 (south-west Lozenets): the 21. СУ „Христо Ботев“ yard — the paved walk up from
the steps by Люботрън to the school door, with the school playground beside it — the
little park by Кап. Тодор Ночев with its two playgrounds and gravel spurs off the
footway, and worn gravel paths between the 7-floor rows along Голо бърдо and Люботрън.
Sizes in metres, everything on ground(x, y)."""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c20_03"
CB = sbox(2200.0, -1000.0, 2400.0, -800.0)          # cell box x0 y0 x1 y1

PAVE_TOUCH = 0.15   # paved paths that meet an existing pavement (pavements sit at .13)
GRAV_DZ = 0.085     # gravel over grass/yard (those drapes sit at .045-.06)

# school walk: from the footway at the top of the steps to the school's south door
SCHOOL_WALK = [(2225, -972), (2227, -962), (2230, -950), (2232, -940), (2232, -930)]
SCHOOL_SPUR = [(2228, -957), (2232, -962), (2234, -964)]
SAND_SCHOOL = (2235.0, -966.0, 6.5, 5.5)            # cx, cy, rx, ry
# park w302587144: two playgrounds marked on the map, gravel spurs off the footway
PARKS = [((2362.5, -878.9, 5.0, 5.0), [(2357, -875), (2360.5, -877.5)]),
         ((2347.9, -903.5, 4.5, 4.5), [(2352, -899), (2349, -901)])]


def _ellipse(cx, cy, rx, ry, n=18):
    return Polygon([(cx + rx * math.cos(2 * math.pi * i / n),
                     cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)])


def _paved(m, pts, width, dz, step=2.0):
    g = LineString(pts).buffer(width / 2, cap_style=2).intersection(CB)
    if g.is_empty:
        return
    m.drape("paving", g, dz, step)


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
    step = 2 if lod == 0 else 6
    _paved(m, SCHOOL_WALK, 2.4, PAVE_TOUCH, step)
    _paved(m, SCHOOL_SPUR, 1.4, 0.13, step)
    for (cx, cy, rx, ry), spur in PARKS:
        _gravel(m, spur, 1.2)
        g = _ellipse(cx, cy, rx, ry).intersection(CB)
        if not g.is_empty:
            m.drape("sand", g, GRAV_DZ, step, "#dfe1df")
    # school playground sand
    g = _ellipse(*SAND_SCHOOL).intersection(CB)
    if not g.is_empty:
        m.drape("sand", g, GRAV_DZ, step, "#dfe1df")
    if lod:
        return
    _courtyards(m)


def place(cell):
    # school playground (w point 2235,-966)
    z = lambda x, y: ground(x, y) + GRAV_DZ
    yield "furniture/slide", 2233.5, -964.5, z(2233.5, -964.5), 200, 1.0
    yield "furniture/swing", 2237.0, -967.0, z(2237, -967), 20, 1.0
    yield "furniture/climbing_frame", 2234.0, -969.0, z(2234, -969), 90, 1.0
    yield "furniture/bench", 2230.5, -955.0, ground(2230.5, -955) + 0.06, 190, 1.0
    # park playgrounds (w points 2362.5,-878.9 and 2347.9,-903.5)
    yield "furniture/slide", 2361.0, -877.5, z(2361, -877.5), 210, 0.9
    yield "furniture/swing", 2364.5, -880.0, z(2364.5, -880), 30, 0.9
    yield "furniture/slide", 2346.5, -902.3, z(2346.5, -902.3), 225, 0.85
    yield "furniture/swing", 2349.7, -904.7, z(2349.7, -904.7), 45, 0.85
    yield "furniture/spring_rider", 2346.2, -905.6, z(2346.2, -905.6), 0, 0.85
