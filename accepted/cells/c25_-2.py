"""Zoo service yard (north edge of Borisova Gradina): the service sheds, garages and animal
houses stand in a clearing inside the park. What is missing is the ground they work on:
gravel aprons around every building, so the sheds do not float in grass, and one worn dirt
track between the yard and the animal houses. Everything is draped on the terrain, so it
follows the slope; nothing stands up higher than 10 cm."""
import shapely
from ks import D, ground, rng, surfaces

APRON = 2.6          # m of gravel apron around each service building
GRAVEL_Z = .10       # m above the terrain: yard/wood drape sits at .06
TRACK_Z = .08


def _open(cell):
    """Ground that is not a road, water or a building: where aprons may be laid."""
    s = surfaces(cell)
    g = shapely.GeometryCollection()
    for k in ("yard", "bare", "grass", "wood", "industrial"):
        if k in s: g = shapely.union_all([g, s[k]])
    return g


def build(cell, m, lod):
    if lod > 1: return
    step = 5 if lod == 0 else 10
    open_g = _open(cell)
    r = rng(cell, "apron")
    for b in D.in_cell("buildings", cell):
        p = b.poly()
        if p.area < 30: continue
        pad = p.buffer(APRON + r.uniform(-.4, .6), join_style=2).intersection(open_g)
        if pad.is_empty or pad.area < 12: continue
        m.drape("gravel", pad, GRAVEL_Z, step)
    # one worn dirt track from the animal houses across the clearing to the garages
    a, b2 = D.by_id["w1313945033"].poly(), D.by_id["w406678447"].poly()
    line = shapely.LineString([a.representative_point(), b2.representative_point()]).buffer(1.6, cap_style=2)
    line = line.intersection(open_g).difference(shapely.union_all([D.by_id[i].poly() for i in ("w1313945033", "w406678447")]))
    if not line.is_empty: m.drape("soil", line, TRACK_Z, step)


def place(cell):
    r = rng(cell, "yard")
    # a bench and a bin at the garage row: someone works here all day
    x, y = 3340.5 + r.uniform(-1, 1), -1891.0 + r.uniform(-1, 1)
    yield "furniture/bench", x, y, ground(x, y), 90.0 + r.uniform(-8, 8), 1.0
    x, y = 3342.0, -1893.5
    yield "furniture/bin_steel", x, y, ground(x, y), r.uniform(0, 360), 1.0