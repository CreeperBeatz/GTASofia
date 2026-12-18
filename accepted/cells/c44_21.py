"""c44_21 — the block between бул. Ботевградско шосе and Кап. Райчо Николов / Бесарабия.

South: the slab row of the boulevard (1965 brick, 1965/80s prefab, 2000s modern blocks)
with its tram bed; behind it the courtyards with the kindergarten, garages and the
old houses of the north edge. What the generic modules leave empty: the worn dirt
paths people cut across the courtyards, benches on the pavement corner and by the
kindergarten, bins at the block entrances.
"""
import shapely
from shapely.geometry import LineString
from ks import ground, surfaces


def _free(cell):
    """yard + grass + bare: the ground a worn path may cross"""
    sf = surfaces(cell)
    gs = [sf[k] for k in ("yard", "grass", "bare") if sf.get(k) is not None and not sf[k].is_empty]
    return shapely.union_all(gs) if gs else None


def _worn(m, pts, free, w=1.3, dz=.08):
    """a dirt path worn by feet: 2 cm above the yard, clipped so it never
    crosses a lane or a building"""
    q = LineString(pts).buffer(w, cap_style=2, join_style=2).intersection(free)
    if not q.is_empty and q.area > 2:
        m.drape("soil", q, dz, step=2)


def build(cell, m, lod):
    if lod > 0:
        return
    free = _free(cell)
    if free is None:
        return
    # courtyard between the two slab rows at Бесарабия / Кап. Николов
    _worn(m, [(7145, 2706), (7158, 2710), (7176, 2716)], free)
    # courtyard west, between the 6-fl panels and the houses
    _worn(m, [(7088, 2722), (7087, 2733), (7090, 2743)], free)
    # from the courtyard to the two kindergartens
    _worn(m, [(7146, 2745), (7152, 2751), (7160, 2756)], free, w=1.1)


def place(cell):
    g = lambda x, y: float(ground(x, y))
    # pavement corner at Бесарабия: bench facing the street, as everywhere in Sofia
    yield "furniture/bench_iron", 7118.6, 2700.5, g(7118.6, 2700.5) + .13, 0.0, 1.0
    # by the entrance of the 1965 slab, under the trees of the yard
    yield "furniture/bench_iron", 7148.0, 2690.0, g(7148.0, 2690.0) + .06, 0.0, 1.0
    yield "furniture/bin_steel", 7147.0, 2691.5, g(7147.0, 2691.5) + .06, 30.0, 1.0
    # kindergarten: benches where parents wait, bin at the door
    yield "furniture/bench", 7145.5, 2755.5, g(7145.5, 2755.5) + .06, 270.0, 1.0
    yield "furniture/bench", 7166.0, 2759.0, g(7166.0, 2759.0) + .06, 270.0, 1.0
    yield "furniture/bin_steel", 7143.5, 2754.0, g(7143.5, 2754.0) + .06, 210.0, 1.0
    # courtyard bench on the worn path
    yield "furniture/bench_iron", 7090.0, 2740.0, g(7090.0, 2740.0) + .06, 270.0, 1.0