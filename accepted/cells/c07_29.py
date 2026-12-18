"""c07_29: the quiet west end of the block rows - small courtyards between blk 20/33/128/130,
the ruined house by Кукуш, and the Via Tennis Star club at the north-east corner.
Own geometry: club fence (posts + rails), worn gravel paths people actually take,
one clothes line in the blk 128/33 courtyard, a low sandbox-free flower strip by the kindergarten.
Props: benches and waste containers at the entrances, bins by the club gate."""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

FENCE_H = 2.2          # chain-link fence of the tennis club
POST_STEP = 3.0
RAIL_H = (.45, 1.1, 1.75, 2.15)
FENCE_COL = "#4a5a50"  # faded green PVC-coated mesh frame
GATE_W = 3.0
PATH_W = 1.4
WOOD = "#6b4a33"


def _sf(cell):
    try:
        return surfaces(cell)
    except Exception:
        return {}


_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
       "wood": .06, "flowerbed": .06, "playground": .06, "path_unpaved": .02, "parking": 0.0, "bare": 0.0}


def surf_z(cell, x, y):
    for k, g in _sf(cell).items():
        if k in _DZ and g.contains(Point(x, y)):
            return ground(x, y) + _DZ[k]
    return ground(x, y) + .06


def _poly(cell, name=None, sport=None):
    for a in D.in_cell("areas", cell):
        t = a.get("tags") or {}
        if name and t.get("name") != name: continue
        if sport and t.get("sport") != sport: continue
        try:
            return shapely.geometry.Polygon(a["ring"])
        except Exception:
            pass
    return None


def _fence(m, line, gate_at=None, lod=0):
    """Posts + horizontal rails along a 2D line, z from terrain. gate_at: arc-length of a gap."""
    if lod > 0: return
    L = line.length
    pts = [line.interpolate(s) for s in [i * POST_STEP for i in range(int(L / POST_STEP) + 1)]]
    if pts[-1].distance(line.interpolate(L)) > .3: pts.append(line.interpolate(L))
    prev = None
    for p in pts:
        s = line.project(p)
        if gate_at is not None and abs(s - gate_at) < GATE_W / 2: prev = None; continue
        z = ground(p.x, p.y)
        m.tube("metal_dark", [(p.x, p.y, z), (p.x, p.y, z + FENCE_H)], .045, 4, FENCE_COL)
        if prev is not None:
            for h in RAIL_H:
                m.tube("metal", [(prev.x, prev.y, ground(prev.x, prev.y) + h), (p.x, p.y, ground(p.x, p.y) + h)], .016, 4, FENCE_COL)
        prev = p


def _worn(m, a, b, w=PATH_W):
    """One worn gravel path segment a->b, draped on the terrain."""
    line = LineString([a, b])
    strip = line.buffer(w / 2, cap_style=2, join_style=2)
    m.drape("gravel", strip, .035, 2)


def build(cell, m, lod):
    bx = D.cells[cell]["bounds"]
    cellbox = sbox(*bx)
    r = rng(cell, "details")

    # ---- tennis club fence: the mapped club boundary, clipped to this cell
    club = _poly(cell, name="Via Tennis Star")
    if club is not None:
        ring = list(club.exterior.coords)
        # walk the boundary, keep the parts inside (or on the edge of) the cell, fence them
        keep = cellbox.buffer(.6)
        cur = []
        for i in range(len(ring) - 1):
            a, b = Point(ring[i]), Point(ring[i + 1])
            n = max(2, int(a.distance(b)))
            for k in range(n + 1):
                p = Point(a.x + (b.x - a.x) * k / n, a.y + (b.y - a.y) * k / n)
                if keep.contains(p):
                    cur.append((p.x, p.y))
                else:
                    if len(cur) > 3:
                        _fence(m, LineString(cur), lod=lod)
                    cur = []
        if len(cur) > 3:
            _fence(m, LineString(cur), lod=lod)
        # gate on the south edge, facing the courtyard and the worn path beyond
        sx = club.bounds[0] + (club.bounds[2] - club.bounds[0]) * .45
        gline = club.boundary
        gp = gline.interpolate(gline.project(Point(sx, club.bounds[1] - 5)))
        if cellbox.buffer(1).contains(gp):
            # worn path from the gate south into the courtyard
            _worn(m, (gp.x, gp.y), (gp.x - 6, gp.y - 9))
            _worn(m, (gp.x - 6, gp.y - 9), (gp.x - 16, gp.y - 14), w=1.1)

    # ---- worn paths in the courtyards (what people actually walk)
    # blk 33 entrance towards the service road to the south
    _worn(m, (-316, 4252), (-310, 4240))
    _worn(m, (-310, 4240), (-300, 4232), w=1.1)
    # blk 128 courtyard towards the blk 33 entrance
    _worn(m, (-322, 4233), (-316, 4242), w=1.1)
    # kindergarten yard towards the west, from the service-road head
    _worn(m, (-224, 4252), (-236, 4248), w=1.2)

    if lod > 0: return

    # ---- clothes line in the blk 128 / blk 33 courtyard
    for (a, b) in [((-330, 4235), (-318, 4238)), ((-318, 4238), (-306, 4241))]:
        za, zb = ground(*a), ground(*b)
        for p, z in ((a, za), (b, zb)):
            m.tube("metal", [(p[0], p[1], z), (p[0], p[1], z + 2.3)], .03, 5, "#8a8f94")
        m.tube("metal", [(a[0], a[1], za + 2.2), (b[0], b[1], zb + 2.2)], .006, 3, "#c9c9c9")
        m.tube("metal", [(a[0], a[1], za + 1.7), (b[0], b[1], zb + 1.7)], .006, 3, "#c9c9c9")

    # ---- low flower bed strip with tyre edging in the blk 128 courtyard
    fb = shapely.geometry.Polygon([(-329.5, 4230.3), (-318.8, 4229.3), (-318.6, 4231.0), (-329.3, 4232.0)])
    m.drape("soil", fb, .10, 2)
    for i in range(5):                                   # old tyres as edging
        t = i / 4
        x, y = -328 + 8.5 * t + r.uniform(-.2, .2), 4229.6 - .3 * t + r.uniform(-.2, .2)
        m.revolve("rubber", [(.30, 0), (.34, .05), (.34, .16), (.30, .21)], (x, y, ground(x, y) + .04), 8, "#3a3a3c")


def place(cell):
    r = rng(cell, "place")
    # benches: one by blk 33's long wall, one by the kindergarten, one at the club gate
    for (x, y, rot) in [(-318, 4240, 20), (-231, 4255, 20), (-244, 4336, 180)]:
        yield "furniture/bench_iron", x, y, surf_z(cell, x, y), rot, .95 + .1 * r.random()
    yield "furniture/bin_steel", -308.5, 4249, surf_z(cell, -308.5, 4249), r.uniform(0, 360), 1.0
    yield "furniture/bin_steel", -233, 4253, surf_z(cell, -233, 4253), r.uniform(0, 360), 1.0
    # waste containers at the blk 128 stair entrance (a group of two, as always)
    for i in range(2):
        x, y = -322 + 1.7 * i, 4238
        yield "furniture/container" if i else "furniture/container_green", x, y, surf_z(cell, x, y), -90 + r.uniform(-3, 3), 1.0
    # a couple of bikes leaning by the kindergarten
    yield "furniture/bollard", -229.5, 4254.5, surf_z(cell, -229.5, 4254.5), 0, 1.0
    yield "furniture/bollard", -232.5, 4254.8, surf_z(cell, -232.5, 4254.8), 0, 1.0