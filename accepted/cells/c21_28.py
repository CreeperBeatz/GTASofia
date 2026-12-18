"""c21_28 — the north-west tip of the South-station platform canopy, the old hut and the
paved platform strips. Two things: the canopy deck has no underside in the shared utility
module (backface-culled, you see sky from the platform), so a ceiling panel is laid here,
clipped to this cell; and the platform gets its furniture - benches, bins, a timetable
board, lights - plus a small yard around the hut."""
import math
import shapely
from ks import D, ground, rng, surfaces
from shapely.geometry import Point, box

SOFFIT_Z = -34.88          # 3 cm under the canopy slab bottom (-34.85), same tone as the deck
DECK = "#c9cccd"


def _guards(cell):
    near = box(*D.cells[cell]["bounds"]).buffer(30)
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)])
    from ks import roads as RO
    ls = [RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
          for r in RO.drivable() if not r.get("tunnel") and not r.get("bridge") and RO.line(r).intersects(near)]
    lanes = shapely.union_all(ls) if ls else Point(1e7, 1e7)
    shapely.prepare(hs)
    shapely.prepare(lanes)
    return hs, lanes


def _free(hs, lanes, x, y):
    p = Point(x, y)
    return not hs.contains(p) and not lanes.contains(p)


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def build(cell, m, lod):
    """Ceiling under the platform canopy where it crosses this cell (the arch module leaves
    the prism bottom open). Flat panel, one polygon per clipped piece."""
    b = D.by_id["w1162971351"]
    bx = box(*D.cells[cell]["bounds"])
    poly = shapely.Polygon(_ccw(list(b["ring"]))).intersection(bx)
    if poly.is_empty:
        return
    for g in (list(poly.geoms) if "Multi" in poly.geom_type else [poly]):
        if g.area < 4:
            continue
        ring = list(g.exterior.coords)[:-1]
        m.polygon("metal", ring, SOFFIT_Z, color=DECK, up=False)


def place(cell):
    hs, lanes = _guards(cell)
    bx = box(*D.cells[cell]["bounds"])
    sf = surfaces(cell)
    r = rng(cell, "a4")

    # ---- furniture along the paved platform strips north-east of the canopy
    paths = sf.get("path_paved")
    if paths is not None and not paths.is_empty:
        strips = [g.intersection(bx) for g in (list(paths.geoms) if "Multi" in paths.geom_type else [paths])]
        strips = [g for g in strips if not g.is_empty and g.area > 120]
        for g in sorted(strips, key=lambda x: -x.area)[:4]:
            rc = list(g.minimum_rotated_rectangle.exterior.coords)
            segs = [((rc[i][0], rc[i][1]), (rc[(i + 1) % 4][0], rc[(i + 1) % 4][1])) for i in range(4)]
            p, q = max(segs, key=lambda s: math.dist(*s))
            L = math.dist(p, q)
            ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            nx, ny = -uy, ux
            if not g.contains(Point(p[0] + ux * L / 2 + nx * 2.0, p[1] + uy * L / 2 + ny * 2.0)):
                nx, ny = -nx, -ny
            rot = math.degrees(math.atan2(ny, nx)) + 90
            n = 0
            for t in range(8, int(L) - 4, 12):
                for s in (1.7, -1.7):
                    x, y = p[0] + ux * t + nx * s, p[1] + uy * t + ny * s
                    if not _free(hs, lanes, x, y):
                        continue
                    pick = n % 5
                    n += 1
                    name = ["furniture/bench_iron", "furniture/bin_steel", "lights/lamp_conc", "furniture/bench_iron", "furniture/bin_steel"][pick]
                    yield name, x, y, ground(x, y) + .13, rot, 1.0
            if g.area > 900:                                  # one timetable board per big strip
                x, y = p[0] + ux * L * .5 - nx * 1.5, p[1] + uy * L * .5 - ny * 1.5
                if _free(hs, lanes, x, y):
                    yield "furniture/info_board", x, y, ground(x, y) + .13, math.degrees(math.atan2(ny, nx)) + 180, 1.0

    # ---- a yard around the old hut: bench, bin, bike rack, shrubs
    hut = D.by_id["m2244224105"]
    cx = sum(x for x, y in hut["ring"]) / len(hut["ring"])
    cy = sum(y for x, y in hut["ring"]) / len(hut["ring"])
    for name, dx, dy, rot in [("furniture/bench", -7.5, -2.0, 200), ("furniture/bin_steel", 6.5, -3.5, 0),
                              ("furniture/bike_rack", 2.0, -6.5, 90), ("trees/shrub", -4.0, 5.5, 0),
                              ("trees/shrub_b", 5.0, 5.0, 0), ("lights/lamp_park", -6.0, 3.0, 0)]:
        x, y = cx + dx, cy + dy
        if _free(hs, lanes, x, y):
            yield name, x, y, ground(x, y), rot, 1.0

    # ---- a few street trees where the platform path bends north, away from the tracks
    for x, y in [(2452, 4128), (2470, 4120), (2488, 4112)]:
        if _free(hs, lanes, x, y):
            yield "trees/" + r.choice(["lime", "maple", "ash"]), x, y, ground(x, y), r.uniform(0, 360), r.uniform(.85, 1.05)