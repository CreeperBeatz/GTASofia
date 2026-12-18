"""c55_12 - Astral Business Center and the Aleksandria restaurant: a paved link from the
bus stop to the restaurant door, worn gravel lines from the west parking to the
restaurant terrace and through the park to the ГВА gate, with benches and bins along
the Astral north courtyard, the park path and the restaurant front."""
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
    ("paving", PAVE_Z, 2.2, [(9331, 892), (9330, 899), (9330, 905)]),
    ("gravel", GRAVE_Z, 1.8, [(9282, 903), (9292, 907), (9301, 910)]),
    ("gravel", GRAVE_Z, 1.6, [(9372, 958), (9380, 966), (9388, 972), (9396, 978)]),
    ("gravel", GRAVE_Z, 1.8, [(9356, 946), (9364, 958), (9372, 972), (9384, 995)]),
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
        # Astral north courtyard: benches and bins along the facade
        ("furniture/bench", 9370.0, 906.0, -90, 1.0),
        ("furniture/bench", 9380.0, 904.5, -90, 1.0),
        ("furniture/bin_steel", 9374.0, 906.0, 0, 1.0),
        ("furniture/bin_steel", 9366.0, 904.5, 0, 1.0),
        # park path towards the ГВА gate
        ("furniture/bench", 9380.0, 966.0, -90, 1.0),
        ("furniture/bench", 9390.0, 974.0, -90, 1.0),
        ("furniture/bin_steel", 9388.0, 972.0, 0, 1.0),
        # restaurant front by the west parking
        ("furniture/bench", 9296.0, 908.0, 0, 1.0),
        ("furniture/bin_steel", 9292.0, 906.5, 0, 1.0),
    ]
    for n, x, y, r, s in out:
        yield n, x, y, ground(x, y) + _z(cell, x, y), r, s