"""Cell c37_-1 (TU campus edge on buil. Sveta Klementa Ohridska): the metro
plaza with its worn pavement ribbon and benches, the service yard behind the
boulevard (garage row, car-repair hall, abandoned hall) with a dirt lane and
concrete aprons, and the bee-keeping hut with little flower beds.  Nothing tall
near a carriageway, nothing inside a footprint."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.15        # worn pavement ribbon: 2 cm above the 0.13 pavement, no flicker
DIRT_Z = 0.13        # dirt lane: 4 cm above the 0.09 aprons, under the 0.2 m check band
APRON_Z = 0.09       # concrete apron over yard or parking

# worn pavement through the metro plaza, 4 m out along the box's SE facade
PAVED = [
    ([(5695.0, -1669.1), (5700.1, -1664.1), (5705.2, -1659.1), (5710.3, -1654.2)], 2.2, "paving_slab", "#c8c4ba"),
]
# dirt service lane: corridor between garage and repair hall, yard branch, spur to the abandoned hall
DIRT = [
    ([(5618, -1758), (5625.5, -1773), (5633, -1788), (5639, -1800)], 2.2, "gravel", "#c3b9a3"),
    ([(5646, -1759), (5652, -1764), (5660, -1770)], 1.8, "gravel", "#c3b9a3"),
    ([(5654.5, -1762.9), (5666, -1760), (5683, -1757.7)], 1.4, "gravel", "#c5bba5"),
]
# concrete apron: strip in front of the garage doors (NE side) and the yard pad
APRON_LINE = ([(5613.9, -1759.7), (5620.5, -1772.5), (5627.2, -1785.4), (5633.8, -1798.2)], 3.0)
APRONS = [
    (5647, -1772, 5663, -1757),
]
# soil beds around the bee hut (w1126003123 at 5658,-1661, 4x4 m)
BEDS = [
    (5652, -1663, 5655, -1659),
    (5661, -1663, 5664, -1659),
]

PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")
SOIL = ("#8a7a62", "#94846c", "#7e7058")


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    m.ribbon(mat, pts, w, lambda xs, ys: ground(xs, ys) + dz, tint)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    if not patches:
        return
    n = max(2, int(line.length / 12))
    for _ in range(n):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


def _bed_z(cell, x0, y0, x1, y1):
    """Soil z of a bed: 0.16 where it touches pavement/path_paved (3 cm clear
    of the 0.13 surface, no flicker), else 0.13 over the 0.06 grass."""
    from ks import surfaces
    pts = [(x, y) for x in (x0 + 0.2, (x0 + x1) / 2, x1 - 0.2)
           for y in (y0 + 0.2, (y0 + y1) / 2, y1 - 0.2)]
    for cls, g in surfaces(cell).items():
        if cls in ("pavement", "path_paved", "steps"):
            for (x, y) in pts:
                if g.contains(shapely.Point(x, y)):
                    return 0.16
    return DIRT_Z


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "plaza")
    fine = lod == 0
    step = 4 if fine else 16
    for pts, w, mat, tint in PAVED:
        _ribbon(m, pts, w, mat, tint, PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    for pts, w, mat, tint in DIRT:
        _ribbon(m, pts, w, mat, tint, DIRT_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        m.drape("concrete", LineString(APRON_LINE[0]).buffer(APRON_LINE[1] / 2, cap_style=1, join_style=1),
                APRON_Z, 2, "#a9a59d")
        for (x0, y0, x1, y1) in APRONS:
            m.drape("concrete", shapely.box(x0, y0, x1, y1), APRON_Z, 8, "#a39f96")
            for _ in range(6):                      # oil stains and patched pours
                cx = r.uniform(x0 + 0.5, x1 - 0.5)
                cy = r.uniform(y0 + 0.5, y1 - 0.5)
                s = r.uniform(0.5, 1.4)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b3afa6", "#87837b")))
        for (x0, y0, x1, y1) in BEDS:
            bz = _bed_z(cell, x0, y0, x1, y1)
            m.drape("soil", shapely.box(x0, y0, x1, y1), bz, 4, r.choice(SOIL))
            for _ in range(3):                      # sparse dry tufts, muted colours
                cx, cy = r.uniform(x0 + 0.3, x1 - 0.3), r.uniform(y0 + 0.3, y1 - 0.3)
                m.drape("grass_dry", shapely.buffer(shapely.Point(cx, cy), r.uniform(0.16, 0.3)), bz + 0.02, 2,
                        r.choice(("#a49c78", "#93906c", "#aca47e")))


def _z(cell, x, y):
    """Standing height: top of the surface class the point falls in."""
    from ks import surfaces
    for cls, g in surfaces(cell).items():
        if cls in ("pavement", "path_paved", "steps") and g.contains(shapely.Point(x, y)):
            return ground(x, y) + 0.13
    return ground(x, y) + 0.06


def place(cell):
    for n, x, y, rot in (
        ("furniture/bench_iron", 5697.0, -1664.5, 200),   # plaza, facing the entrances
        ("furniture/bench_iron", 5706.0, -1663.5, 160),
        ("furniture/info_board", 5701.5, -1663.0, 270),   # metro plan board
        ("furniture/bin_steel", 5697.4, -1667.4, 0),
        ("furniture/bike_rack", 5703.5, -1664.5, 90),
        ("furniture/bench", 5662.0, -1664.8, 180),        # by the bee hut
        ("furniture/cabinet", 5648.0, -1772.0, 90),       # yard corner, by the hall
        ("furniture/cabinet_s", 5604.0, -1776.0, 0),
        ("furniture/bin_steel", 5621.5, -1774.0, 30),     # service yard, by the garage doors
    ):
        yield n, x, y, _z(cell, x, y), rot, 1.0