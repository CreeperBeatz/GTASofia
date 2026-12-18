"""c55_-18: one house in a clearing of the South Sofia forest above the quarter.
Details here: a low wire garden fence with a gate gap towards the track, a wood stack by
the wall, a bench in the shade - the small things that say somebody keeps this place."""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

HERE = "c55_-18"


def _on_pave(sf, x, y):
    for k in ("pavement", "path_paved"):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)):
            return True
    return False


def build(cell, m, lod):
    if cell != HERE or lod > 0:
        return
    bx = D.cells[cell]["bounds"]
    inside = sbox(bx[0] + .5, bx[1] + .5, bx[2] - .5, bx[3] - .5)
    house = D.by_id.get("m2928314811")
    if house is None:
        return
    r = rng(cell, "garden")
    _garden_fence(m, house, r, inside)
    _wood_stack(m, house, r)


def _garden_fence(m, b, r, inside):
    """Low wire fence on wooden stakes around the plot, gate gap on the south side."""
    poly = shapely.Polygon(b["ring"])
    g = poly.buffer(5.0, join_style=1).intersection(inside)
    if g.is_empty:
        return
    ring = list(g.exterior.coords)[:-1]
    ln = LineString(ring + [ring[0]])
    n = max(6, int(ln.length / 2.6))
    pts = [ln.interpolate(i / n, normalized=True) for i in range(n)]
    cx, cy = poly.centroid.x, poly.centroid.y
    posts = []
    for i, p in enumerate(pts):
        q = pts[(i + 1) % n]
        mx, my = (p.x + q.x) / 2, (p.y + q.y) / 2
        # gate gap: the middle of the south side
        if my < cy - 3 and abs(mx - cx) < 1.6 and r.random() < .85:
            continue
        if R.in_lane(p.x, p.y, .4) or R.in_lane(q.x, q.y, .4):
            continue
        gz = ground(p.x, p.y)
        posts.append((p.x, p.y, gz))
        m.tube("wood", [(p.x, p.y, gz - .25), (p.x, p.y, gz + 1.05)], .045, 5, r.choice(["#6b4a33", "#7d5a40", "#5f4a35"]))
        # three wires to the next stake
        j = (i + 1) % n
        qx, qy = q.x, q.y
        qgz = ground(qx, qy)
        if qgz - gz > .8 or math.hypot(qx - p.x, qy - p.y) > 4.2:
            continue                                    # too steep or too long a span: skip wires here
        for h in (.40, .68, .96):
            m.tube("metal_dark", [(p.x, p.y, gz + h), (qx, qy, qgz + h)], .014, 3)


def _wood_stack(m, b, r):
    """A stack of sawn logs against the house wall, under the window."""
    R0 = min(b["ring"], key=lambda p: p[1])               # southernmost corner
    x, y = R0[0] + 2.2, R0[1] - 1.4
    if R.in_lane(x, y, .5):
        return
    gz = ground(x, y)
    ang = math.degrees(math.atan2(b["ring"][1][1] - b["ring"][0][1], b["ring"][1][0] - b["ring"][0][0]))
    for row in range(3):
        for k in range(4 - row):
            m.tube("bark", [(x - 1.2 + k * .34 + row * .17, y, gz + .16 + row * .3),
                            (x - 1.2 + k * .34 + row * .17, y - 2.4, gz + .16 + row * .3)], .16, 7,
                   r.choice(["#7d6a54", "#6b4a33", "#86643f"]))


def place(cell):
    if cell != HERE:
        return
    sf = surfaces(cell)
    z = lambda x, y: ground(x, y) + (.13 if _on_pave(sf, x, y) else .06)
    # bench in the grass north of the house, facing the street
    yield "furniture/bench", 9284.0, -5183.5, z(9284.0, -5183.5), 90, 1.0