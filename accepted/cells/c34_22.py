"""c34_22: Hadzhi Dimitar, middle band (Panaiot Hitov .. north cell edge).

The panel rows (122/121 west, 55G/55V/55B middle, 57/57V/57B east) leave three
courtyards that are bare on the map: this file drapes the worn desire-line paths,
puts the two mapped playgrounds (points, not areas - furniture.place does not see
them) under real equipment, adds benches/bins/clotheslines/bike racks and a sand
mat. Everything is kept off the carriageways (paths are clipped away from every
paved surface; props are skipped inside traffic lanes).
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_DZ = 0.10          # yard patches sit at .04, grass at .06, pavement at .13
SAND_DZ = 0.09
EXCL = ("pavement", "path_paved", "path_unpaved", "carriageway", "parking",
        "building", "water", "cycleway", "steps", "tram_bed")


def _excl(cell):
    s = surfaces(cell)
    gs = [s[k] for k in EXCL if s.get(k) is not None]
    return shapely.union_all(gs) if gs else Polygon()


def _paths(m, cell, segs, width=2.2, dz=PATH_DZ, step=4):
    """Desire-line paths: buffers of polylines, clipped off every hard surface."""
    g = shapely.union_all([LineString(p).buffer(width / 2, cap_style="round") for p in segs])
    g = g.intersection(cell_box(cell)).difference(_excl(cell))
    if not g.is_empty and g.area > 1:
        m.drape("paving_slab", g, dz, step)


def _sandbox(m, x, y, w=8.0, d=5.5, rot=0):
    """Sand mat with a low timber edge, so it reads as a playground from afar."""
    r = math.radians(rot)
    ca, sa = math.cos(r), math.sin(r)
    ring = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in
            ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    m.drape("sand", Polygon(ring), SAND_DZ, 4)
    t, h = .12, .16
    for (ux, uy, lx, ly) in ((0, -d / 2, w + t, t), (0, d / 2, w + t, t),
                             (-w / 2, 0, t, d + t), (w / 2, 0, t, d + t)):
        cx, cy = x + ux * ca - uy * sa, y + ux * sa + uy * ca
        z = float(ground(cx, cy))
        m.box("wood", (cx, cy, z + h / 2 - .02), (lx, ly, h), rot, "#8a6f52")


def _clothesline(m, x, y, ang, spans=3, span=3.6, h=1.8):
    """Four poles, sagging wires, a couple of cloths. Real yards have these."""
    z = float(ground(x, y))
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    pts = [(x + span * i * ca, y + span * i * sa) for i in range(spans + 1)]
    for px, py in pts:
        pz = float(ground(px, py))
        m.tube("metal_dark", [(px, py, pz - .05), (px, py, pz + h)], .035, sides=5)
    cloths = ["#b0562e", "#466e77", "#d9d2c0", "#7c3f62"]
    for i in range(spans):
        a, b = pts[i], pts[i + 1]
        line = []
        for t in (0, .25, .5, .75, 1):
            line.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
                         z + h - .10 * math.sin(math.pi * t)))
        m.tube("metal_dark", line, .011, sides=4, caps=False)
        r = rng(x, y, "cl", i)
        for k in range(1 + r.randrange(0, 2)):
            t0 = .15 + .7 * r.random()
            cx, cy = a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0
            cz = z + h - .10 * math.sin(math.pi * t0) - .02
            w, hgt = .45 + .3 * r.random(), .55 + .35 * r.random()
            col = cloths[i % len(cloths)]   # staggered palette: muted, never two same in a row
            # two faces 1.6 cm apart: coplanar double-sided quads z-fight
            for sgn in (1, -1):
                nx, ny = -sa * .008 * sgn, ca * .008 * sgn
                q = [(cx - w / 2 * ca + nx, cy - w / 2 * sa + ny, cz),
                     (cx + w / 2 * ca + nx, cy + w / 2 * sa + ny, cz),
                     (cx + w / 2 * ca + nx, cy + w / 2 * sa + ny, cz - hgt),
                     (cx - w / 2 * ca + nx, cy - w / 2 * sa + ny, cz - hgt)]
                if sgn == 1:
                    m.quad("fabric", q[0], q[1], q[2], q[3], col)
                else:
                    m.quad("fabric", q[3], q[2], q[1], q[0], col)


def build(cell, m, lod):
    if cell != "c34_22":
        return
    step = 4 if lod == 0 else 16
    # pocket A: between bl.122 and bl.121, north of the service road
    segA = [[(5014, 2926), (5058, 2926)],
            [(5040, 2912), (5040, 2944)],
            [(5016, 2926), (5006, 2932), (5006, 2958), (5020, 2970)]]
    # pocket B: north of bl.121 up to the cell edge (bl.120 starts in c34_23)
    segB = [[(5020, 2984), (5058, 2984)],
            [(5041, 2968), (5041, 2996)],
            [(5024, 2970), (5024, 2984)],
            [(5054, 2970), (5054, 2984)]]
    # east courtyard: west of the winding service road, between bl.55B and bl.57V
    segE = [[(5122, 2944), (5143, 2944)],
            [(5124, 2944), (5124, 2966)],
            [(5124, 2966), (5140, 2962)]]
    _paths(m, cell, segA + segB + segE, width=2.2, step=step)
    if lod == 0:
        _sandbox(m, 5040, 2926, 8, 5.5, rot=4)
        _sandbox(m, 5041, 2989, 7, 5, rot=-8)
        _clothesline(m, 5046, 2916, 0, spans=3)
        _clothesline(m, 5030, 2972, 0, spans=3)


def place(cell):
    if cell != "c34_22":
        return
    r = rng(cell, "c22")
    # playground equipment at the two mapped playground POINTS
    for nm, x, y, rot in (("swing", 5040, 2926, 20), ("slide", 5042.5, 2928, 200),
                          ("seesaw", 5037.5, 2924, 110)):
        yield "furniture/" + nm, x, y, float(ground(x, y)) + SAND_DZ, rot, 1.0
    for nm, x, y, rot in (("swing", 5041, 2989, 95), ("slide", 5043.5, 2991, 275)):
        yield "furniture/" + nm, x, y, float(ground(x, y)) + SAND_DZ, rot, 0.85
    # benches, bins, bike racks, blocks (concrete garden tables)
    items = [
        ("furniture/bench", 5030, 2922, 270, .10), ("furniture/bench_iron", 5050, 2930, 90, .10),
        ("furniture/bin_steel", 5033.5, 2923.5, 0, .10),
        ("furniture/bench", 5030, 2980, 270, .10), ("furniture/bench_iron", 5051, 2982, 90, .10),
        ("furniture/bin_steel", 5033, 2981.5, 0, .10),
        ("furniture/bench", 5143, 2946, 270, .10), ("furniture/bin_steel", 5146, 2947, 0, .10),
        ("furniture/bike_rack", 5156, 2952, 0, .10), ("furniture/bike_rack", 5157.5, 2952, 0, .10),
        ("furniture/block", 5009, 2946, 30, .06),
    ]
    for nm, x, y, rot, dz in items:
        if R.in_lane(x, y, .4) or not cell_box(cell).contains(Point(x, y)):
            continue
        yield nm, x, y, float(ground(x, y)) + dz, rot, 1.0