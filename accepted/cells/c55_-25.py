"""Open ground c55_-25 between Самоковско шосе and the pitch: three low pavilions
(the sports complex and two store sheds), a tree grove and grass. The detail is thin
on purpose: gravel aprons and worn paths in front of the pavilions, a couple of
benches and bins where people would stand.

Everything is placed from the real surfaces: gravel only inside yard/grass minus the
carriageway and the pavilions themselves.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, cell_box

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06, "parking": .00}


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved", "industrial", "pitch", "playground"))
    free = U(("yard", "grass", "bare")).difference(blocked).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _gravel(m, poly):
    """a worn gravel patch laid 3 cm above the grass it sits on"""
    if poly.is_empty or poly.area < 6: return
    m.drape("gravel", poly, .09, 2.0)


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    pav = sf.get("pavement")
    for b in D.in_cell("buildings", cell):
        r = rng(b.id, "apron")
        # gravel apron along the pavilion front, on the side facing the open grass
        front = b.poly().buffer(3.0).intersection(free)
        _gravel(m, front)
        # worn path from the front door towards the pavement along Самоковско шосе
        if pav is not None and not pav.is_empty:
            c = b.poly().centroid
            tgt = min(pav.geoms if pav.geom_type.startswith("Multi") else [pav],
                      key=lambda p: p.distance(c))
            p0 = tgt.representative_point()
            line = shapely.LineString([(c.x, c.y), (p0.x, p0.y)]).buffer(.9, cap_style=2)
            _gravel(m, line.intersection(free))
    # a worn shortcut across the grove, north-east of the pitch
    line = shapely.LineString([(9352, -6462), (9372, -6500), (9386, -6540)]).buffer(.8, cap_style=2)
    _gravel(m, line.intersection(free))


def place(cell):
    sf, free = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    # benches and bins in front of each pavilion: try the 8 directions around the
    # footprint and take the first that lands on open ground (not the pitch, not the road)
    for b in D.in_cell("buildings", cell):
        c = b.poly().centroid
        found = []
        for rad in (4.5, 7.0):
            for k in range(8):
                a = k * math.pi / 4
                x, y = c.x + math.cos(a) * rad, c.y + math.sin(a) * rad
                if ok(x, y, ("grass", "yard", "pavement")): found.append((x, y, a))
            if found: break
        if found:
            x, y, a = found[0]
            out.append(("furniture/bench", x, y, z(x, y), math.degrees(a), 1.0))
        if len(found) > 1:
            x, y, a = found[1]
            out.append(("furniture/bin_steel", x, y, z(x, y), 0, 1.0))
    # a table in the grove for anyone sitting out the heat
    if ok(9346, -6466, ("grass", "wood", "yard")):
        out.append(("furniture/picnic_table", 9346, -6466, z(9346, -6466), 30, 1.0))
    return out