"""Cell c-2_-8 (Бояна северозапад): a villa quarter on the Boyana slope.

The shared modules already give the houses, cars, trees, lamps, playground gear and
bus shelters. This file adds what the map data does not carry but the street shows:

build() (lod 0 only, ~2k tris)
  - a hoarding fence around the landuse=construction plot, gate gap to the north
    (Панайот Николов), dusty galvanised sheets on posts, gravel apron inside;
  - worn-earth aprons in front of the village-house doors, a few paved-slab door
    paths at the bigger blocks, small kerbed flowerbeds at four house doors;
  - one yard transformer (ТП) kiosk box by the garage row.

place()
  - benches at both playgrounds, a bin beside each bus stop;
  - container groups + trash bags in the garage-row yard and behind the serrated
    row at Боянска река;
  - garden plants (fruit trees, thujas, shrubs) in the house yards.

Heights from ground(x, y); nothing stands in a traffic lane; every surface keeps
>= 2 cm from its neighbour (aprons +9 cm over grass, slabs +15 cm).
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import Mesh, D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c-2_-8"

# ------------------------------------------------------------------ small helpers

_DZ = (("pavement", .13), ("path_paved", .13), ("playground", .06), ("grass", .06),
       ("yard", .06), ("bare", .02), ("path_unpaved", .02))


def _sz(x, y, sf):
    """Prop standing height: terrain plus the dz of the surface it stands on."""
    for k, dz in _DZ:
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return ground(x, y) + dz
    return ground(x, y)


def _free(sf, x, y, r=.3, lane=.25):
    """True when a prop may stand here: out of the lane, on open ground, off buildings."""
    if R.in_lane(x, y, lane): return False
    ok = False
    for k in ("grass", "yard", "bare", "dirt", "soil", "playground"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)): ok = True
    if not ok: return False
    for b in D.in_cell("buildings", CELL):
        if shapely.Polygon(b["ring"]).buffer(.3).contains(Point(x, y)): return False
    return True


def _edges_with_roads(b):
    return [e for e in b["edges"] if e.get("road") and (e.get("road_dist") or 99) <= 20]


def _door_mid(b, e):
    """Midpoint of an edge plus its outward normal, as ((x, y), (nx, ny))."""
    R_ = b["ring"]
    (x0, y0), (x1, y1) = R_[e["i"]], R_[(e["i"] + 1) % len(R_)]
    return ((x0 + x1) / 2, (y0 + y1) / 2), (e["normal"][0], e["normal"][1])


# ------------------------------------------------------------------ build (lod 0)

APRON_HOUSES = ("w170730375", "w1459690516", "w170730293", "w170730371", "w1199469939",
                "w404477403", "w404477427", "w170730282", "w1459690510", "w484367064")
SLAB_HOUSES = ("w162015504", "w208373533", "w208373364")
BED_HOUSES = ("w404477403", "w1199469939", "w404477404", "w170731621")
SHEET = ["#7f8589", "#8a9094", "#747b80"]          # dusty galvanised hoarding


def _fence(m, poly):
    """Hoarding: sheets between posts, following the slope; a 4 m gate gap to the north."""
    r = rng(CELL, "hoarding")
    ext = list(poly.exterior.coords)[:-1]
    gate_x, gate_hw = -2066.0, 2.0                 # gate gap centre x, half width (north edge)
    posts, bays = [], []
    for i in range(len(ext)):
        a, b = ext[i], ext[(i + 1) % len(ext)]
        la = math.dist(a, b)
        n = max(1, int(round(la / 2.4)))
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            p0 = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
            p1 = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
            mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
            if abs(mx - gate_x) < gate_hw and my > -3052: continue      # gate gap
            if R.in_lane(mx, my, .2): continue
            bays.append((p0, p1))
            posts.append(p0)
    posts.append(bays[-1][1] if bays else ext[0])
    for p in posts:
        z0, z1 = ground(*p) - .2, ground(*p) + 1.95
        m.box("metal_dark", (p[0], p[1], (z0 + z1) / 2), (.09, .09, z1 - z0))
    for p0, p1 in bays:
        ga, gb = ground(*p0), ground(*p1)
        bot, top = min(ga, gb) - .12, max(ga, gb) + 1.86
        col = r.choice(SHEET)
        a0, a1 = (p0[0], p0[1], bot), (p0[0], p0[1], top)
        b0, b1 = (p1[0], p1[1], bot), (p1[0], p1[1], top)
        m.quad("metal", a0, a1, b1, b0, color=col)            # seen from outside
        m.quad("metal", b0, b1, a1, a0, color=col)            # and from inside


def build(cell, m, lod):
    if cell != CELL or lod > 0: return
    sf = surfaces(cell)
    x0, y0, x1, y1 = cell_box(cell).bounds          # two houses cross the cell edge: keep paths inside

    def clip(p):
        x, y = p
        return (min(max(x, x0 + .6), x1 - .6), min(max(y, y0 + .6), y1 - .6))
    site = None
    for a in D.in_cell("areas", cell):
        if a.get("kind") == "landuse=construction": site = Polygon(a["ring"])
    if site is not None:
        poly = site.buffer(-.4)
        _fence(m, poly)
        m.drape("gravel", poly, dz=.04, step=4.0)

    bs = {b["id"]: b for b in D.in_cell("buildings", cell)}
    for bid in APRON_HOUSES:
        b = bs.get(bid)
        if not b: continue
        es = _edges_with_roads(b)
        if not es: continue
        e = max(es, key=lambda e: e["len"])
        (mx, my), (nx, ny) = _door_mid(b, e)
        p0 = clip((mx + nx * .3, my + ny * .3))
        p1 = clip((mx + nx * 4.2, my + ny * 4.2))
        if R.in_lane(p1[0], p1[1], .3): p1 = clip((mx + nx * 2.5, my + ny * 2.5))
        if math.dist(p0, p1) > 1.0:
            m.ribbon("soil", [p0, p1], 1.5, lambda xs, ys: ground(xs, ys) + .09)
    for bid in SLAB_HOUSES:
        b = bs.get(bid)
        if not b: continue
        es = _edges_with_roads(b)
        if not es: continue
        e = max(es, key=lambda e: e["len"])
        (mx, my), (nx, ny) = _door_mid(b, e)
        p0 = clip((mx + nx * .4, my + ny * .4))
        p1 = clip((mx + nx * 5.0, my + ny * 5.0))
        if R.in_lane(p1[0], p1[1], .3) or math.dist(p0, p1) < 1.0: continue
        m.ribbon("paving_slab", [p0, p1], 2.2, lambda xs, ys: ground(xs, ys) + .15)
    for bid in BED_HOUSES:
        b = bs.get(bid)
        if not b: continue
        es = _edges_with_roads(b)
        if not es: continue
        e = max(es, key=lambda e: e["len"])
        (mx, my), (nx, ny) = _door_mid(b, e)
        sx, sy = -ny, nx                                   # along the wall
        cx, cy = mx + nx * 2.0 + sx * 2.2, my + ny * 2.0 + sy * 2.2
        if not (x0 + .6 < cx < x1 - .6 and y0 + .6 < cy < y1 - .6): continue
        if not _free(sf, cx, cy, .5, .2): continue
        z = ground(cx, cy)
        for dx, dy, w, d in ((0, -.66, 2.3, .12), (0, .66, 2.3, .12), (-1.15, 0, .12, 1.2), (1.15, 0, .12, 1.2)):
            m.box("kerb", (cx + dx, cy + dy, z + .06), (w, d, .24))
        bed = Polygon([(cx - 1.05, cy - .55), (cx + 1.05, cy - .55), (cx + 1.05, cy + .55), (cx - 1.05, cy + .55)])
        m.drape("soil", bed, dz=.10, step=2.0)

    # one yard transformer kiosk by the garage row (w484367063, -2027.7 -3052.1)
    for x, y in ((-2036.5, -3049.0), (-2037.5, -3052.0), (-2036.0, -3055.0)):
        if _free(sf, x, y, .6, .3):
            z = ground(x, y)
            m.box("concrete", (x, y, z + 1.15), (1.8, 1.2, 2.3))
            m.box("concrete", (x, y, z + 2.36), (2.0, 1.4, .12))
            m.tube("metal_dark", [(x + .7, y, z + 2.42), (x + .7, y, z + 2.75)], .05)
            break


# ------------------------------------------------------------------ place()

def place(cell):
    if cell != CELL: return
    sf = surfaces(cell)
    x0, y0, x1, y1 = cell_box(cell).bounds
    inside = lambda x, y: x0 + 1 < x < x1 - 1 and y0 + 1 < y < y1 - 1
    r = rng(CELL, "props")
    bs = {b["id"]: b for b in D.in_cell("buildings", cell)}

    # benches at the two playgrounds, facing the middle
    for a in D.in_cell("areas", cell):
        if a.get("kind") != "leisure=playground": continue
        ring = Polygon(a["ring"])
        cx, cy = ring.centroid.x, ring.centroid.y
        ext = ring.bounds
        for i, (dx, dy) in enumerate(((.32, .3), (-.34, -.26), (.3, -.34))):
            x, y = cx + (ext[2] - ext[0]) * dx, cy + (ext[3] - ext[1]) * dy
            if not _free(sf, x, y, .4, .2): continue
            rot = math.degrees(math.atan2(cy - y, cx - x))
            yield "furniture/bench", x, y, _sz(x, y, sf), rot + r.uniform(-5, 5), .95 + .1 * r.random()

    # a steel bin beside each bus stop, on the pavement side if there is one
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != CELL: continue
        x0, y0 = p["x"], p["y"]
        for dx, dy in ((1.3, 0), (-1.3, 0), (0, 1.3), (0, -1.3), (1, 1), (-1, -1)):
            x, y = x0 + dx, y0 + dy
            if R.in_lane(x, y, .25): continue
            g = sf.get("pavement")
            if g is not None and not g.is_empty and g.contains(Point(x, y)):
                yield "furniture/bin_steel", x, y, _sz(x, y, sf), r.uniform(0, 360), 1.0
                break

    # container groups: garage-row yard and behind the serrated row at Боянска река
    groups = (
        (((-2036.0, -3050.5), (-2037.0, -3053.0), (-2035.0, -3048.0)), 0.0),
        (((-2101.0, -3031.5), (-2095.0, -3033.0), (-2106.0, -3030.0), (-2090.0, -3012.0)), 8.0),
    )
    for anchors, rot in groups:
        gx = gy = None
        for ax, ay in anchors:
            if _free(sf, ax, ay, .6, .3): gx, gy = ax, ay; break
        if gx is None: continue
        for dx, dy, name in ((0, 0, "furniture/container_green"), (2.6, .4, "furniture/container"),
                             (4.6, -.6, "furniture/trashbag"), (5.6, .3, "furniture/trashbag")):
            x, y = gx + dx, gy + dy
            if not _free(sf, x, y, .5, .3): continue
            yield name, x, y, _sz(x, y, sf), rot + r.uniform(-4, 4), .95 + .1 * r.random()

    # garden plants in the yards
    plants = ("w170730375", "w1459690516", "w170730293", "w170730371", "w1199469939",
              "w404477403", "w404477427", "w170730282", "w1459690510", "w484367064",
              "w171185361", "w170730257", "w170730412", "w404477418")
    kinds = ("trees/fruit", "trees/thuja", "trees/shrub", "trees/shrub_b")
    for bid in plants:
        b = bs.get(bid)
        if not b: continue
        rr = rng(bid, "plant")
        cx, cy = b["centre"]
        rad = max(b["box"]) / 2 + 2.3
        for _ in range(14):
            a = rr.uniform(0, 2 * math.pi)
            x, y = cx + math.cos(a) * rad, cy + math.sin(a) * rad
            if not inside(x, y) or not _free(sf, x, y, .6, .3): continue
            yield rr.choice(kinds), x, y, _sz(x, y, sf), rr.uniform(0, 360), .85 + .3 * rr.random()
            break