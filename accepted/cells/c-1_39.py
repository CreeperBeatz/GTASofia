"""c-1_39: the scrubby fringe east of the service road - a two-floor shop row on the
service road, two huts, big scrub and the gated plot by the rail embankment.
Worn dirt: a forecourt in front of the shops, a track from the gate west to the huts."""
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from ks import D, ground, rng
from ks import roads as R

PATH_W = 3.0            # worn track through the scrub
APRON_W = 4.0           # dirt forecourt in front of the shop row
DZ = .08                # above grass/wood (dz .06) with 2 cm clear
SOIL = None             # natural soil texture, no darkening tint

_CLIP = None


def _clip_area():
    """Asphalt the dirt must not spill onto."""
    keep = [LineString([p[:2] for p in r["pts"]]).buffer(r["width"] / 2 + .6, cap_style=2)
            for r in R.drivable()]
    return unary_union(keep) if keep else None


def _drape(m, g, dz=DZ, tint=SOIL, mat="soil"):
    if _CLIP is not None and _CLIP.intersects(g): g = g.difference(_CLIP)
    if g.is_empty or g.area < 1: return
    m.drape(mat, g, dz, 3.0, tint)


def build(cell, m, lod):
    global _CLIP
    _CLIP = _clip_area()
    if lod >= 1: return                        # far views: the ground modules carry it
    r = rng("c-1_39", "paths")

    # dirt forecourt along the shop row's road face (edge -1997.0,6271.7 -> -1958.2,6242.7)
    _drape(m, LineString([(-1997.9, 6270.5), (-1959.0, 6241.5)]).buffer(APRON_W / 2, cap_style=2))

    # worn track from the gate (west end of w1188713501) to the hut by the scrub,
    # passing south of the wall tip at (-1849, 6343.3)
    _drape(m, LineString([(-1804.0, 6363.0), (-1818.0, 6350.0), (-1832.0, 6342.0), (-1846.0, 6338.0),
                          (-1860.0, 6340.0), (-1878.0, 6346.0), (-1892.0, 6351.0)]).buffer(PATH_W / 2))
    # branch north-east to the second hut m1804126391
    _drape(m, LineString([(-1892.0, 6351.0), (-1910.0, 6360.0), (-1930.0, 6372.0), (-1945.0, 6382.0),
                          (-1955.5, 6389.5)]).buffer(PATH_W / 2))
    # short spur from the track, round the east end of the shop row, to its forecourt
    _drape(m, LineString([(-1955.5, 6389.5), (-1951.0, 6360.0), (-1945.0, 6320.0), (-1940.0, 6285.0),
                          (-1943.0, 6262.0), (-1950.0, 6250.0)]).buffer(2.0))

    # gravel-ish pad at the door of hut m1804126391 (road face to the north)
    _drape(m, LineString([(-1955.3, 6393.4), (-1961.3, 6394.7)]).buffer(1.8, cap_style=2), mat="gravel")

    # a few tyre-scuffed patches in the yard by the shops
    for k in range(4):
        x, y = r.uniform(-1995, -1955), r.uniform(6245, 6270)
        g = Point(x, y).buffer(r.uniform(2.0, 4.5))
        if _CLIP is not None and _CLIP.intersects(g): g = g.difference(_CLIP)
        if g.is_empty or g.area < 4: continue
        m.drape("soil", g, .07, 4.0)


def place(cell):
    global _CLIP
    _CLIP = _clip_area()
    r = rng("c-1_39", "clutter")
    g = ground

    def ok(x, y, pad=.8):
        if R.in_lane(x, y, .25): return False
        return _CLIP is None or _CLIP.distance(Point(x, y)) >= pad

    def put(name, x, y, rot=0.0, sc=1.0):
        if not ok(x, y): return
        yield name, x, y, g(x, y), rot, sc

    # bins and a bench on the shop forecourt, facing out to the service road
    yield from put("furniture/bin_steel", -1986.5, 6261.0, rot=233)
    yield from put("furniture/bin_steel", -1969.5, 6249.0, rot=233)
    yield from put("furniture/bench_iron", -1981.3, 6260.2, rot=233)
    # bollard line at the forecourt edge
    for x, y in ((-1990.0, 6266.0), (-1978.0, 6257.0), (-1966.0, 6248.0)):
        yield from put("furniture/bollard", x, y)
    # clutter by the two huts
    yield from put("furniture/trashbag", -1955.0, 6388.0, rot=r.uniform(0, 360), sc=.9)
    yield from put("furniture/trashbag", -1962.0, 6388.5, rot=r.uniform(0, 360), sc=1.1)
    yield from put("furniture/container_green", -1952.5, 6392.5, rot=100)
    yield from put("furniture/block", -1891.0, 6348.5, rot=15)