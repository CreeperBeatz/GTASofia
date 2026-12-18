"""c56_08 - the workshop row on the gravel service road "Подполк. Васил Златарев" and the
asphalt loop behind it: twelve single-storey industrial units, three corrugated shed-houses,
bike parking at the north end. What the generic modules leave empty here: gravel forecourts
worn in front of the workshop doors, dirt paths from forecourt to road, soil scuff at the
doors, container and trash-bag groups by the warehouses, parked work vans, a few street
lamps on the service roads and bike racks at the two mapped bicycle parkings.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# drape heights: above the terrain patches (soil .045 .. grass_dry .06), the grass surface
# (.06) and the concrete apron (.08), with >= 2 cm between layers, and below the 0.2 m
# "stands in a lane" threshold. Tints: the soil texture is russet, a cool tint pulls it to
# dusty grey earth like the terrain module's own soil patches.
GZ, SZ = .13, .10
SOIL_T, GRAVEL_T = "#a4bcd2", "#d6d4ce"
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
       "wood": .06, "flowerbed": .06, "industrial": .05, "bare": .05, "parking": .05,
       "path_unpaved": .02}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_OPEN = ("yard", "industrial", "grass", "bare", "path_unpaved", "parking", "path_paved")
# worn dirt only on earthy surfaces: soil drapes must not stain the paved footways
_DIRT = ("yard", "industrial", "grass", "bare", "path_unpaved", "parking")

# halls that get a gravel forecourt + a worn path to the road
_PATHS = ("w221456751", "w221456478", "w167326967", "w221456704", "w221456388", "w221456387", "w385182436")
_HALLS = _PATHS + ("w221456479", "w221456585", "w385182433", "w385182443", "w385182435")
_SHEDS = ("m2954620066", "m2941420093", "m2942020107")


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
    return None


def _door(b, rd_max=30.):
    """(p, q, normal, edge angle deg, length) of the free edge facing the nearest street."""
    free = [e for e in b.edges if e["party"] < .5 and (e.get("road_dist") if e.get("road_dist") is not None else 99) < rd_max]
    if not free: return None
    e = min(free, key=lambda e: e.get("road_dist") if e.get("road_dist") is not None else 99)
    if e["len"] < 2.: return None
    i = e["i"]; p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
    nx, ny = e["normal"]
    return p, q, (nx, ny), math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), e["len"]


def _near_road(x, y, dmax=45.):
    """Nearest point of a drivable road and its angle, within dmax."""
    best, bd = None, dmax
    for r in R.drivable():
        if len(r["pts"]) < 2: continue
        g = LineString(r["pts"]); d = g.distance(Point(x, y))
        if d < bd:
            bd, best = d, g
    if best is None: return None
    p = best.interpolate(best.project(Point(x, y)))
    a, b = best.interpolate(max(0., best.project(Point(x, y)) - .5)), best.interpolate(min(best.length, best.project(Point(x, y)) + .5))
    return p.x, p.y, math.degrees(math.atan2(b.y - a.y, b.x - a.x))


def build(cell, m, lod):
    if lod > 0: return
    sf = surfaces(cell)
    allowed = shapely.union_all([sf[k] for k in _OPEN if k in sf]) if any(k in sf for k in _OPEN) else None
    if allowed is None: return
    dirt = shapely.union_all([sf[k] for k in _DIRT if k in sf]) if any(k in sf for k in _DIRT) else None
    r = rng(cell, "yard")
    for bid in _HALLS + _SHEDS:
        b = D.by_id.get(bid)
        if b is None: continue
        d = _door(b)
        if d is None:
            continue
        p, q, (nx, ny), ang, L = d
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        if bid in _SHEDS:                       # shed-houses: a worn soil yard, no forecourt
            g = Point(mx + nx * 2.2, my + ny * 2.2).buffer(r.uniform(2.2, 3.0), 14).intersection(dirt)
            if not g.is_empty and g.area > 3: m.drape("soil", g, SZ, 2, SOIL_T)
            continue
        depth = r.uniform(2.6, 3.6)             # gravel forecourt along the door edge
        fore = Polygon([p, q, (q[0] + nx * depth, q[1] + ny * depth), (p[0] + nx * depth, p[1] + ny * depth)])
        g = fore.intersection(allowed)
        if not g.is_empty and g.area > 3: m.drape("gravel", g, GZ, 2, GRAVEL_T)
        g = Point(mx + nx * 1.0, my + ny * 1.0).buffer(r.uniform(1.1, 1.9), 12).intersection(dirt)   # scuff at the door
        if not g.is_empty and g.area > 1: m.drape("soil", g, SZ, 2, SOIL_T)
        if bid in _PATHS:                       # worn dirt path from the forecourt to the road
            road = _near_road(mx + nx * depth, my + ny * depth)
            if road:
                rx, ry, _ = road
                line = LineString([(mx + nx * (depth - .3), my + ny * (depth - .3)), (mx + nx * (depth + 1.2), my + ny * (depth + 1.2)), (rx, ry)])
                g = line.buffer(.7, cap_style=2).intersection(dirt)
                if not g.is_empty and g.area > 2: m.drape("soil", g, SZ, 2, SOIL_T)


def place(cell):
    sf = surfaces(cell)
    bx = cell_box(cell)
    r = rng(cell, "props")
    out = []

    def ok(x, y, gap=.8):
        """True when a prop may stand here: inside the cell, out of lanes and buildings."""
        if not bx.buffer(-1.).contains(Point(x, y)): return False
        c = _cls(sf, x, y)
        if c in _BLOCK or c is None: return False
        if R.in_lane(x, y, .3): return False
        return True

    def put(name, x, y, rot, dz=None):
        c = _cls(sf, x, y)
        if c in _BLOCK or c is None:
            q = R.push_out(x, y, .55)
            if q is None or not ok(q[0], q[1]): return
            x, y = q; c = _cls(sf, x, y)
        if not ok(x, y): return
        out.append((name, x, y, float(ground(x, y)) + (dz if dz is not None else _DZ.get(c, 0.)), rot + r.uniform(-4, 4), 1.0))

    # container groups and bins by the warehouse doors
    for bid, kit in (("w167326967", (("furniture/container", 5.0), ("furniture/container", -5.5), ("furniture/trashbag", 6.2), ("furniture/trashbag", -4.3))),
                     ("w221456388", (("furniture/container_green", -4.0), ("furniture/trashbag", -2.6), ("furniture/trashbag", 3.2))),
                     ("w221456751", (("furniture/container", 12.0), ("furniture/container", -14.0), ("furniture/trashbag", -12.8))),
                     ("w221456387", (("furniture/container", 8.0), ("furniture/trashbag", 9.2)))):
        b = D.by_id.get(bid)
        if b is None: continue
        d = _door(b, 40.)
        if d is None: continue
        p, q, (nx, ny), ang, L = d
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        for name, off in kit:
            put(name, mx + nx * 2.4 + ux * off, my + ny * 2.4 + uy * off, ang)
    for bid, off in (("w221456478", 2.0), ("w385182443", -1.5), ("w385182433", 1.0), ("w221456479", 4.0)):
        b = D.by_id.get(bid)
        if b is None: continue
        d = _door(b, 40.)
        if d is None: continue
        p, q, (nx, ny), ang, L = d
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        put("furniture/bin_steel", mx + nx * 1.8 + ux * off, my + ny * 1.8 + uy * off, ang + 90)
    # work vans parked on the forecourts, yards by the shed-houses
    for bid, vn, off, dist in (("w221456751", "vehicles/ducato", 18.0, 2.0),
                               ("w167326967", "vehicles/minivan", -12.0, 2.0),
                               ("w385182436", "vehicles/punto", 3.0, 2.2),
                               ("m2954620066", "vehicles/vaz", 0.0, 3.0),
                               ("m2942020107", "vehicles/vaz", 2.0, 3.5)):
        b = D.by_id.get(bid)
        if b is None: continue
        d = _door(b, 60.)
        if d is None: continue
        p, q, (nx, ny), ang, L = d
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        put(vn, mx + nx * dist + ux * off, my + ny * dist + uy * off, ang)
    # bike racks at the two mapped bicycle parkings
    for x, y in ((9531.14, 173.68), (9549.6, 168.36)):
        road = _near_road(x, y, 25.)
        put("furniture/bike_rack", x, y, road[2] if road else 0.)
    # street lamps on the two service roads through the site
    for rid in ("w221456386", "w221456969"):
        road = next((x for x in D.roads if x["id"] == rid), None)
        if road is None or len(road["pts"]) < 2: continue
        g = LineString(road["pts"])
        s = r.uniform(18., 30.)
        side = 1.
        while s < g.length - 10.:
            p = g.interpolate(s)
            a, b = g.interpolate(max(0., s - .5)), g.interpolate(min(g.length, s + .5))
            tx, ty = b.x - a.x, b.y - a.y; tl = math.hypot(tx, ty) or 1.
            nx, ny = -ty / tl * side, tx / tl * side
            x, y = p.x + nx * 3.4, p.y + ny * 3.4
            if bx.buffer(-2.).contains(Point(x, y)) and not R.in_lane(x, y, .3):
                c = _cls(sf, x, y)
                if c not in _BLOCK and c is not None:
                    out.append(("lights/" + ("lamp_conc" if r.random() < .5 else "lamp_steel"), x, y,
                                float(ground(x, y)) + _DZ.get(c, 0.), math.degrees(math.atan2(-ny, -nx)), 1.0))
            s += r.uniform(38., 55.); side = -side
    yield from out