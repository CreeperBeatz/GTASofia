"""c10_-7: Ивелин Димитров street - two brick co-op blocks of the late 1970s and a
newer four-storey block over a big retail box (tyres Примекс), then the old
village rows of 420-та street below the stream, all in wood.

Added here (the generic modules leave the courts and footways empty):
  - the court in front of the brick blocks: trodden path from the pavement to the
    entrances, two benches and bins under the street trees, a bike rack;
  - a small children's corner on the grass by the construction site: sand box with
    board edge, slide and swing, a bench for the parents;
  - the retail box: bins, a bench, a bike rack and worn tracks in front, cars
    parked along the service road;
  - 420-та street: path stubs from the gates, two small fenced gardens with
    clothes lines and fruit trees between the houses.

Nothing stands in a traffic lane or inside a building.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as RO

RUT = "#8a837a"
PATH = "#9a938a"
WIRE = "#6e6a62"
WOOD = "#6b4a33"

_BP = None


def _bpolys():
    global _BP
    if _BP is None:
        bx = shapely.box(*D.cells["c10_-7"]["bounds"]).buffer(30)
        _BP = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(bx)])
    return _BP


def _free(x, y, gap=.5):
    if RO.in_lane(x, y, .3): return False
    return not _bpolys().buffer(gap).contains(Point(x, y))


def _plot_ok(r):
    return all(_free(x, y, .2) for x, y in r.exterior.coords)


def _track(m, pts, w=1.8, color=PATH, dz=.03):
    m.drape("gravel", LineString(pts).buffer(w / 2, cap_style=2, join_style=1), dz, 2.0, color)


def _rut(m, pts, w=3.0, color=RUT):
    m.drape("gravel", LineString(pts).buffer(w / 2, cap_style=1, join_style=1), .025, 2.0, color)


def _fence(m, ring, h=.95, kind="wire", r=None):
    ring = list(ring)
    if ring[0] != ring[-1]: ring.append(ring[0])
    if kind == "sheet":
        for i in range(len(ring) - 1):
            (x0, y0), (x1, y1) = ring[i], ring[i + 1]
            L = math.dist((x0, y0), (x1, y1))
            if L < .3: continue
            n = max(1, round(L / 2.0))
            for k in range(n):
                px, py = x0 + (x1 - x0) * (k + .5) / n, y0 + (y1 - y0) * (k + .5) / n
                m.box("metal", (px, py, ground(px, py) + h / 2), (L / n - .04, .03, h), math.degrees(math.atan2(y1 - y0, x1 - x0)),
                      r.choice(["#7d8286", "#8a5f43", "#6e7a72", "#96897a"]) if r else "#7d8286")
        return
    for i in range(len(ring) - 1):
        (x0, y0), (x1, y1) = ring[i], ring[i + 1]
        L = math.dist((x0, y0), (x1, y1))
        n = max(1, round(L / 2.2))
        for k in range(n):
            px, py = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
            m.box("metal_dark", (px, py, ground(px, py) + h / 2), (.05, .05, h), 0, WIRE, bottom=False)
        for hv in (h - .08, h - .45):
            m.tube("metal_dark", [(x0, y0, ground(x0, y0) + hv), (x1, y1, ground(x1, y1) + hv)], .012, 4, WIRE)


def _clothes(m, p, q, h=1.5):
    for (x, y) in (p, q):
        if not _free(x, y, .2): return
        m.tube("metal", [(x, y, ground(x, y)), (x, y, ground(x, y) + h)], .03, 6, "#8f9294")
    z0, z1 = ground(*p) + h, ground(*q) + h
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (z0 + z1) / 2 - .12)
    m.tube("metal_dark", [(p[0], p[1], z0), mid, (q[0], q[1], z1)], .008, 4, "#4c4a46")


def _plot(m, r, r2):
    if not _plot_ok(r): return
    kind = r2.choice(["wire", "sheet", "boards"])
    _fence(m, list(r.exterior.coords)[:-1], 1.5 if kind == "sheet" else .95, kind, r2)
    c = r.centroid
    _clothes(m, (r.bounds[0] + 1.2, c.y), (r.bounds[2] - 1.2, c.y))
    if _free(c.x, c.y, 1.0):
        _track(m, [(r.bounds[0] + .6, c.y), (c.x, c.y)], 1.2, "#948d82", .03)


def _sandbox(m, x, y, s=3.0):
    """A square of sand with a low board edge - the standard yard playground."""
    r = SBox(x - s / 2, y - s / 2, x + s / 2, y + s / 2)
    m.drape("sand", r, .16, 2.0, "#cbb98e")
    for i in range(4):
        (x0, y0), (x1, y1) = list(r.exterior.coords)[i], list(r.exterior.coords)[i + 1]
        m.box("wood", ((x0 + x1) / 2, (y0 + y1) / 2, ground(x, y) + .12), (math.dist((x0, y0), (x1, y1)), .06, .24),
              math.degrees(math.atan2(y1 - y0, x1 - x0)), WOOD)


def build(cell, m, lod):
    r = rng(cell, "details")
    if lod >= 1:
        for pts, col in (
            (((352, -2901), (365, -2908), (378, -2916)), PATH),
            (((206, -2940), (210, -2930), (216, -2924)), RUT),
        ):
            m.drape("gravel", LineString(pts).buffer(1.2, cap_style=2), .03, 6.0, col)
        return
    # ---- court in front of the brick blocks: path, and a worn strip to the stops
    _track(m, ((340, -2896), (352, -2901), (366, -2909), (380, -2917)), 2.0)
    _track(m, ((352, -2901), (356, -2894), (360, -2888)), 1.6)
    # ---- children's corner on the grass east of the blocks
    _sandbox(m, 389, -2872, 3.0)
    _track(m, ((383, -2876), (389, -2872), (394, -2868)), 1.4, "#948d82")
    # ---- retail box: worn tracks in front and along the service road
    _rut(m, ((204, -2946), (206, -2936), (210, -2928)), 2.6)
    _track(m, ((240, -2922), (252, -2930), (258, -2940)), 1.8)
    # ---- 420-та street: gate stubs and two small gardens
    for pts in (
        ((236, -2828), (240, -2822)),
        ((259, -2820), (262, -2814)),
        ((245, -2808), (250, -2802)),
        ((221, -2815), (226, -2809)),
        ((279, -2827), (283, -2821)),
    ):
        _track(m, pts, 1.5)
    _plot(m, SBox(246, -2828, 258, -2820), r)
    _plot(m, SBox(266, -2830, 276, -2821), r)


def place(cell):
    r = rng(cell, "props")
    bp = _bpolys()

    def ok(x, y, gap=.6):
        return not RO.in_lane(x, y, .3) and not bp.buffer(gap).contains(Point(x, y))

    # court of the brick blocks: benches, bins, bike rack
    if ok(352, -2902): yield "furniture/bench", 352, -2902, ground(352, -2902), -35, 1.0
    if ok(372, -2912): yield "furniture/bench", 372, -2912, ground(372, -2912), -35, 1.0
    for x, y in ((356, -2904), (368, -2911)):
        if ok(x, y): yield "furniture/bin_steel", x, y, ground(x, y), 0, 1.0
    if ok(346, -2898): yield "furniture/bike_rack", 346, -2898, ground(346, -2898), -35, 1.0
    # children's corner: slide, swing, a bench for the parents
    if ok(392, -2870): yield "furniture/slide", 392, -2870, ground(392, -2870), 140, 1.0
    if ok(386, -2874): yield "furniture/swing", 386, -2874, ground(386, -2874), 20, 1.0
    if ok(393, -2876): yield "furniture/bench", 393, -2876, ground(393, -2876), 60, 1.0
    # retail box front: bins, bench, bike rack
    for x, y in ((204, -2941), (206, -2930)):
        if ok(x, y): yield "furniture/bin_steel", x, y, ground(x, y), 90, 1.0
    if ok(204, -2935): yield "furniture/bench", 204, -2935, ground(204, -2935), 90, 1.0
    if ok(208, -2926): yield "furniture/bike_rack", 208, -2926, ground(208, -2926), 0, 1.0
    # fruit trees and shrubs in the 420-та gardens
    for x, y in ((252, -2824), (271, -2826)):
        if ok(x, y, 1.0): yield "trees/fruit", x, y, ground(x, y), r.uniform(0, 360), .85
    for x, y in ((243, -2816), (263, -2818)):
        if ok(x, y): yield "trees/shrub", x, y, ground(x, y), r.uniform(0, 360), 1.0
    # parked cars along the service road by the retail box and the blocks
    for x, y, rot in ((210, -2924, 5), (218, -2923, 5), (226, -2924, 5),
                      (344, -2899, -35), (350, -2903, -35), (362, -2910, -35)):
        if ok(x, y, .2): yield "vehicles/" + r.choice(["hatch", "logan", "wagon", "punto", "compact", "suzuki"]), x, y, ground(x, y), rot, 1.0