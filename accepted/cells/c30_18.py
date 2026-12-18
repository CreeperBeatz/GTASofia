"""c30_18 — Centre/Oborishte SE, west half: бул. Янко Сакъзов row + quiet Марин Дринов /
Сан Стефано rows + the Borisova Gradina park strip in the north of the cell.

Hand-made details (things the generic ground/props modules do not know):
  * the Кестена park-café terrace: a small paved pad east of the café with two planter
    boxes at its corners (the picnic tables stand on it via place());
  * nothing else invented — the park paths, the pitch and the tram stops are mapped data.
"""
import shapely
from ks import ground, rng, surfaces

TERRACE = (4224.5, 2143.5, 4231.5, 2151.5)          # x0, y0, x1, y1 — pad east of w464705989
PLANTERS = [(4225.1, 2144.1), (4230.9, 2150.9)]     # concrete box + hedge, flanking the pad


def build(cell, m, lod):
    if cell != "c30_18":
        return
    step = 3.0 if lod == 0 else 12.0
    pad = shapely.geometry.box(*TERRACE)
    # paving_slab pad 15 cm above the terrain (the mapped footway beside it sits at 13 cm)
    m.drape("paving_slab", pad, 0.15, step)
    if lod > 1:
        return
    r = rng(cell, "cafe")
    for x, y in PLANTERS:
        z = ground(x, y) + 0.15
        m.box("concrete", (x, y, z + 0.25), (0.85, 0.85, 0.5), 0, "#a9a294")
        m.box("hedge", (x, y, z + 0.68), (0.72, 0.72, 0.42), r.uniform(0, 90), "#5d7a4a")


def place(cell):
    """Park benches facing the footway loop, bins by the main path, café tables on the pad."""
    if cell != "c30_18":
        return
    S = surfaces(cell)
    r = rng(cell, "cellplace")

    def z_of(x, y, pad=False):
        if pad:
            return ground(x, y) + 0.15
        cls = next((k for k in ("pavement", "path_paved", "path_unpaved")
                    if S.get(k) is not None and S[k].covers(shapely.geometry.Point(x, y))), None)
        return ground(x, y) + (0.13 if cls else 0.06)

    # benches along the park loop (rot points at the footway)
    for x, y, rot, iron in ((4220, 2136, 90, 1), (4260, 2133, 90, 0), (4280, 2133, 90, 1),
                            (4310, 2130, 90, 0), (4330, 2130, 90, 1), (4355, 2133, -90, 0),
                            (4375, 2148, 50, 1), (4390, 2142, -130, 0), (4270, 2151, 125, 1),
                            (4300, 2169, 125, 0), (4345, 2163, 70, 1)):
        yield ("furniture/bench_iron" if iron else "furniture/bench"), x, y, z_of(x, y), rot + r.uniform(-4, 4), 0.95 + 0.1 * r.random()
    # waste bins where people leaving the tram actually walk
    for x, y in ((4245, 2139), (4302, 2133)):
        yield "furniture/bin_steel", x, y, z_of(x, y), r.uniform(0, 360), 1.0
    # café terrace: three picnic tables and two benches on the pad
    for x, y in ((4226.2, 2145.2), (4229.7, 2148.0), (4226.4, 2150.3)):
        yield "furniture/picnic_table", x, y, z_of(x, y, pad=True), r.uniform(0, 180), 1.0
    for x, y, rot in ((4230.6, 2144.6, 160), (4225.4, 2149.9, -30)):
        yield "furniture/bench_iron", x, y, z_of(x, y, pad=True), rot, 1.0