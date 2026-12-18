"""c55_10 - Sofia Airport Center park: the mapped network (promenade around the lake,
courtyard connector, footway to the bakery) is complete; what was missing is street
furniture: benches and bins on the lake promenade, a bin by the courtyard, a bike rack
at the mapped bike parking and a waste container in the service yard. One short worn
gravel desire line links the west end of the promenade with the courtyard connector
where only lawn lies between them."""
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
    ("gravel", GRAVE_Z, 1.6, [(9308, 452), (9310, 465), (9311, 478)]),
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
    g = ground
    out = [
        # lake promenade: benches face the water, bins at both ends of the seating
        ("furniture/bench", 9344.0, 449.5, g(9344.0, 449.5) + .13, -90, 1.0),
        ("furniture/bench_iron", 9349.0, 448.8, g(9349.0, 448.8) + .13, -90, 1.0),
        ("furniture/bin_steel", 9352.5, 449.8, g(9352.5, 449.8) + .13, 0, 1.0),
        # courtyard connector: bin and bike rack at the mapped bike parking
        ("furniture/bin_steel", 9312.0, 492.0, g(9312.0, 492.0) + .13, 0, 1.0),
        ("furniture/bike_rack", 9310.5, 491.0, g(9310.5, 491.0), 90, 1.0),
        # courtyard in front of the entrance notch
        ("furniture/bin_steel", 9365.0, 489.0, g(9365.0, 489.0) + .13, 0, 1.0),
        # service yard north of the building
        ("furniture/container", 9350.0, 577.0, g(9350.0, 577.0), 20, 1.0),
    ]
    for n, x, y, z, r, s in out:
        yield n, x, y, z, r, s