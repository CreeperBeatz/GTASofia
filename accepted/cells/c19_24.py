"""c19_24 - Kozlodуй / Oхрид / Strandzha / Vrania / Lada / Opylchenska, Banishora.

Hand-made details of this one cell: worn dirt desire-paths through the courtyards and
the green wedge east of Strandzha, a gravel pad for the waste containers at block 44,
and the street furniture the data does not carry (benches, containers, bins, bollards).
Standalone on purpose: nothing is imported from other cell files.
"""
from shapely.geometry import Point, box as sbox
from ks import ground, rng, surfaces
from ks import roads

# ---- surface heights above the terrain (docs/CONTRACT.md, ground dz table) --------------
_SZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02,
       "grass": .06, "wood": .06, "yard": .06, "flowerbed": .06,
       "playground": .06, "pitch": .06,
       "parking": .0, "carriageway": .0, "tram_bed": .0, "bare": .0, "industrial": .0}
_PATH_DZ = .14          # worn dirt rides 14 cm above the terrain: areas.py drapes its
                       # grass_dry worn patches at +.09/+.115, so a path at +.09 gets swallowed
                       # mid-cell; +.14 keeps it 2 cm clear of the highest patch everywhere
_SF = {}


def _sf(cell):
    if cell not in _SF:
        _SF[cell] = list(surfaces(cell).items())
    return _SF[cell]


def _sz(x, y, sf):
    """height of the ground surface under (x, y) above the terrain"""
    for k, g in sf:
        if g.contains(Point(x, y)):
            return _SZ.get(k, .0)
    return .0


def _ribbon_dz(sf, extra):
    """z callable for m.ribbon: terrain + surface height + extra"""
    def z(xs, ys):
        q = [(x, y) for x, y in zip(xs, ys)]
        return ground(xs, ys) + [ _sz(x, y, sf) + extra for x, y in q ]
    return z


def _dense(pts, step=1.5):
    """Resample a polyline every ~step m. A ribbon quad is a flat chord between its points:
    on this cell's 12% slopes a 7 m chord sags up to 15 cm under the terrain and the grass
    drape (8 m grid) swallows it; 1.5 m chords sag < 1 cm."""
    out = [tuple(pts[0])]
    for a, b in zip(pts, pts[1:]):
        d = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** .5
        n = max(1, int(d / step))
        for k in range(1, n + 1):
            out.append((a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n))
    return out


def build(cell, m, lod):
    sf = _sf(cell)
    r = rng(cell, "paths")
    # ---- worn dirt path through the green wedge east of Strandzha -----------------------
    m.ribbon("soil", _dense([(2133, 3253), (2129, 3246), (2125, 3239), (2123, 3231), (2124, 3226)]),
             2.4 + r.uniform(-.1, .2), _ribbon_dz(sf, _PATH_DZ - .06))
    # ---- courtyard path along the east face of banishora bl.44 --------------------------
    m.ribbon("soil", _dense([(2038, 3313), (2036, 3304), (2034, 3296), (2031, 3288), (2028, 3284)]),
             1.8, _ribbon_dz(sf, _PATH_DZ - .06))
    # ---- short spur from the courtyard path to the slab's entrance ----------------------
    m.ribbon("soil", _dense([(2034, 3297), (2030, 3295), (2027, 3294)]), 1.4, _ribbon_dz(sf, _PATH_DZ - .06))
    # ---- gravel pad where the containers stand (courtyard, on grass) ---------------------
    if lod < 2:
        m.drape("gravel", sbox(2032, 3294, 2040.5, 3300), dz=.09, step=2)


def place(cell):
    sf = _sf(cell)
    r = rng(cell, "props")
    out = []

    def put(name, x, y, rot, scale=1.0):
        if roads.in_lane(x, y, .3):                                  # never in a traffic lane
            q = roads.push_out(x, y, .5)
            if q is None:
                return
            x, y = q
        if roads.prop_blocks_lane(name, x, y, rot, scale):
            return
        out.append((name, x, y, ground(x, y) + _sz(x, y, sf), rot, scale))

    # waste containers and bags at block 44's courtyard (the gravel pad is under them)
    put("furniture/container", 2036, 3297, 0)
    put("furniture/trashbag", 2033.5, 3295, r.uniform(0, 360), r.uniform(.9, 1.1))
    put("furniture/trashbag", 2039, 3295.5, r.uniform(0, 360), r.uniform(.9, 1.1))
    # containers at the two shop fronts that have them (Oхрид 23, Oхрид 27)
    put("furniture/container_green", 2146, 3351, 0)
    put("furniture/trashbag", 2149, 3352, r.uniform(0, 360))
    put("furniture/container_green", 2104, 3364, 90)
    put("furniture/trashbag", 2101, 3363, r.uniform(0, 360))
    # benches on the pavements: Kozlodуй (two, facing the street) and Strandzha (to the green)
    put("furniture/bench_iron", 2035, 3317, 90)
    put("furniture/bench_iron", 2047, 3312, 90)
    put("furniture/bench_iron", 2137, 3250, 180)
    put("furniture/bench", 2168, 3346, 180)
    # postbox by the Oхрид crossroad, bollards guarding the Dita front, bike rack by the tower
    put("furniture/postbox", 2168.5, 3354, 90)
    put("furniture/bollard", 2172, 3349, 0)
    put("furniture/bollard", 2174, 3349, 0)
    put("furniture/bollard", 2176, 3349, 0)
    put("furniture/bike_rack", 2012, 3356, 0)
    return out