"""c-2_39: northern fringe of Lyulin 1 - workshops, a warehouse, shed yards and the
Метродепо „Обеля" rail spurs. Worn dirt paths tie the sheds and shops to the road,
gravel aprons at the loading doors, and yard clutter. Nothing stands in a lane."""
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from ks import D, ground, rng
from ks import roads as R

# ---- sizes in metres
PATH_W = 3.0            # worn dirt path between buildings and the road
TRACK_W = 2.4           # narrower cart track through the shed yards
APRON_DZ = .08          # gravel aprons sit above yard (dz .06) with 2 cm clear
PATH_DZ = .08
SOIL = None             # natural soil texture, no darkening tint

_CLIP = None


def _rails():
    out = []
    for r in D.roads:
        if r["kind"] in ("rail_rail", "rail_subway", "rail_tram") and r.get("cell") == "c-2_39":
            out.append([p[:2] for p in r["pts"]])
    return out


def _clip_area():
    """Asphalt + rail corridors: paths and props stay off these."""
    keep = [LineString([p[:2] for p in r["pts"]]).buffer(r["width"] / 2 + .6, cap_style=2)
            for r in R.drivable()]
    keep += [LineString(pl).buffer(3.0) for pl in _rails()]
    return unary_union(keep) if keep else None


def _path(m, pts, width, mat="soil", dz=PATH_DZ, tint=SOIL):
    """A worn path: buffer the polyline, clip away asphalt/rail, drape on the terrain."""
    g = LineString(pts).buffer(width / 2, cap_style=1, join_style=1)
    if _CLIP is not None and _CLIP.intersects(g):
        g = g.difference(_CLIP)
    if g.is_empty or g.area < 1: return
    m.drape(mat, g, dz, 3.0, tint)


def _apron(m, a, b, width):
    """Gravel apron in front of a door wall: a soft pad, not a slab."""
    g = LineString([a, b]).buffer(width / 2, cap_style=2)
    if _CLIP is not None and _CLIP.intersects(g): g = g.difference(_CLIP)
    if g.is_empty or g.area < 1: return
    m.drape("gravel", g, APRON_DZ, 3.0)


def build(cell, m, lod):
    global _CLIP
    _CLIP = _clip_area()
    if lod >= 1: return                        # far views: the ground modules carry it
    r = rng("c-2_39", "paths")

    # service stub (w1240856271) -> the two industrial sheds at the south end
    _path(m, [(-2148.0, 6246.0), (-2141.0, 6237.0), (-2133.0, 6228.0), (-2126.0, 6219.0)], PATH_W)
    _path(m, [(-2153.0, 6238.0), (-2155.0, 6232.0), (-2154.0, 6228.5)], PATH_W)
    # apron along w26668245 road face and w310768860 road face
    _apron(m, (-2117.0, 6209.0), (-2137.5, 6223.5), 5.0)
    _apron(m, (-2149.5, 6228.5), (-2160.5, 6237.5), 4.5)

    # the two roadside strip buildings: worn spurs up to the unclassified road
    _path(m, [(-2097.0, 6270.0), (-2095.0, 6278.0), (-2093.5, 6291.0)], PATH_W)
    _path(m, [(-2080.5, 6269.0), (-2078.0, 6275.0), (-2075.0, 6285.0)], PATH_W)

    # shed cluster along the road: a cart track linking them, spurs to each door
    _path(m, [(-2144.5, 6339.5), (-2148.0, 6345.0), (-2151.5, 6350.5), (-2149.0, 6358.0),
              (-2142.0, 6364.0), (-2129.5, 6370.5), (-2127.5, 6376.0)], TRACK_W)
    _apron(m, (-2145.0, 6343.5), (-2150.0, 6347.0), 3.5)                        # m1785226346
    _apron(m, (-2153.0, 6350.0), (-2159.0, 6355.0), 3.5)                        # w26670676

    # warehouse w26669013: gravel along its long road face, spur towards the road
    _apron(m, (-2166.5, 6287.5), (-2194.5, 6309.0), 5.0)
    _path(m, [(-2172.0, 6292.0), (-2178.0, 6300.0), (-2183.0, 6308.0)], 2.4)

    # kiosk m1793326372 gets a small dirt pad towards the road bend
    _apron(m, (-2067.0, 6370.0), (-2067.0, 6375.0), 4.0)

    # depot plaza (SW, by the yard tracks): a couple of worn truck ruts, nothing else
    for off in (-1.1, 1.1):
        _path(m, [(-2190.0 + off, 6246.0), (-2181.0 + off, 6239.0), (-2172.0 + off, 6233.0), (-2166.0 + off, 6229.0)], 1.6)

    # scattered soil patches where tyres have torn the yard open (very light tint)
    for k in range(6):
        x, y = r.uniform(-2190, -2120), r.uniform(6210, 6340)
        g = Point(x, y).buffer(r.uniform(2.5, 6.0))
        if _CLIP is not None and _CLIP.intersects(g): g = g.difference(_CLIP)
        if g.is_empty or g.area < 4: continue
        m.drape("soil", g, .07, 4.0)


def place(cell):
    global _CLIP
    _CLIP = _clip_area()
    r = rng("c-2_39", "clutter")
    g = ground

    def ok(x, y, pad=.8):
        if R.in_lane(x, y, .25): return False
        return _CLIP is None or _CLIP.distance(Point(x, y)) >= pad

    def put(name, x, y, rot=0.0, sc=1.0):
        if not ok(x, y): return
        yield name, x, y, g(x, y), rot, sc

    # containers and skips by the workshop doors
    yield from put("furniture/container", -2124.0, 6216.5, rot=148)
    yield from put("furniture/container_green", -2163.0, 6288.0, rot=124)
    yield from put("furniture/container", -2152.0, 6349.0, rot=-17, sc=.85)
    # waste bags piled by the shed doors and the warehouse apron
    for x, y in ((-2128.0, 6371.0), (-2127.0, 6373.5), (-2150.5, 6348.0), (-2133.0, 6224.0), (-2162.5, 6291.0)):
        yield from put("furniture/trashbag", x, y, rot=r.uniform(0, 360), sc=r.uniform(.8, 1.2))
    # concrete blocks by the sheds
    yield from put("furniture/block", -2131.0, 6222.0, rot=20)
    yield from put("furniture/block", -2155.0, 6346.5, rot=73, sc=.9)
    # cabinet + bin by the kiosk
    yield from put("furniture/cabinet", -2068.5, 6367.3, rot=200)
    yield from put("furniture/bin_steel", -2063.8, 6370.5, rot=30)
    # bollard row in front of the long strip shops (off the carriageway, clear of both rows)
    for x, y in ((-2096.9, 6269.8), (-2099.0, 6270.9), (-2101.0, 6271.8), (-2102.6, 6272.7)):
        yield from put("furniture/bollard", x, y)
    # a van and cars parked in the yards, never on the road
    yield from put("vehicles/ducato", -2125.6, 6218.4, rot=148)
    yield from put("vehicles/compact", -2146.5, 6351.0, rot=-17)
    yield from put("vehicles/hatch", -2129.0, 6369.2, rot=65)