"""c34_24 - Hadzhi Dimitar, north edge (x 5000-5200, y 3200-3400).

What is here, from the map: four 1979-81 EPKs-BS69 slabs (bl. 79, 80, 81, 82) on the
west with 30 m green courts between them, bl. 69 (1985) and bl. 128 (1981) to the
north-east, the Fantastico hypermarket (MakGahan 81) with the old open market
("Pazar Hadzhi Dimitar") rows south of it, 2008-10 flats along Washburn, shop rows
along MakGahan / Doncho Vatah.

This file adds what the generic modules leave empty:
  - worn dirt footpaths through the four slab courts, from the cell edge to the
    mapped footways at the east ends, with short spurs and concrete pads to every
    stair portal (the portals stick out of the south faces - the map ring shows them);
  - the market yard: worn paths between the shop rows;
  - the mapped mural "Momicheto s tebelishira" on the west wall of w315556650;
  - benches, bins and waste containers by the courts and the playground (place()).
"""
import math
import shapely
from shapely.geometry import Polygon, LineString, box as SBox
from shapely.ops import unary_union
from ks import Mesh, Wall, Opening, D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c34_24"
CB = None            # cell box, set on first build


# ---------------------------------------------------------------- helpers
def _clip(g):
    return g.intersection(CB)


def _free(g, *cls):
    """Cut a polygon out of everything that is not walkable ground (buildings, roads...)."""
    sf = surfaces(CELL)
    cut = [sf[k] for k in cls if sf.get(k) is not None and not sf[k].is_empty]
    if cut:
        g = g.difference(unary_union(cut))
    return g


def _path(m, pts, w, mat, dz, color=None, step=4.0):
    """A worn path: ribbon polygon along pts, cut free of buildings/roads, draped."""
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    g = _clip(_free(g, "building", "carriageway", "pavement", "path_paved",
                     "tram_bed", "water", "steps", "cut", "pitch"))
    if g.is_empty:
        return
    m.drape(mat, g, dz, step, color)


def _pad(m, cx, cy, w, h, rot, dz=0.13):
    """Small concrete pad in front of a stair portal."""
    r = math.radians(rot)
    ring = [(cx + u * math.cos(r) - v * math.sin(r), cy + u * math.sin(r) + v * math.cos(r))
            for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    g = _clip(_free(Polygon(ring), "carriageway", "pavement", "path_paved", "tram_bed", "water", "steps", "cut"))
    if not g.is_empty and g.area > .5:
        m.drape("concrete", g, dz, 4.0, "#b7b3a9")


def _surf_z(cell, x, y):
    """Prop standing height: on pavement +0.13, on grass/yard +0.06, else +0.02."""
    sf = surfaces(cell)
    p = shapely.Point(x, y)
    for k in ("pavement", "path_paved", "cycleway", "steps"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, p):
            return float(ground(x, y)) + 0.13
    for k in ("grass", "yard", "wood", "playground", "flowerbed", "pitch", "bare"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, p):
            return float(ground(x, y)) + 0.06
    return float(ground(x, y)) + 0.02


# stair portals (from the map rings): x of the portal, y of its face, wall angle deg
# bl. 80 (portals face south into court 79-80)
P80 = [(5005.1, 3286.6), (5008.8, 3286.2), (5041.8, 3282.9)]
# bl. 81 (into court 80-81)
P81 = [(5002.6, 3335.0), (5009.8, 3334.3), (5013.6, 3334.1), (5046.9, 3332.4)]
# bl. 82 (into the strip north of the service road)
P82 = [(5006.5, 3382.4), (5014.1, 3381.8), (5017.7, 3381.4), (5050.9, 3378.6)]
# bl. 79 (portals face south, towards the shops / MakGahan side)
P79 = [(5000.5, 3238.8), (5004.7, 3238.3), (5037.8, 3235.3)]


def build(cell, m, lod):
    global CB
    CB = cell_box(cell)
    step = 4.0 if lod == 0 else 8.0

    # ---- court paths (worn dirt, dz 0.02), east ends meet the mapped footways
    _path(m, [(5000, 3266.0), (5030, 3263.5), (5052, 3256.5)], 2.2, "soil", 0.02, step=step)   # court 79-80
    _path(m, [(5000, 3314.0), (5028, 3311.0), (5043, 3305.5)], 2.2, "soil", 0.02, step=step)   # court 80-81
    _path(m, [(5000, 3368.0), (5030, 3366.0), (5049, 3362.0)], 2.2, "soil", 0.02, step=step)   # court 81-82, north of the service road
    _path(m, [(5000, 3230.0), (5030, 3229.0), (5052, 3232.0)], 2.2, "soil", 0.02, step=step)   # south of bl. 79

    # ---- spurs + pads to the portals
    for lst, y0, dy in ((P80, 3266.0, -1), (P81, 3313.0, 1), (P82, 3367.0, -1), (P79, 3230.0, -1)):
        for px, py in lst:
            if px < 5001 or px > 5199:
                continue
            y1 = py + dy * 1.0
            y2 = y0
            if abs(y1 - y2) > 1.0:
                _path(m, [(px, y1), (px, y2)], 1.6, "soil", 0.02, step=step)
            if lod == 0:
                _pad(m, px, py + dy * 2.2, 3.0, 2.6, 0.0)

    # ---- market yard (Pazar Hadzhi Dimitar): worn paths between the shop rows
    _path(m, [(5126, 3219.0), (5140, 3218.0), (5154, 3216.5)], 2.6, "soil", 0.02, step=step)   # along the south row
    _path(m, [(5127.5, 3219.0), (5128.0, 3230.0), (5129.0, 3240.0)], 2.0, "soil", 0.02, step=step)  # west lane
    _path(m, [(5150.0, 3217.0), (5150.5, 3228.0), (5151.0, 3237.0)], 2.0, "soil", 0.02, step=step)  # east lane
    _path(m, [(5129, 3240.0), (5140, 3239.0), (5151, 3237.5)], 2.0, "soil", 0.02, step=step)   # north lane, past r6987307

    # ---- the mapped mural on the west wall of w315556650 (edge 1, at 8.5 m)
    b = D.by_id["w315556650"]
    Rg = b["ring"]
    p, q = Rg[1], Rg[2]
    z0 = b["ground_min"] - .3 + (b.get("min_height") or 0)
    z1 = b["ground_max"] + (b.get("min_height") or 0) + b["height"]
    w = Wall(p, q, z0, z1)
    L = w.L
    u0 = 8.5 - 3.4                                    # mural 6.8 m wide, centred on the mapped point
    # the shop row w462602709 (4 m high) is built flush against this wall, so the
    # mural is painted above its roofline: panels start 4.6 m above ground
    zb = 4.6
    if lod == 0:
        m.panel("flat", w, u0, zb, 6.8, 5.2, .05, "#414b52")            # dark slate ground
        m.panel("flat", w, u0 + .5, zb + .6, 1.5, 3.9, .07, "#d9d2c0")  # chalk cream figure band
        m.panel("flat", w, u0 + 2.3, zb + 1.1, .9, 2.9, .07, "#c9a86a")      # ochre
        m.panel("flat", w, u0 + 3.5, zb + .5, 1.2, 4.1, .07, "#7fa39b")      # dusty teal
        m.panel("flat", w, u0 + 5.0, zb + 1.5, 1.1, 2.4, .07, "#b0563e")     # muted brick-red accent
        m.panel("flat", w, u0 + .35, zb + 4.45, 6.1, .18, .07, "#e6e0d0")    # chalk line along the top
    else:
        m.panel("flat", w, u0, zb, 6.8, 5.2, .05, "#46525a")


def place(cell):
    sf = surfaces(cell)
    z = lambda x, y: _surf_z(cell, x, y)

    # benches in the courts, facing the footpath
    for x, y, rot in ((5014, 3264.2, 90), (5034, 3261.8, 90),
                      (5012, 3312.2, 90), (5034, 3309.4, 90),
                      (5016, 3366.4, 90), (5040, 3364.4, 90),
                      (5148, 3366.5, 0), (5157, 3373.0, 180)):
        yield "furniture/bench", x, y, z(x, y), rot, 1.0

    # bins at the court / footway junctions and by the market
    for x, y in ((5049, 3258.5), (5044, 3307.5), (5050, 3363.5),
                 (5128.5, 3221.5), (5150.5, 3219.5), (5127.0, 3286.0)):
        yield "furniture/bin_steel", x, y, z(x, y), rng(x, y, "bin").uniform(0, 360), 1.0

    # grey 1.1 m3 waste containers, grouped at the east ends of the courts
    for x, y, a in ((5046.5, 3260.5, 8), (5043.0, 3308.5, -6), (5049.0, 3365.5, -8)):
        for i in range(2):
            yield "furniture/container_green", x + i * 1.7 * math.cos(math.radians(a)), y + i * 1.7 * math.sin(math.radians(a)), z(x, y), a, 1.0