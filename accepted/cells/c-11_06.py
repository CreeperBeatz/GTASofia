"""c-11_06 - Gorna banya North-East: 1930s-80s residential strip west of Nikolai Hrelkov,
industrial yard of concrete and sheet halls east of it. Added here (lod 0 only):
worn gravel tyre tracks and aprons between the halls, free-standing clotheslines in the
gaps between the houses, and props (benches, bins, postbox, containers, parked work cars).
Standalone: nothing imported from other cell files."""
import math
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

# ground classes a detail may stand / be drawn on, and the ones it must avoid
_YARD = ("yard", "industrial", "bare", "grass", "path_unpaved")
_ROAD = ("carriageway", "tram_bed", "cycleway", "steps", "pavement", "path_paved", "parking")
_ORDER = ("building", "cut", "water", "carriageway", "tram_bed", "cycleway", "steps", "pavement",
          "path_paved", "path_unpaved", "parking", "playground", "pitch",
          "flowerbed", "wood", "yard", "industrial", "bare", "grass")

SF, BLD = {}, {}


def _sf(cell):
    if cell not in SF: SF[cell] = surfaces(cell)
    return SF[cell]


def _bl(cell):
    if cell not in BLD: BLD[cell] = [Polygon(b["ring"]) for b in D.buildings if b["cell"] == cell]
    return BLD[cell]


def _cls(sf, x, y):
    p = Point(x, y)
    for c in _ORDER:
        g = sf.get(c)
        if g is not None and g.contains(p): return c
    return "grass"


def _free(cell, x, y, classes, inside=False):
    """True where a detail may be placed: right ground class, out of any traffic lane,
    (inside=True) not under a building footprint."""
    if _cls(_sf(cell), x, y) not in classes: return False
    if R.in_lane(x, y, .4): return False
    if inside and any(p.contains(Point(x, y)) for p in _bl(cell)): return False
    return True


def _near(cell, x, y, classes, step=1.0, n=6):
    """First spot near (x, y) (spiral of offsets) that passes _free."""
    if _free(cell, x, y, classes): return (x, y)
    for k in range(1, n):
        for dx, dy in ((step * k, 0), (-step * k, 0), (0, step * k), (0, -step * k),
                       (step * k, step * k), (-step * k, -step * k), (step * k, -step * k), (-step * k, step * k)):
            if _free(cell, x + dx, y + dy, classes): return (x + dx, y + dy)
    return None


# worn tracks through the industrial yard, between the halls
TRACKS = [
    [(-3924, -291), (-3912, -288), (-3902, -284), (-3894, -277), (-3886, -268), (-3874, -266), (-3862, -268), (-3850, -262), (-3838, -259)],
    [(-3926, -297), (-3916, -301), (-3906, -296), (-3896, -292), (-3886, -290)],
    [(-3878, -250), (-3868, -256), (-3858, -254), (-3846, -249), (-3834, -245)],
]
# gravel aprons in front of / around the big halls
APRONS = ["w175053386", "w175053480", "w175053356", "w175053298", "w441847926", "w175053490"]
# free-standing clotheslines in the gaps between houses (x, y, direction deg)
LINES = [(-3962, -273.5, 90), (-3961.5, -249, 90), (-3950, -211.5, 0), (-3898, -301, 0)]
CLOTH = ["#b9c0c4", "#c9bfa8", "#8f9aa3", "#a8b0ac", "#c4b7a6", "#b0a49a"]


def _clothesline(m, r, x, y, rot):
    """Two steel posts, two sagging wires, a few muted cloths: a side yard in use."""
    a = math.radians(rot); ca, sa = math.cos(a), math.sin(a); zb = ground(x, y); L = 4.6

    def P(u, z): return (x + u * ca, y + u * sa, zb + z)
    for u in (-L / 2, L / 2):
        m.tube("metal", [P(u, 0), P(u, 2.15)], .05, 6, "#7d7a72")
    for h in (1.95, 1.62):
        m.tube("metal_dark", [P(-L / 2, h), P(0, h - .07), P(L / 2, h)], .012, 4, "#6b675e")
    for k in range(r.randint(2, 4)):
        u = r.uniform(-L / 2 + .3, L / 2 - 1.5); w = r.uniform(.9, 1.4); h = r.uniform(.7, 1.0)
        col = r.choice(CLOTH); z0 = 1.9 if k % 2 else 1.57
        m.quad("fabric", P(u, z0), P(u + w, z0 - .02), P(u + w, z0 - h), P(u, z0 - h + .02), col)
        m.quad("fabric", P(u, z0 - h + .02), P(u + w, z0 - h), P(u + w, z0 - .02), P(u, z0), col)


def build(cell, m, lod):
    if lod > 0: return
    sf = _sf(cell); r = rng(cell, "yard")
    z = lambda x, y: ground(x, y) + .05
    for tr in TRACKS:                                    # worn gravel tyre tracks
        pts = [p for p in tr if _cls(sf, *p) in _YARD]
        if len(pts) >= 2:
            m.ribbon("gravel", pts, 4.5, z, color=r.choice(["#cfc9bd", "#c8c2b6", "#d4cec2"]))
    for bid in APRONS:                                   # gravel aprons around the halls
        b = next((b for b in D.buildings if b["id"] == bid), None)
        if not b: continue
        g = Polygon(b["ring"]).buffer(1.2)
        if _cls(sf, *b["centre"]) not in _YARD: continue
        if any(g.intersects(sf.get(c)) for c in ("carriageway", "pavement", "path_paved", "parking") if sf.get(c) is not None): continue
        m.drape("gravel", g, .04, 2.0, color="#c9c3b7")
    for x, y, rot in LINES:                              # clotheslines in the gaps:
        a = math.radians(rot); dx, dy = math.cos(a) * 2.3, math.sin(a) * 2.3
        if all(_free(cell, x + s * dx, y + s * dy, _YARD, inside=True) for s in (-1, 0, 1)):
            _clothesline(m, r, x, y, rot)


def place(cell):
    """Props: benches and bins on the pavement, postbox by the post office, containers and
    parked work cars in the yard. Every spot validated against ground class and lanes."""
    out = []
    g = lambda x, y: ground(x, y)
    for x, y, rot in [(-3955, -302, 90), (-3955, -250, 90), (-3955, -340, 90), (-3990, -212, 0)]:
        p = _near(cell, x, y, ("pavement",))
        if p: out.append(("furniture/bench_iron", p[0], p[1], g(*p) + .13, rot, 1.0))
    for x, y, rot in [(-3958, -281, 0), (-3924, -348, 90), (-3975, -337, 0)]:      # bins at entrances
        p = _near(cell, x, y, ("pavement", "path_paved"))
        if p: out.append(("furniture/bin_steel", p[0], p[1], g(*p) + .13, rot, 1.0))
    p = _near(cell, -3906, -219, ("pavement",))                                   # postbox by the post office
    if p: out.append(("furniture/postbox", p[0], p[1], g(*p) + .13, 180, 1.0))
    for x, y, rot in [(-3876, -250, 20), (-3921, -290, 10)]:                      # containers by the halls
        if _free(cell, x, y, _YARD, inside=True): out.append(("furniture/container_green", x, y, g(x, y) + .02, rot, 1.0))
    for x, y in [(-3888, -251), (-3870, -263), (-3923, -293), (-3852, -256)]:      # trash bags by the halls
        if _free(cell, x, y, _YARD, inside=True): out.append(("furniture/trashbag", x, y, g(x, y) + .02, 0, 1.0))
    for x, y in [(-3874, -254), (-3919, -288)]:                                    # concrete blocks in the yard
        if _free(cell, x, y, _YARD, inside=True): out.append(("furniture/block", x, y, g(x, y) + .02, 25, 1.0))
    for nm, x, y, rot in [("ducato", -3898, -268, 15), ("logan", -3876, -261, -30), ("wagon", -3862, -272, 80),
                          ("compact", -3918, -294, 5), ("hatch", -3908, -250, 60), ("saloon", -3846, -252, -10)]:
        if _free(cell, x, y, _YARD, inside=True): out.append(("vehicles/" + nm, x, y, g(x, y) + .02, rot, 1.0))
    return out