"""c23_12 - Rakovski / Lyuben Karavelov / 13-ти март / Васил Левски, centre of Sofia.

Dense pre-war and post-war low-rise: memorial plaques on the facades (six mapped people),
worn gravel footpaths cut through the courtyard yards, a few benches and bins where the
shops and entrances are. Nothing invented: every prop sits on mapped free ground.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, Wall

CELL = "c23_12"

# ---- sizes (m) ----------------------------------------------------------------
PLAQUE_W, PLAQUE_H = 0.55, 0.72        # bronze plaque on the facade
PLAQUE_Z = 1.55                        # its lower edge above the pavement
PLAQUE_OUT = 0.055                     # how far it stands off the wall
PATH_W = 1.35                          # worn courtyard footpath
PATH_DZ = 0.035                        # above the yard surface
PATH_MIN = 10.0                        # only yards bigger than this get a path


def _nearest_wall(x, y, reach=7.0):
    """(Wall, u) of the closest building wall to x,y within reach metres, facing it."""
    best, bd = None, reach
    for b in D.buildings:
        cx, cy = b["centre"]
        if (cx - x) ** 2 + (cy - y) ** 2 > (reach + 40) ** 2:
            continue
        R = b["ring"]
        for i in range(len(R)):
            p, q = R[i], R[(i + 1) % len(R)]
            w = Wall(p, q, 0, 1)
            u, v = w.L * 0.5, 0.0
            d = w.d
            u = (x - p[0]) * d[0] + (y - p[1]) * d[1]
            if not (-0.5 < u < w.L + 0.5):
                continue
            u = min(max(u, 0.4), w.L - 0.4)
            px, py = w.at(u, 0)[:2]
            dist = math.hypot(px - x, py - y)
            if dist < bd:
                # only walls whose outward side faces the point
                if (px - x) * w.n[0] + (py - y) * w.n[1] < -0.05:
                    continue
                best, bd = (b, w, u), dist
    return best


def plaques(m, lod):
    """The six mapped memorials: small bronze plaques on the facade they belong to."""
    for p in D.points.get("memorial", []):
        if p.get("cell") != CELL:
            continue
        x, y = p["x"], p["y"]
        hit = _nearest_wall(x, y)
        z = ground(x, y)
        if hit is None:
            # no wall near: a small stone pedestal with the plate on top
            m.box("stone", (x, y, z + 0.3), (0.42, 0.42, 0.6), 0, "#9b968a")
            m.box("metal", (x, y, z + 0.78), (0.5, 0.06, 0.36), 0, "#6a5637")
            continue
        b, w, u = hit
        # the memorial point sits on the door: move the plaque beside the entrance
        side = 1.35 if u < w.L * 0.5 else -1.35
        u = min(max(u + side, 0.5), w.L - 0.5)
        zb = max(ground(*w.at(u, 0)[:2]), b.z0)
        w = w.sub(u - 1.0, u + 1.0, zb, zb + 3.0)      # wall frame sitting on the ground
        u = 1.0
        v = PLAQUE_Z
        if lod >= 1:
            m.block("metal", w, u - PLAQUE_W / 2, v, PLAQUE_W, PLAQUE_H, 0, PLAQUE_OUT, "#5f4e33")
            continue
        m.block("metal", w, u - PLAQUE_W / 2 - 0.03, v - 0.03, PLAQUE_W + 0.06, PLAQUE_H + 0.06, 0, PLAQUE_OUT * 0.6, "#4c3f2a")
        m.block("metal", w, u - PLAQUE_W / 2, v, PLAQUE_W, PLAQUE_H, 0, PLAQUE_OUT, "#7a6540")
        m.block("metal", w, u - PLAQUE_W / 2 + 0.05, v + 0.06, PLAQUE_W - 0.1, PLAQUE_H - 0.12,
                PLAQUE_OUT - 0.015, PLAQUE_OUT, "#8d7748")


def _mbr_angle(poly):
    co = list(poly.minimum_rotated_rectangle.exterior.coords)
    best, ba = -1, 0.0
    for i in range(len(co) - 1):
        d = math.hypot(co[i + 1][0] - co[i][0], co[i + 1][1] - co[i][1])
        if d > best:
            best = d
            ba = math.degrees(math.atan2(co[i + 1][1] - co[i][1], co[i + 1][0] - co[i][0]))
    return ba


def worn_paths(m, lod):
    """Gravel footpaths through the big courtyard yards, along their long axis."""
    sf = surfaces(CELL)
    yard = sf.get("yard")
    if yard is None:
        return
    parts = list(yard.geoms) if yard.geom_type == "MultiPolygon" else [yard]
    for g in sorted(parts, key=lambda g: -g.area)[:4]:
        if g.area < 250:
            continue
        r = rng(round(g.centroid.x), round(g.centroid.y), "c23_12_path")
        ang = math.radians(_mbr_angle(g) + r.uniform(-8, 8))
        c = g.centroid
        L = math.hypot(g.bounds[2] - g.bounds[0], g.bounds[3] - g.bounds[1])
        a = (c.x - math.cos(ang) * L, c.y - math.sin(ang) * L)
        b = (c.x + math.cos(ang) * L, c.y + math.sin(ang) * L)
        strip = LineString([a, b]).buffer(PATH_W / 2, resolution=2)
        worn = strip.intersection(g.buffer(-0.7))
        if worn.is_empty or worn.area < PATH_MIN:
            continue
        m.drape("gravel", worn, PATH_DZ, step=2, color="#d9d2c2")
        # a second, shorter path crossing the first in the smaller yards
        if g.area < 1200:
            ang2 = ang + math.pi / 2 + r.uniform(-0.2, 0.2)
            strip = LineString([(c.x - math.cos(ang2) * L, c.y - math.sin(ang2) * L),
                                (c.x + math.cos(ang2) * L, c.y + math.sin(ang2) * L)]).buffer(PATH_W / 2 * 0.9, resolution=2)
            worn2 = strip.intersection(g.buffer(-0.7))
            if not worn2.is_empty and worn2.area > PATH_MIN:
                m.drape("gravel", worn2, PATH_DZ, step=2, color="#d9d2c2")


def build(cell, m, lod):
    if cell != CELL:
        return
    if lod > 1:
        return
    plaques(m, lod)
    worn_paths(m, lod)


def place(cell):
    """Free ground this cell still misses: courtyard seats, bins by the shops, bike racks."""
    if cell != CELL:
        return
    from ks import roads as R
    sf = surfaces(CELL)

    def free(x, y):
        for k, g in sf.items():
            if k in ("building", "carriageway", "tram_bed", "water", "cut") and g is not None and g.covers(Point(x, y)):
                return False
        return not R.in_lane(x, y, 0.3)

    def emit(name, x, y, rot, dz=0.06, scale=1.0):
        x, y = R.push_out(x, y, 0.4) or (x, y)
        if not free(x, y):
            return
        yield name, x, y, float(ground(x, y)) + dz, rot, scale

    # benches in the two courtyard yards, under the trees
    yield from emit("furniture/bench_iron", 2903.5, 921.5, 160)
    yield from emit("furniture/bench_iron", 2852.0, 917.5, 20)
    # bins where the shop clusters are (Rakovski 180-182, Karavelov corner, 13-ти март 14)
    yield from emit("furniture/bin_steel", 2845.0, 827.5, 0)
    yield from emit("furniture/bin_steel", 2922.0, 903.5, 90)
    yield from emit("furniture/bin_stone", 2936.5, 880.5, 0, scale=0.95)
    # bike racks by the cafe row on Rakovski and the Karavelov corner
    yield from emit("furniture/bike_rack", 2857.0, 856.0, 90)
    yield from emit("furniture/bike_rack", 2933.0, 902.0, 115)