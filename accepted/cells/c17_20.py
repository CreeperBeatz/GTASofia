"""c17_20 - Vazrazhdane centre: the office row on bul. Тодор Александров, the metro
plaza at Опълченска, and the old village yards behind (Шар планина / Осогово).

What the generic modules leave empty, filled here:
  - worn dirt paths where people actually walk (old-quarter yards, metro plaza ->
    bus stop -> lawns, the service yard by the garages)
  - benches, bins, bike racks and a postbox around the metro plaza and the lawns
  - clothes lines in the old-quarter courtyard
  - concrete planters with flowers on the metro plaza
  - a café terrace (tables + parasols) by the retail block on Опълченска
Nothing stands in a traffic lane or inside a building: every spot is tested
against surfaces(cell) and the road net; draped paths are clipped to the free
ground so they can never cross a carriageway.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as SBox
from ks import D, ground, surfaces, rng
from ks import roads as R

BX = (1600, 2400, 1800, 2600)          # cell box


def _free_space(cell):
    """Ground where a person may walk or a thing may stand: yards, bare ground,
    grass - minus buildings and minus traffic."""
    sf = surfaces(cell)

    def uni(keys):
        g = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(g) if g else shapely.Polygon()
    near = shapely.box(*BX).buffer(30)
    B = [b.poly() for b in D.buildings if shapely.box(*BX).intersects(b.poly())]
    build = shapely.union_all(B).buffer(.5)
    lanes = shapely.union_all([R.line(r).buffer(r["width"] / 2 + .25, cap_style=2)
                               for r in R.drivable() if not r["bridge"] and not r["tunnel"]
                               and R.line(r).intersects(near)])
    ok = uni(("yard", "bare", "grass")).difference(build).difference(lanes)
    shapely.prepare(ok)
    return ok


def _path(m, ok, pts, wd=1.1, mat="soil", dz=.15, color=None):
    """A worn path: the line buffer clipped to free ground, draped on the terrain."""
    g = LineString(pts).buffer(wd, cap_style=2).intersection(ok)
    if g.is_empty:
        return
    m.drape(mat, g, dz, step=2.0, color=color)


def _ok(x, y, pad=.4):
    return not R.in_lane(x, y, pad)


def _table(m, x, y, z, r=.38, h=.74):
    m.tube("metal", [(x, y, z), (x, y, z + h)], .035, 6, "#8b8f8c")
    m.revolve("metal", [(0, h), (r, h), (r, h + .03), (0, h + .03)], (x, y, z), 10, "#a9adaa")


def _parasol(m, x, y, z, r=1.3, h=2.3, color="#b8543f"):
    m.tube("wood", [(x, y, z), (x, y, z + h)], .03, 6)
    m.revolve("fabric", [(0, h + .12), (r * .55, h - .12), (r, h - .55), (r, h - .6), (r * .55, h - .17), (0, h + .07)],
              (x, y, z), 10, color)


def _clothesline(m, x, y, z, ang, L=7.0, n=2):
    """Two steel poles and a couple of washing lines, in a courtyard."""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for i, u in enumerate((-L / 2, L / 2)):
        px, py = x + u * c, y + u * s
        m.tube("metal_dark", [(px, py, z), (px, py, z + 2.1)], .035, 6)
    for v in (1.55, 1.95):
        m.tube("metal_dark", [(x - L / 2 * c, y - L / 2 * s, z + v), (x + L / 2 * c, y + L / 2 * s, z + v)], .008, 4, caps=False)


def _planter(m, x, y, z, w=1.2, h=.5, flower="#b3563e"):
    m.box("concrete", (x, y, z + h / 2), (w, w, h), bottom=False)
    m.polygon("grass", [(x - w / 2 + .08, y - w / 2 + .08), (x + w / 2 - .08, y - w / 2 + .08),
                        (x + w / 2 - .08, y + w / 2 - .08), (x - w / 2 + .08, y + w / 2 - .08)], z + h - .02)
    r = rng(x, y, "flowerbed")
    for _ in range(7):                                   # a few flower heads
        a, d = r.uniform(0, 2 * math.pi), r.uniform(0, w / 2 - .15)
        fx, fy = x + d * math.cos(a), y + d * math.sin(a)
        m.box("flat", (fx, fy, z + h + .1), (.16, .16, .2), color=r.choice([flower, "#c8a53a", "#a8486b"]), bottom=False)


def build(cell, m, lod):
    if lod > 0:
        return                                            # far away: nothing needed
    ok = _free_space(cell)
    pav = surfaces(cell).get("pavement")
    stand = ok.union(pav) if pav is not None and not pav.is_empty else ok

    # ---- worn paths ---------------------------------------------------------
    # old village quarter behind Шар планина: doors to the pavement, door to door
    _path(m, ok, [(1664, 2420), (1652, 2418), (1640, 2421), (1628, 2425), (1615, 2429), (1604, 2432)])
    _path(m, ok, [(1663, 2437), (1650, 2439), (1636, 2441), (1622, 2443), (1608, 2446)], wd=.9)
    # metro plaza -> bus stop, and the plaza east corner
    _path(m, ok, [(1757, 2526), (1745, 2521), (1730, 2518), (1715, 2517), (1704, 2516)], wd=1.4, dz=.16)
    # across the big lawn, south from the plaza
    _path(m, ok, [(1748, 2522), (1744, 2535), (1741, 2550), (1738, 2565), (1734, 2580)], wd=1.2)
    # between the Осогово apartment row and the new offices
    _path(m, ok, [(1622, 2528), (1640, 2528), (1658, 2529), (1676, 2530)], wd=1.0)
    # service yard: garages to the restaurant block
    _path(m, ok, [(1667, 2590), (1652, 2588), (1638, 2587), (1624, 2588)], wd=1.2, mat="gravel")
    g = SBox(1660, 2590, 1684, 2596).intersection(ok)    # apron in front of the garage doors
    if not g.is_empty:
        m.drape("gravel", g, .14, step=2.0)

    # ---- clothes lines in the old courtyard ---------------------------------
    def line_fits(x, y, ang, L):
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        for u in (-L / 2, -L / 4, 0, L / 4, L / 2):
            p = Point(x + u * c, y + u * s)
            if not ok.buffer(.6).contains(p):
                return False
        return True
    for x, y, a, L in ((1636, 2434, 8, 6.0), (1646, 2435, -25, 6.0), (1624, 2437, 85, 5.0)):
        if line_fits(x, y, a, L):
            _clothesline(m, x, y, ground(x, y) + .06, a, L=L)

    # ---- metro plaza: planters ----------------------------------------------
    for x, y in ((1738, 2510), (1758, 2510), (1738, 2532), (1758, 2532)):
        if stand.contains(Point(x, y)) and _ok(x, y, .8):
            _planter(m, x, y, ground(x, y) + .13)

    # ---- café terrace by the retail block on Опълченска ---------------------
    # the shopfronts (coffee, korean, burger) are on the east face of the
    # retail block, so the terrace stands on the pavement strip beside it
    # centres are the widest point of the pavement strip: ~1.1 m clear of both
    # the shop wall and the lane edge, so the 0.95 m parasols never cross either
    for i, (x, y) in enumerate(((1779.7, 2588), (1780.7, 2593), (1781.6, 2597))):
        if stand.contains(Point(x, y)) and _ok(x, y, .6):
            z = ground(x, y) + .13                        # on the pavement
            _table(m, x, y, z)
            if i == 0:
                _parasol(m, x, y, z, r=.95, color="#a8503a")
            if i == 1:
                _parasol(m, x, y, z, r=.95, color="#4f6e5a")


def place(cell):
    """Benches, bins, racks - only on ground where people may stand."""
    sf = surfaces(cell)
    pav = [sf[k] for k in ("pavement", "path_paved", "steps") if sf.get(k) is not None and not sf[k].is_empty]
    PAV = shapely.union_all(pav) if pav else shapely.Polygon()
    shapely.prepare(PAV)
    B = [b.poly().buffer(.5) for b in D.buildings if shapely.box(*BX).intersects(b.poly())]
    BLD = shapely.union_all(B)

    def put(name, x, y, rot=0.0, sc=1.0):
        p = Point(x, y)
        if BLD.contains(p) or R.in_lane(x, y, .4):
            return
        yield name, x, y, ground(x, y) + (.13 if PAV.contains(p) else 0.0), rot, sc

    # metro plaza: benches around the stairs, bins, bikes
    yield from put("furniture/bench_iron", 1745, 2524, 100)
    yield from put("furniture/bench_iron", 1741, 2519, 150)
    yield from put("furniture/bench_iron_flat", 1756, 2512, 20)
    yield from put("furniture/bin_steel", 1748, 2517)
    yield from put("furniture/bin_steel", 1707, 2514, 90)
    yield from put("furniture/bike_rack", 1754, 2534, 90)
    yield from put("furniture/bike_rack", 1762, 2509, 90)
    yield from put("furniture/postbox", 1750, 2521)
    # benches under the trees on the big lawn
    yield from put("furniture/bench_iron", 1732, 2545, 200)
    yield from put("furniture/bench_iron", 1709, 2559, 20)
    yield from put("furniture/bench_iron_flat", 1719, 2554, 60)
    yield from put("furniture/picnic_table", 1731, 2571, 30)
    yield from put("furniture/bin_steel", 1736, 2556)
    # old quarter and Осогово row
    yield from put("furniture/bench_iron_flat", 1620, 2432, 170)
    yield from put("furniture/bin_steel", 1662, 2429)
    yield from put("furniture/bin_steel", 1667, 2529)
    yield from put("furniture/bench_iron_flat", 1632, 2526, 90)
    # by the retail / café block
    yield from put("furniture/bin_steel", 1779, 2586)