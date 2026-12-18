"""c31_18 — Centre/Oborishte SE, east half: the rest of the бул. Янко Сакъзов row, the
quiet Марин Дринов / Проф. Асен Златаров rows, the villa quarter and the LDS meetinghouse
with its fenced plot, plus the western edge of Борисова градина in the north.

Hand-made details:
  * a worn gravel footpath from the park-edge footway to the "На загиналите във ВСВ"
    memorial — the memorial sits 9 m off the mapped paths, exactly where a shortcut appears;
  * one bench beside the memorial facing it. The church-plot fence, gate and information
    board are mapped data (barriers / furniture modules).
"""
import shapely
from ks import ground, rng, surfaces

MEMORIAL = (4410.0, 2141.0)
PATH_PTS = [(4413.5, 2131.0), (4412.5, 2134.5), (4411.2, 2137.5), (4410.4, 2140.2)]   # footway -> memorial


def build(cell, m, lod):
    if cell != "c31_18":
        return
    if lod > 1:
        return
    r = rng(cell, "shortcut")
    zs = [ground(x, y) for x, y in PATH_PTS]
    z = max(zs) + 0.03
    # worn gravel strip, 1.3 m wide, slightly wandering
    pts = [(x + r.uniform(-0.25, 0.25), y) for x, y in PATH_PTS]
    m.ribbon("gravel", pts, 1.3, z, color="#a29a8b")


def place(cell):
    """Park benches facing the footway strip, one bench facing the memorial, bins."""
    if cell != "c31_18":
        return
    S = surfaces(cell)
    r = rng(cell, "cellplace")

    def z_of(x, y):
        cls = next((k for k in ("pavement", "path_paved", "path_unpaved")
                    if S.get(k) is not None and S[k].covers(shapely.geometry.Point(x, y))), None)
        return ground(x, y) + (0.13 if cls else 0.06)

    for x, y, rot, iron in ((4420, 2124, 90, 0), (4430, 2124, 90, 1), (4450, 2127, -90, 0),
                            (4465, 2127, -90, 1), (4480, 2121, 90, 0), (4485, 2121, 90, 1),
                            (4505, 2124, -90, 0), (4515, 2124, -90, 1), (4535, 2118, 90, 0),
                            (4555, 2121, -90, 1), (4565, 2121, -90, 0), (4425, 2172, 175, 1)):
        yield ("furniture/bench_iron" if iron else "furniture/bench"), x, y, z_of(x, y), rot + r.uniform(-4, 4), 0.95 + 0.1 * r.random()
    # bench facing the memorial from the new shortcut
    yield "furniture/bench_iron", 4414.0, 2138.0, z_of(4414.0, 2138.0), 143.0, 1.0
    for x, y in ((4447, 2125), (4517, 2122)):
        yield "furniture/bin_steel", x, y, z_of(x, y), r.uniform(0, 360), 1.0