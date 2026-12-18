"""c59_09: NPZ Iskar north - a yard of small warehouses and workshops behind the old
Izkar lane, with a strip of shop containers on the east and a few village houses
where the lane bends. Nothing grand: gravel aprons, worn dirt tracks between the
sheds, garbage containers by the doors, low fences and clothes lines at the houses,
two transformer kiosks, lamps and a parked car or two along the roads.
"""
import math
import shapely
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae"]
_FENCE = ["#d8d4c8", "#8fa08e", "#b9b4a6", "#8a6a48"]


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved", "industrial"))
    free = U(("yard", "grass", "bare")).difference(blocked).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _pole(m, x, y, h, mat, t=.08, color=None):
    m.box(mat, (x, y, ground(x, y) + h / 2), (t, t, h), color=color)


def _seg(free, x0, y0, x1, y1):
    """the segment if every point on it (sampled every 0.6 m) may stand on free ground,
    else a shorter centred piece, else None"""
    L = math.hypot(x1 - x0, y1 - y0)
    def ok(t0, t1):
        n = max(2, math.ceil((t1 - t0) * L / .6))
        return all(free.contains(Point(x0 + (x1 - x0) * (t0 + (t1 - t0) * i / n),
                                       y0 + (y1 - y0) * (t0 + (t1 - t0) * i / n))) for i in range(n + 1))
    if ok(0, 1):
        return (x0, y0, x1, y1)
    for k in (.75, .5, .3):
        t0, t1 = (1 - k) / 2, (1 + k) / 2
        if ok(t0, t1):
            return (x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)
    return None


def _clothesline(m, x0, y0, x1, y1, r):
    h = 1.8
    _pole(m, x0, y0, h, "metal_dark", .07)
    _pole(m, x1, y1, h, "metal_dark", .07)
    z0, z1 = ground(x0, y0) + h, ground(x1, y1) + h
    L = math.hypot(x1 - x0, y1 - y0)
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    m.box("metal_dark", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - .04), (L, .022, .022), rot=a)
    for i in range(r.randint(1, 3)):
        t = (i + 1) / 4 + r.uniform(-.06, .06)
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        cz = z0 + (z1 - z0) * t
        ln = r.uniform(.55, .9)
        m.box("fabric", (cx, cy, cz - ln / 2 - .05), (r.uniform(.5, .85), .03, ln), rot=a, color=r.choice(_CLOTH))


def _woodpile(m, x, y, a, r):
    z = ground(x, y)
    m.box("wood", (x, y, z + .3), (1.15, .7, .6), rot=a, color="#7d6046")


def _garden(m, poly, r):
    m.drape("soil", poly, .09, 2.0)
    for _ in range(r.randint(1, 2)):
        p = poly.representative_point()
        q = poly.intersection(sbox(p.x - 1.6, p.y - 1.2, p.x + 1.6, p.y + 1.2))
        if q.is_empty: continue
        pt = q.representative_point()
        kit.add(m, "tree/shrub", 0, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .08), rot=r.uniform(0, 360), scale=r.uniform(.35, .5))


def _fence(m, x0, y0, x1, y1, color):
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5: return
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    h = 1.05
    n = max(2, round(L / 2.4))
    for i in range(n + 1):
        t = i / n
        _pole(m, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, h, "wood", .09, color)
    zm = ground((x0 + x1) / 2, (y0 + y1) / 2)
    for vv in (h - .12, h * .52):
        m.box("wood", ((x0 + x1) / 2, (y0 + y1) / 2, zm + vv), (L, .05, .1), rot=a, color=color)


def _track(m, ground_area, x0, y0, x1, y1, w=3.0):
    """a worn dirt track: soil laid just over the grass, clipped to free ground"""
    from shapely.geometry import LineString
    strip = LineString([(x0, y0), (x1, y1)]).buffer(w / 2, cap_style=2).intersection(ground_area)
    if not strip.is_empty and strip.area > 4:
        m.drape("soil", strip, .045, 2.5)


def _apron(m, poly):
    """gravel apron in front of a shed door"""
    m.drape("gravel", poly, .05, 2.5)


def _pallet(m, x, y, z, a, r, tx, ty):
    """one wooden pallet, optionally with a crate or barrels beside it along the wall (tx, ty)"""
    m.box("wood", (x, y, z + .09), (1.2, .8, .18), rot=a, color="#857057")
    k = r.random()
    if k < .35:                                                     # a second pallet on top
        m.box("wood", (x + r.uniform(-.06, .06), y + r.uniform(-.06, .06), z + .27), (1.2, .8, .18), rot=a + r.uniform(-4, 4), color="#8f7a5e")
        if r.random() < .5:
            m.box("wood", (x, y, z + .55), (.75, .55, .56), rot=a + r.uniform(-8, 8), color="#8d785c")
    elif k < .7:                                                    # a crate beside it
        t = r.uniform(-1.0, 1.0)
        m.box("wood", (x + tx * t, y + ty * t, z + .28), (.68, .55, .56), rot=a + r.uniform(-12, 12), color="#8d785c")
    else:                                                            # two barrels
        for dx in (r.uniform(.5, .9), -r.uniform(.5, .9)):
            a0 = r.uniform(0, 45)
            m.prism("metal", [(x + tx * dx + .3 * math.cos(math.radians(45 * i + a0)),
                               y + ty * dx + .3 * math.sin(math.radians(45 * i + a0))) for i in range(8)],
                    z, z + .88, color=r.choice(["#6d7a72", "#7b5a42", "#77756c"]))


def _clutter(m, bid, sf, cell):
    """pallets, crates and barrels along the sheds' walls, on free ground only"""
    b = D.by_id[bid]
    r = rng(bid, "clutter")
    allp = [D.by_id[q["id"]].poly() for q in D.in_cell("buildings", cell)]
    ring = [tuple(p) for p in b.ring]
    n = len(ring)
    cen = b.poly().centroid
    for _ in range(r.randint(4, 7)):
        i = r.randrange(n)
        p, q = ring[i], ring[(i + 1) % n]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if L < 3: continue
        ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = -uy, ux                                             # point away from the wall
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        if nx * (cen.x - mx) + ny * (cen.y - my) > 0: nx, ny = -nx, -ny
        for d in (0.9, 1.6):                                         # hug the wall, stay on free ground
            x0, y0 = mx + nx * d, my + ny * d
            probes = [(x0 + ux * t + nx * w, y0 + uy * t + ny * w)
                      for t in (0, 1.45, -1.45, 1.2, -1.2) for w in (0, .4)] + \
                     [(x0 + nx * .5, y0 + ny * .5), (x0 - nx * .5, y0 - ny * .5)]
            if not R.in_lane(x0, y0, 1.2) and _cls(sf, x0, y0) not in (_BLOCK + (None,)) \
               and not any(shapely.covers(p, Point(*q)) for q in probes for p in allp):
                _pallet(m, x0, y0, ground(x0, y0) + .02, math.degrees(math.atan2(uy, ux)) + r.uniform(-6, 6), r, ux, uy)
                break


def _kiosk(m, x, y, a, r):
    """a small transformer station (TP): plastered kiosk, louvre door, gravel pad"""
    z = ground(x, y)
    m.drape("gravel", sbox(x - 1.6, y - 1.3, x + 1.6, y + 1.3).buffer(.01), .04, 2.0)
    m.box("concrete", (x, y, z + .08), (1.9, 1.5, .16), rot=a, color="#a5a199")
    m.box("plaster", (x, y, z + 1.13), (1.7, 1.3, 2.1), rot=a, color="#c2bfae")
    m.box("flat", (x, y, z + 2.24), (1.86, 1.46, .12), rot=a, color="#8b8a86")
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    dx, dy = ca * .68, sa * .68
    # louvre door on the +x face
    m.box("metal_dark", (x + dx, y + dy, z + 1.0), (.05, .8, 1.7), rot=a, color="#66716d")
    for k in range(4):
        m.box("metal", (x + dx + ca * .03, y + dy + sa * .03, z + .5 + k * .38), (.03, .72, .05), rot=a, color="#77756c")
    # warning sign
    m.box("sign", (x + dx + ca * .04, y + dy + sa * .04, z + 1.75), (.03, .3, .3), rot=a, color="#d8c23a")


def build(cell, m, lod):
    sf, free = _site(cell)
    box = cell_box(cell)
    if lod > 1: return
    fine = (lod == 0)

    houses = {"m3006320284", "m3002020293", "m3003820298", "m3010720344", "m3003120349"}
    sheds = {"w221459587", "m3010720221", "m3007520238", "w221459603", "w221459602",
             "m3004120279", "m3004720324", "m3008820352", "m3003020268", "m3008220303", "m3016620222", "m3003620326"}

    for b in D.in_cell("buildings", cell):
        bid = b["id"]
        r = rng(bid, "yard")
        poly = D.by_id[bid].poly()
        if bid in houses:
            zone = poly.buffer(7).intersection(free)
            parts = [p for p in _polys(zone) if p.area > 40]
            if not parts: continue
            yard = max(parts, key=lambda p: p.area)
            c = yard.representative_point()
            if fine:
                if r.random() < .6:
                    mx, my = c.x, c.y
                    s = _seg(free, mx - 3.2, my - .4, mx + 3.2, my + .4)
                    if s: _clothesline(m, *s, r)
                if r.random() < .5:
                    bed = yard.buffer(-1.8).intersection(sbox(c.x - 2.8, c.y - 2.2, c.x + 2.8, c.y + 2.2))
                    if not bed.is_empty and bed.area > 10:
                        _garden(m, bed, r)
                ext = min(yard.exterior.coords, key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2)
                if r.random() < .5:
                    _woodpile(m, ext[0] * .5 + c.x * .5, ext[1] * .5 + c.y * .5, r.uniform(0, 180), r)
                # a low fence along one side of the yard
                if r.random() < .55:
                    L = yard.length / 4
                    ring = list(yard.exterior.coords)
                    i0 = min(range(len(ring) - 1), key=lambda i: shapely.LineString(yard.exterior.coords[i:i + 2]).distance(c))
                    p, q = ring[i0], ring[i0 + 1]
                    s = _seg(free, p[0], p[1], q[0], q[1])
                    if s: _fence(m, *s, r.choice(_FENCE))
        elif bid in sheds:
            # gravel apron on the biggest free side of the shed
            zone = poly.buffer(3.2).difference(poly.buffer(.3)).intersection(free)
            parts = [p for p in _polys(zone) if p.area > 18]
            if parts:
                apron = max(parts, key=lambda p: p.area)
                _apron(m, apron)
            if fine:
                _clutter(m, bid, sf, cell)

    if not fine: return

    # ---- worn tracks: service road -> hall doors, lane -> the village houses
    ind = sf.get("industrial")
    hard = shapely.union_all([free, ind]) if ind is not None and not ind.is_empty else free
    for x0, y0, x1, y1 in [(10075, 336, 10076, 318), (10052, 336, 10050, 322), (10096, 331, 10095, 319)]:
        _track(m, hard, x0, y0, x1, y1, 3.4)
    for x0, y0, x1, y1 in [(10021, 334, 10022, 302), (10040, 335, 10045, 305)]:
        _track(m, free, x0, y0, x1, y1, 2.4)

    # ---- two transformer kiosks in free corners
    for x, y, a in [(10120, 233, 20), (10012, 310, -70)]:
        if free.contains(Point(x, y)) and not R.in_lane(x, y, 1.0):
            _kiosk(m, x, y, a, rng(cell, "tp"))

    # ---- a few shrubs where the yard meets the road (wild edge)
    r = rng(cell, "scrub")
    for _ in range(24):
        x = r.uniform(box.bounds[0] + 4, box.bounds[2] - 4)
        y = r.uniform(box.bounds[1] + 4, box.bounds[3] - 4)
        if not free.contains(Point(x, y)) or R.in_lane(x, y, 1.2): continue
        if any(shapely.covers(poly, Point(x, y)) for poly in (D.by_id[b].poly() for b in houses | sheds)): continue
        kit.add(m, "tree/shrub", 0, pos=(x, y, ground(x, y) + .06), rot=r.uniform(0, 360), scale=r.uniform(.4, .62))


def place(cell):
    sf, free = _site(cell)
    box = cell_box(cell)

    def g(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)

    def ok(x, y, margin=.8):
        if not box.buffer(-margin).covers(Point(x, y)): return False
        if R.in_lane(x, y, .4): return False
        return _cls(sf, x, y) not in (_BLOCK + (None,))

    def spot(x, y, want=None):
        """push out of the traffic lane, check it is free ground"""
        p = R.push_out(x, y, .7)
        if p is None: return None
        x, y = p
        if not ok(x, y): return None
        if want is not None and _cls(sf, x, y) not in want: return None
        return x, y

    out = []
    r = rng(cell, "props")

    # ---- street lamps along the two roads (none are mapped here)
    # south lane (10003,227)->(10071,207): lamps on the north side, arm over the road
    ax, ay, bx, by = 10003, 227, 10071, 207
    L = math.hypot(bx - ax, by - ay); ux, uy = (bx - ax) / L, (by - ay) / L
    nx, ny = -uy, ux                                   # north-west normal
    if ny < 0: nx, ny = -nx, -ny
    for t in (.12, .38, .64, .9):
        x, y = ax + (bx - ax) * t + nx * 4.3, ay + (by - ay) * t + ny * 4.3
        s = spot(x, y)
        if s: out.append(("lights/lamp_steel", round(s[0], 1), round(s[1], 1), round(g(*s), 2),
                          round(math.degrees(math.atan2(-ny, -nx)) % 360, 1), 1.0))
    # service road (9983,331)->(10104,316) with the bend: lamps on the south side
    pts = [(9994.6, 332.5), (10014.6, 334.9), (10033.7, 336.6), (10047.5, 337.6), (10072.5, 338.9), (10097.7, 339.5)]
    for i, (px, py) in enumerate(pts):
        s = spot(px, py - 4.6)
        if s: out.append(("lights/lamp_steel", round(s[0], 1), round(s[1], 1), round(g(*s), 2), 90.0, 1.0))

    # ---- garbage: steel bins by the shop strip, containers at the sheds
    for x, y in [(10186, 258), (10176, 275)]:
        s = spot(x, y)
        if s: out.append(("furniture/bin_steel", round(s[0], 1), round(s[1], 1), round(g(*s), 2), r.uniform(0, 360), 1.0))
    for x, y, a in [(10112, 229, 0), (10052, 331, 90), (10094, 334, 90)]:
        s = spot(x, y)
        if s: out.append(("furniture/container_green", round(s[0], 1), round(s[1], 1), round(g(*s), 2), a, 1.0))

    # ---- benches under the trees by the village lane
    for x, y, a in [(10012, 231, 250), (10039, 224, 250), (10181, 268, 115)]:
        s = spot(x, y, ("grass", "yard", "path_unpaved"))
        if s: out.append(("furniture/bench", round(s[0], 1), round(s[1], 1), round(g(*s), 2), a, 1.0))

    # ---- parked cars: half on the verge of the lane, a van at the sheds, some at the shops
    CAR = ["hatch", "saloon", "wagon", "logan", "tucson", "compact", "suzuki", "merc"]
    for t, side in [(.2, 1), (.45, 1), (.72, 1), (.3, -1)]:
        x = ax + (bx - ax) * t + nx * side * 3.6
        y = ay + (by - ay) * t + ny * side * 3.6
        s = spot(x, y)
        if s: out.append(("vehicles/" + CAR[int(t * 100) % len(CAR)], round(s[0], 1), round(s[1], 1),
                          round(g(*s), 2), round(math.degrees(math.atan2(by - ay, bx - ax)) % 360, 1) + r.uniform(-3, 3), 1.0))
    for x, y, a in [(10028, 331.5, 4), (10062, 334, 3), (10098, 333, -60), (10043, 322, 95), (10067, 320, 80)]:
        s = spot(x, y)
        if s: out.append(("vehicles/" + ("ducato" if x == 10043 else "hatch5" if x == 10067 else "vaz" if x == 10098 else "saloon"),
                          round(s[0], 1), round(s[1], 1), round(g(*s), 2), a + r.uniform(-4, 4), 1.0))
    # cars drawn up along the shop strip (dirt apron in front, not a lane)
    for x, y in [(10188, 250), (10181, 262), (10172, 272), (10192, 243)]:
        s = spot(x, y, ("path_unpaved", "grass", "yard", "bare"))
        if s: out.append(("vehicles/" + r.choice(CAR), round(s[0], 1), round(s[1], 1), round(g(*s), 2), 115 + r.uniform(-6, 6), 1.0))

    return out