"""c55_11 - office/retail strip on Христофор Колумб: a paved walkway along the retail
front (between the shop facades and the Капитан Петко Попганчев lane) with benches and
bins for the shops, and a worn gravel desire line from the parking across to the west
facade of the office building."""
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, surfaces

PAVE_Z = 0.115    # paved sheet above terrain (mapped path_paved sits at .13)
GRAVE_Z = 0.085   # worn gravel: 2.5 cm over the .06 grass sheet, no flicker
SHEET = dict(pavement=.13, path_paved=.13, cycleway=.13, path_unpaved=.02, grass=.06,
             wood=.06, yard=.06, bare=.045, industrial=.02, parking=0.0,
             carriageway=0.0, pitch=.02, playground=.06, flowerbed=.06, water=-.6)

# worn desire lines: (material, dz, width, centre line)
PATHS = [
    ("paving", PAVE_Z, 1.6, [(9224, 789.6), (9245, 784.6), (9265, 780), (9283, 775.6)]),
    ("gravel", GRAVE_Z, 1.8, [(9298, 698), (9310, 694), (9320, 690)]),
]


def _trim(cell):
    """everything a path must not sit on: buildings, water, roads, parking, mapped paths"""
    keep = ("water", "carriageway", "parking", "pavement", "path_paved",
            "path_unpaved", "cycleway", "steps")
    sf = surfaces(cell)
    bits = [g for k, g in sf.items() if k in keep and g is not None and not g.is_empty]
    bits += [b.poly() for b in D.buildings if b.poly().intersects(shapely.box(*D.cells[cell]["bounds"]))]
    return shapely.union_all(bits) if bits else shapely.Point(1e7, 1e7)


def build(cell, m, lod):
    cut = _trim(cell)
    for mat, dz, w, pts in PATHS:
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).difference(cut)
        m.drape(mat, g, dz, 2, "#d2cec6" if mat == "gravel" else "#c9c5bd")


def _z(cell, x, y):
    """height a prop stands at: mapped pavement .13, my sheets at their dz, else terrain"""
    p = Point(x, y)
    for mat, dz, w, pts in PATHS:
        if LineString(pts).buffer(w / 2, cap_style=2).contains(p):
            return dz
    for k, g in surfaces(cell).items():
        if g is not None and not g.is_empty and g.contains(p):
            return SHEET.get(k, .06) if k in ("pavement", "path_paved", "cycleway") else 0.0
    return 0.0


def place(cell):
    out = [
        # retail front walkway: benches face the shops, bins between the doors
        ("furniture/bench", 9240.0, 785.5, -90, 1.0),
        ("furniture/bench", 9262.0, 780.8, -90, 1.0),
        ("furniture/bin_steel", 9250.0, 783.0, 0, 1.0),
        ("furniture/bin_steel", 9272.0, 777.5, 0, 1.0),
        # gravel desire line: bin and bench half way to the office facade
        ("furniture/bin_steel", 9315.0, 691.5, 0, 1.0),
        ("furniture/bench_iron", 9313.0, 692.0, 180, 1.0),
    ]
    for n, x, y, r, s in out:
        yield n, x, y, ground(x, y) + _z(cell, x, y), r, s