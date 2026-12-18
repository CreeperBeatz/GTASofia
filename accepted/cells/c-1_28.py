"""Cell c-1_28 (Lyulin 9/10 south edge: blk. 160/161, the old department store
"Lyulin City Center" on бул. Джавахарлал Неру, Lidl, blk. 954): worn paved
ribbons from the entrances to the boulevards, a cafe terrace in front of
Ancona Station, dirt apron behind the service sheds."""
import math
import shapely
from shapely.geometry import LineString, box as sbox
from ks import D, ground, rng, cell_box
from ks import roads as R

PAVE_Z = 0.13
UNPAVE_Z = 0.02
GRASS_Z = 0.06

PATHS = [
    ([(-1822, 4040), (-1830, 4046), (-1838, 4052), (-1844, 4056)], 2.0, "#c6c2b8"),   # blk.160/Ancona -> Pasteur
    ([(-1916, 4040), (-1910, 4036), (-1906, 4032)], 2.0, "#c9c5bb"),                  # City Center foot -> lane
    ([(-1860, 4124), (-1856, 4118), (-1852, 4112)], 2.0, "#c4c0b6"),                  # Lidl foot -> service st.
    ([(-1930, 4160), (-1922, 4152), (-1916, 4146)], 2.0, "#c8c4ba"),                  # blk.954 tower -> lane
]
DIRT = [
    ([(-1852, 4150), (-1846, 4146), (-1840, 4144)], 2.0, "#b0a48e"),   # behind the service sheds
]
# cafe terrace in front of Ancona Station (fast food, w744821143), south face
TERRACE = [(-1828, 4036), (-1819, 4036), (-1819, 4042), (-1828, 4042)]
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")


def _neighbours(cell):
    s, rest = cell[2:].split("_")
    c, r = int(s), int(rest)
    return [f"c{c + dc}_{r + dr}" for dc, dr in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1))]


def _free(cell):
    x0, y0, x1, y1 = cell_box(cell).bounds
    free = sbox(x0 + 1, y0 + 1, x1 - 1, y1 - 1)
    bad = []
    for c in _neighbours(cell):
        for b in D.in_cell("buildings", c):
            bad.append(shapely.Polygon(b["ring"]).buffer(1.5))
        for rd in D.in_cell("roads", c):
            if rd["kind"] in ("footway", "path"):
                continue
            bad.append(LineString(rd["pts"]).buffer(rd.get("width", 4) / 2 + 0.7))
        for a in D.in_cell("areas", c):
            k = (a.get("tags") or {}).get("amenity") or a.get("kind")
            if k in ("parking", "fuel"):
                g = a.get("geom") or a.get("polygon")
                if g is not None:
                    bad.append(shapely.shape(g) if not isinstance(g, shapely.Geometry) else g)
    if bad:
        free = free.difference(shapely.union_all(bad))
    return free


def _ribbon(m, free, pts, w, mat, dz, tint, step, r, patches, patch_cols):
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).intersection(free)
    if g.is_empty or g.area < 0.5:
        return
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    line = LineString(pts)
    for _ in range(max(2, int(line.length / 14))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


def _terrace(m, ring):
    """Paved terrace with two parasols and a low tube rail on the street side."""
    g = shapely.Polygon(ring)
    m.drape("paving", g, PAVE_Z + 0.02, 4, "#cbc7bd")
    cx = sum(p[0] for p in ring) / len(ring)
    cy = sum(p[1] for p in ring) / len(ring)
    for dx, col in ((-1.6, "#96543f"), (1.6, "#5c7484")):
        x, y = cx + dx, cy
        gz = ground(x, y)
        m.tube("metal_dark", [(x, y, gz), (x, y, gz + 2.4)], 0.035, 5, "#5d5a54")
        n = 8
        pts = [(x + 1.3 * math.cos(2 * math.pi * i / n), y + 1.3 * math.sin(2 * math.pi * i / n), gz + 2.15)
               for i in range(n)]
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]
            m.tri("fabric", [(x, y, gz + 2.45), a, b], color=col)


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    free = _free(cell)
    for pts, w, tint in PATHS:
        _ribbon(m, free, pts, w, "paving_slab", PAVE_Z, tint, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    for pts, w, tint in DIRT:
        _ribbon(m, free, pts, w, "gravel", UNPAVE_Z, tint, step, r, fine, ("#a89c86", "#d8ceb8"))
    if fine:
        _terrace(m, TERRACE)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot, dz in (
        ("furniture/picnic_table", -1824.5, 4038.5, 90, PAVE_Z),   # Ancona terrace
        ("furniture/picnic_table", -1822.0, 4040.0, 90, PAVE_Z),
        ("furniture/bench_iron", -1826.5, 4039.5, 90, PAVE_Z),
        ("furniture/bench", -1904.0, 4028.0, 20, GRASS_Z),         # City Center / office foot
        ("furniture/bin_steel", -1918.0, 4030.0, 0, GRASS_Z),      # City Center plaza
        ("trees/shrub", -1921.0, 4025.0, 0, GRASS_Z),
        ("trees/shrub", -1915.0, 4025.0, 40, GRASS_Z),
        ("furniture/bench_iron", -1922.0, 4150.0, 200, PAVE_Z),    # blk.954 foot
        ("furniture/bin_steel", -1832.0, 4047.0, 0, PAVE_Z),
        ("furniture/bin_steel", -1888.0, 4120.0, 0, GRASS_Z),      # Lidl apron
        ("furniture/bin_steel", -1926.0, 4132.0, 0, GRASS_Z),      # blk.954 foot
    ):
        yield n, x, y, ground(x, y) + dz, rot + r.uniform(-6, 6), 0.9 + 0.2 * r.random()