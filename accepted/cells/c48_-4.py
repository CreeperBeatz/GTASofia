"""c48_-4: the green wedge between bul. Tsarigradsko shose and bul. Hristo Kolumb:
billboards on the embankment, the OMV forecourt, a cafe terrace by the playground
and worn dirt paths where people actually walk. Nothing else: the ground is trees
and bridges, left to the shared modules."""
import math
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng
from ks import roads as R

# faded billboard faces: one dull colour block each, no brand logos invented
FACE = ["#b6aea2", "#a9a99d", "#c0b6a6", "#9d9a90", "#b3aca0"]
FABRIC = ["#8d4a3c", "#4f6b52", "#9a8f76"]


def _road_dir(cell, x, y):
    """Direction the nearest drivable road runs at (x, y), degrees ccw from east."""
    best = None
    for r in D.in_cell("roads", cell):
        if r.get("kind") in ("footway", "steps", "cycleway") or r.get("bridge"):
            continue
        ln = LineString([p[:2] for p in r["pts"]])
        d = ln.distance(Point(x, y))
        if d < 90 and (best is None or d < best[0]):
            s = ln.project(Point(x, y))
            a, b = ln.interpolate(max(0, s - .5)), ln.interpolate(min(ln.length, s + .5))
            best = (d, math.degrees(math.atan2(b.y - a.y, b.x - a.x)), ln.interpolate(s))
    return best


def _quad(m, mat, cx, cy, cz, nx, ny, w, h, color=None):
    """One vertical quad w x h centred (cx, cy, cz), front face towards (nx, ny)."""
    tx, ty = -ny, nx
    p = lambda su, sv: (cx + tx * su * w / 2, cy + ty * su * w / 2, cz + sv * h / 2)
    m.quad(mat, p(-1, -1), p(1, -1), p(1, 1), p(-1, 1), color)


def _billboard(m, x, y, ang, r):
    """Steel post pair + framed panel, face turned to the road it advertises to."""
    z = ground(x, y)
    a = math.radians(ang)
    tx, ty = math.cos(a), math.sin(a)                    # panel long side
    nx, ny = -ty, tx                                    # face normal
    if nx * (x - 7900) + ny * (y - -2300) < 0:          # turn it to the traffic side
        nx, ny = -nx, -ny
    for u in (-1.55, 1.55):
        m.box("metal_dark", (x + tx * u, y + ty * u, z + 1.15), (.16, .16, 2.3), math.degrees(a))
    m.box("metal_dark", (x, y, z + 3.45), (4.1, .16, 2.5), math.degrees(a))
    col = r.choice(FACE)
    _quad(m, "plaster", x + nx * .10, y + ny * .10, z + 3.45, nx, ny, 3.9, 2.3, col)
    _quad(m, "plaster", x - nx * .10, y - ny * .10, z + 3.45, -nx, -ny, 3.9, 2.3, "#a8a29a")


def _parasol(m, x, y, z, r):
    m.box("metal_dark", (x, y, z + 1.3), (.07, .07, 2.6))
    m.revolve("fabric", [(0.0, 2.72), (1.35, 2.06), (1.30, 2.02), (0.0, 2.66)], (x, y, z), sides=8,
              color=r.choice(FABRIC))


def _table(m, x, y, z):
    m.box("metal_dark", (x, y, z + .36), (.09, .09, .72))
    m.box("plastic", (x, y, z + .74), (.75, .75, .05))


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "det")
    z = ground

    # ---- billboards mapped on the embankment and at the crossings
    for p in D.points.get("billboard", []):
        if p.get("cell") != cell:
            continue
        rd = _road_dir(cell, p["x"], p["y"])
        ang = rd[1] if rd else r.uniform(0, 180)
        _billboard(m, p["x"], p["y"], ang, r)

    # ---- OMV forecourt: asphalt pad under and around the canopy (dz 0, never in a way)
    m.drape("paving", Polygon([(7944, -2311), (7999, -2311), (7999, -2244), (7944, -2244)]), 0.0, step=6)

    # ---- cafe terrace in the mapped outdoor_seating plot
    tx0, ty0, tx1, ty1 = 7973, -2266, 7985, -2254
    m.drape("paving_slab", Polygon([(tx0, ty0), (tx1, ty0), (tx1, ty1), (tx0, ty1)]), .13, step=6)
    for i, (px, py) in enumerate([(7976.0, -2263.0), (7979.5, -2258.5), (7982.5, -2262.0)]):
        _parasol(m, px, py, z(px, py) + .13, r)
        _table(m, px + .0, py + 1.1, z(px, py) + .13)
    # worn dirt path from the pavement to the terrace
    m.drape("gravel", Polygon([(7970, -2268), (7974, -2269), (7976, -2264), (7972, -2263)]), .02, step=4)


def place(cell):
    r = rng(cell, "pl")
    # benches round the playground, a bin by the terrace: nothing the data already maps
    for x, y, rot in [(7977.5, -2252.5, 90), (7986.5, -2256.5, -90)]:
        if not R.in_lane(x, y, .4):
            yield "furniture/bench", x, y, ground(x, y) + .06, rot + r.uniform(-5, 5), 1.0
    yield "furniture/bin_steel", 7972.5, -2265.0, ground(7972.5, -2265.0) + .06, 20.0, 1.0
