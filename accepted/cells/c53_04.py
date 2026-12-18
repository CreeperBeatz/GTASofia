"""c53_04 (Искърско шосе 65-77, the Europa market and бл. 26): the ground around them.

What the shared modules leave empty here: the little stone fountain with its paved
apron on the yard by the footway (the map has it as an area, the modules draw no
water), the worn footpath along the north face of бл. 26 towards the market car
park, and the benches people put by the fountain, by the pond and by бл. 26.
Nothing in a traffic lane, nothing inside a building. Heights from ground();
lod 0 only - at distance a fountain is a dot."""
import math
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
      "pitch": .06, "flowerbed": .06, "parking": .0, "carriageway": .0,
      "tram_bed": .0, "water": .0, "yard": .06, "bare": .06, "industrial": .06}
ORDER = ("building", "cut", "carriageway", "tram_bed", "water", "steps", "cycleway",
         "pavement", "path_paved", "path_unpaved", "parking", "playground",
         "flowerbed", "pitch", "wood", "grass", "bare", "industrial", "yard")
ALLOW = ("grass", "yard", "bare")          # worn paths live on open ground only
BLOCKS = ("w16299789", "w167326415", "w167326452", "w221479820", "w167327009", "w167327015")
FX, FY = 8833.0, -671.0                    # the fountain the OSM area marks
GRAVEL = ("#d8d2c6", "#c8c2b6", "#bcb6aa")


def _cls(sf, x, y):
    p = Point(x, y)
    for k in ORDER:
        g = sf.get(k)
        if g is not None and g.contains(p): return k
    return "yard"


def _z(sf, x, y, extra=0.0):
    return ground(x, y) + DZ.get(_cls(sf, x, y), .06) + extra


def _footprints():
    return [Polygon(D.by_id[i]["ring"], D.by_id[i].get("holes") or []) for i in BLOCKS]


def build(cell, m, lod):
    if lod > 0: return m                                  # far view: the yard reads as it is
    sf = surfaces(cell)
    foot = _footprints()
    box = Polygon([(8800, -800), (9000, -800), (9000, -600), (8800, -600)])
    allow = None
    for k in ALLOW:
        g = sf.get(k)
        if g is not None: allow = g if allow is None else allow.union(g)
    # ---- paved apron and short footway spur to the fountain
    zf = ground(FX, FY) + .12
    disc = Point(FX, FY).buffer(4.4, 24).intersection(box)
    for f in foot: disc = disc.difference(f)
    if not disc.is_empty and disc.area > 1:
        m.drape("paving_slab", disc, .12, 2, "#b6b0a4")
    m.ribbon("paving_slab", [(FX, FY - 4.0), (FX + .4, FY - 11.0), (FX + 1.2, FY - 16.0)],
             2.2, lambda x, y: ground(x, y) + .12, "#b0aaa0")
    # ---- the fountain itself: stone rim, sunken water, a small jet
    m.revolve("stone", [(2.15, 0.0), (2.15, .48), (1.7, .48), (1.7, .0)],
              (FX, FY, zf), 18, "#b4ac9e")
    m.revolve("water", [(1.72, .44), (0.0, .44)], (FX, FY, zf), 18, "#61787c")
    m.revolve("stone", [(.20, .40), (.20, .80), (.11, .86)], (FX, FY, zf), 10, "#aca496")
    m.tube("water", [(FX, FY, zf + .86), (FX, FY, zf + 1.12)], .03, 5, "#c4d2d0")
    # ---- worn path along the north face of бл. 26 towards the market car park
    pts = [(8815, -751), (8845, -750), (8872, -749), (8896, -748)]
    g = LineString(pts).buffer(.9, cap_style=2, join_style=2).intersection(box).intersection(allow)
    for f in foot: g = g.difference(f)
    if not g.is_empty and g.area > .5:
        r = rng(pts[0][0], pts[0][1], "path")
        m.drape("gravel", g, .085, 2, r.choice(GRAVEL))
    return m


def place(cell):
    sf = surfaces(cell)
    foot = _footprints()
    out = []
    # two benches around the fountain, one by the pond, one on the path by бл. 26, a bin by the apron
    for (x, y, fx, fy, name) in ((8829.6, -673.6, FX, FY, "furniture/bench_iron"),
                                 (8836.6, -673.4, FX, FY, "furniture/bench"),
                                 (8884.0, -691.0, 8892, -699, "furniture/bench_flat"),
                                 (8859.0, -741.5, 8859, -749, "furniture/bench_iron"),
                                 (8836.8, -676.2, FX, FY, "furniture/bin_steel")):
        if R.in_lane(x, y, .3): continue
        p = Point(x, y)
        if any(f.contains(p) for f in foot): continue
        rot = math.degrees(math.atan2(fy - y, fx - x))
        out.append((name, x, y, _z(sf, x, y, .03), rot, 1.0))
    return out