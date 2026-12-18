"""Streets and courtyards of c33_21 (Hadzhi Dimitar, north-east of the quarter):
the little park with the war memorial, the paved footpaths worn between the crossing,
the benches and the memorial plaza, the flower beds by the entries, and the gravel
aprons in front of the two garage rows and the workshop sheds along Ivan Jonchev.

The map already carries the three benches and the memorial statue (furniture.py), so
here there is only ground furniture: paving that connects what the data leaves apart,
plaza slabs around the statue, soil beds with a hedge kerb, and dust-coloured gravel
where the cars turn into the garages."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- levels and colours ----------------------------------------------------
PAVE_Z = 0.13          # park paving sits at the same level as the mapped path_paved
GRAVEL_Z = 0.085       # above the terrain's own yard patches (grass_dry .06)
SOIL_Z = 0.07          # flower bed soil above the grass
SLAB_TINTS = ("#d8d4cc", "#c8c4bc", "#bcb8b0")
GRAVEL_TINTS = ("#c8c4bc", "#b8b4ac", "#b0aca4")
SOIL = "#5d5346"
HEDGE = ("#4e6a42", "#55704a", "#465e3c")
FLOWER = ("#a8543f", "#c9a83f", "#7d5a8c", "#b86a4a", "#c05a6a")

BX = cell_box("c33_21")
CELL = box(*BX.bounds)
SF = surfaces("c33_21")
PP = SF.get("path_paved")            # the mapped paving: never drape over it (same plane)

MEMO = (4915.3, 2750.7)              # "Военен паметник" -- statue is placed by furniture.py
PLAZA_R = 4.2
CROSS = (4907.1, 2775.2)             # zebra crossing at the park's north-west corner


def _inb(x, y, k=0.5):
    return BX.bounds[0] + k < x < BX.bounds[2] - k and BX.bounds[1] + k < y < BX.bounds[3] - k


def _drape(m, mat, g, dz, tints, r, step=4.0):
    """Drape a shapely area in tinted patches so slabs/gravel never read as one flat colour."""
    if g is None or g.is_empty:
        return
    g = g.intersection(CELL)
    if g.is_empty:
        return
    if g.geom_type == "Polygon" and g.area > 25:                 # split big areas into tint patches
        x0, y0, x1, y1 = g.bounds
        nx = max(1, int(math.ceil((x1 - x0) / 9.0)))
        ny = max(1, int(math.ceil((y1 - y0) / 9.0)))
        for i in range(nx):
            for j in range(ny):
                q = g.intersection(box(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny,
                                       x0 + (x1 - x0) * (i + 1) / nx, y0 + (y1 - y0) * (j + 1) / ny))
                if q.is_empty or q.area < 0.5:
                    continue
                m.drape(mat, q, dz, step, r.choice(tints))
    else:
        m.drape(mat, g, dz, step, r.choice(tints))


def _flowerbed(m, x, y, ang, r, lod):
    """1.8 x 0.7 m bed: soil, a low hedge kerb and a few dull flower tufts."""
    ca, sa = math.cos(ang), math.sin(ang)
    z = float(ground(x, y))
    L, W = 1.8, 0.7
    ring = [(x + ca * u - sa * v, y + sa * u + ca * v)
            for u, v in ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2))]
    m.polygon("soil", ring, z + SOIL_Z, color=SOIL)
    for i in range(4):
        (u0, v0), (u1, v1) = ring[i], ring[(i + 1) % 4]
        m.box("hedge", ((u0 + u1) / 2, (v0 + v1) / 2, z + 0.19),
              (math.dist((u0, v0), (u1, v1)) + 0.06, 0.15, 0.26),
              rot=math.degrees(math.atan2(v1 - v0, u1 - v0)), color=r.choice(HEDGE))
    if lod == 0:
        for _ in range(r.randint(5, 8)):
            u, v = r.uniform(-L / 2 + 0.18, L / 2 - 0.18), r.uniform(-W / 2 + 0.12, W / 2 - 0.12)
            px, py = x + ca * u - sa * v, y + sa * u + ca * v
            m.quad("leaf", (px - 0.07, py, z + SOIL_Z), (px + 0.07, py, z + SOIL_Z),
                   (px + 0.05, py, z + 0.42), (px - 0.05, py, z + 0.42), color=r.choice(FLOWER))


def _garage_apron(m, b, r, lod):
    """Worn gravel in front of the garage row's door wall (the wall nearest a road)."""
    walls = [e for e in b["edges"] if e.get("road_dist") is not None]
    if not walls:
        return
    e = min(walls, key=lambda e: e["road_dist"])
    if e["len"] < 4:
        return
    n = np.array(e["normal"], float)
    p, q = np.array(b["ring"][e["i"]]), np.array(b["ring"][(e["i"] + 1) % len(b["ring"])])
    a, c = p + n * 0.25, q + n * 0.25
    g = LineString([a, c]).buffer(1.7, cap_style=2, join_style=2)
    g = g.difference(Polygon(b["ring"]))
    _drape(m, "gravel", g, GRAVEL_Z, GRAVEL_TINTS, r, step=4.0 if lod == 0 else 8.0)


def build(cell, m, lod):
    if lod >= 2:
        return
    r = rng(cell, "park")

    # ---- the memorial plaza: slabs around the statue, never over the mapped paving
    plaza = Point(*MEMO).buffer(PLAZA_R, resolution=24).difference(PP or shapely.Point(1e9, 1e9))
    _drape(m, "paving_slab", plaza, PAVE_Z, SLAB_TINTS, r, step=4.0)

    # ---- paved branch from the main park walk up to the plaza
    branch = LineString([(4916.8, 2734.6), (4916.2, 2741.5), (4915.6, 2746.6)]).buffer(1.1, cap_style=1)
    branch = branch.difference(PP or shapely.Point(1e9, 1e9)).difference(plaza)
    _drape(m, "paving", branch, PAVE_Z, SLAB_TINTS, r, step=4.0)

    # ---- spur from the plaza south-east to the third bench (4929.1, 2736.2)
    spur = LineString([(4918.4, 2747.6), (4924.0, 2742.8), (4928.6, 2737.4)]).buffer(0.8, cap_style=1)
    spur = spur.difference(PP or shapely.Point(1e9, 1e9)).difference(plaza)
    _drape(m, "paving", spur, PAVE_Z, SLAB_TINTS, r, step=4.0)

    # ---- gravel across the park from the crossing down to the bench group
    track = LineString([(4908.5, 2772.5), (4912.0, 2762.0), (4914.5, 2754.5)]).buffer(0.9, cap_style=2)
    track = track.difference(PP or shapely.Point(1e9, 1e9)).difference(plaza)
    _drape(m, "gravel", track, GRAVEL_Z, GRAVEL_TINTS, r, step=4.0 if lod == 0 else 8.0)

    # ---- flower beds: two flanking the crossing entry, two at the plaza approach
    if lod == 0:
        for x, y, a in ((4903.6, 2772.6, 0.35), (4911.2, 2772.0, -0.2),
                        (4912.6, 2745.0, 1.35), (4919.2, 2743.6, 1.75),
                        (4926.4, 2739.6, 0.9)):
            if _inb(x, y, 1.2) and not R.in_lane(x, y, 1.0):
                _flowerbed(m, x, y, a, rng((x, y), "bed"), lod)

    # ---- gravel aprons in front of the garage rows and the sheds
    for bid in ("w393503390", "w393503418", "w393506512", "w166926759", "w182315110"):
        b = D.by_id.get(bid)
        if b is not None and b.get("cell") == cell:
            _garage_apron(m, b, rng((bid, "apron")), lod)


def place(cell):
    """Bins by the two park entries and the plaza, a green container by the garage row.
    Everything is checked off the traffic lane; the benches and the statue already
    come from the map data through furniture.py."""
    out = []
    r = rng(cell, "place")
    blds = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]

    def ok(x, y, margin=0.35):
        if not _inb(x, y, 1.0):
            return False
        p = Point(x, y)
        if R.in_lane(x, y, 0.5):
            return False
        return not any(b.buffer(margin).covers(p) for b in blds)

    def zof(x, y):
        return float(ground(x, y)) + (0.13 if (SF.get("pavement") or shapely.Point(1e9, 1e9)).distance(Point(x, y)) < 0.01
                                      or (SF.get("path_paved") or shapely.Point(1e9, 1e9)).distance(Point(x, y)) < 0.01 else 0.0)

    for x, y in ((4903.2, 2771.0), (4912.6, 2770.6), (4911.6, 2747.6), (4919.4, 2753.4)):
        if ok(x, y):
            out.append(("furniture/bin_steel", x, y, zof(x, y), r.uniform(0, 360), 1.0))
    if ok(4933.0, 2630.8, 0.8):
        out.append(("furniture/container_green", 4933.0, 2630.8, float(ground(4933.0, 2630.8)), 12.0, 1.0))
    if ok(4812.5, 2637.0, 0.8):
        out.append(("furniture/container_green", 4812.5, 2637.0, float(ground(4812.5, 2637.0)), 100.0, 1.0))
    return out