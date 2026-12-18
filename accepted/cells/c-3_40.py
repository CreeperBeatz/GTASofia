"""c-3_40: the village side of Obelya South - a row of single-storey shops on the
corner, old farm houses along a service lane, two sheds and a yard track at the
south-west corner. Detail here is domestic: board fences along the lane, wood
stacks, one container by the sheds, and bollards + bins keeping cars off the
shop frontage. Nothing grand; worn, patchy, lived-in."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, cell_box, surfaces
from ks import roads as R

WOOD = ["#8a7a62", "#7a6a52", "#9a8a70"]
_HSG = None
_RAILBUF = None


def _hsg():
    global _HSG
    if _HSG is None:
        _HSG = shapely.union_all([b.poly().buffer(.3) for b in D.buildings])
    return _HSG


def _railbuf():
    """Everything within 2.5 m of a rail centre line - tracks, ballast shoulders."""
    global _RAILBUF
    if _RAILBUF is None:
        _RAILBUF = shapely.union_all([R.line(r) for r in R.by_id().values()
                                      if "rail" in str(r.get("kind") or "")]).buffer(2.5)
    return _RAILBUF


def free(x, y, m=1.0):
    """Ground where clutter may stand: out of every traffic lane, out of buildings
    and out of the rail buffers."""
    p = Point(x, y)
    return (not R.in_lane(x, y, m)) and (not _hsg().contains(p)) and (not _railbuf().contains(p))


def box_ok(x, y, rot, L, W, m=0.5):
    """True when all four corners of an L x W box at (x, y, rot) stand on free ground."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for su in (-1, 1):
        for sv in (-1, 1):
            px = x + su * L / 2 * ca - sv * W / 2 * sa
            py = y + su * L / 2 * sa + sv * W / 2 * ca
            if not free(px, py, m):
                return False
    return True


def clear_line(p0, p1, m=1.2, step=0.8):
    """True when the whole segment stays clear - fences must not cross a building."""
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    n = max(2, int(L / step))
    return all(free(p0[0] + (p1[0] - p0[0]) * k / n, p0[1] + (p1[1] - p0[1]) * k / n, m)
               for k in range(n + 1))


def _surf_z(cell, x, y):
    """Ground plus the height of whatever paving sheet lies at this point."""
    z = ground(x, y)
    try:
        for k, g in surfaces(cell).items():
            if k in ("pavement", "path_paved", "steps") and g is not None and shapely.contains(g, Point(x, y)):
                return z + .13
    except Exception:
        pass
    return z


def fence(m, p0, p1, lod, r):
    """Village board fence along a lane: posts, one rail, vertical boards with gaps."""
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    if L < 1.5: return
    ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
    ang = math.degrees(math.atan2(uy, ux))
    col = r.choice(WOOD)
    n = max(2, round(L / 2.4))
    for k in range(n + 1):
        t = k / n
        px, py = p0[0] + ux * L * t, p0[1] + uy * L * t
        m.box("wood", (px, py, ground(px, py) + .72), (.09, .09, 1.44), ang, col)
    if lod:
        m.box("wood", ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, ground((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2) + 1.1), (L, .05, .12), ang, col)
        return
    nb = max(2, int(L / .17))
    tone = r.uniform(.85, 1.0)
    for k in range(nb):
        t = (k + .5) / nb
        px, py = p0[0] + ux * L * t, p0[1] + uy * L * t
        zz = ground(px, py)
        f = tone * r.uniform(.88, 1.0)
        c = "#" + "".join(f"{max(0, min(255, int(int(col[i:i + 2], 16) * f))):02x}" for i in (1, 3, 5))
        m.box("wood", (px, py, zz + .74), (.125, .035, 1.42), ang, c)


def pallets(m, x, y, rot, n, lod, r, load=False):
    z = ground(x, y)
    for k in range(n):
        m.box("wood", (x + r.uniform(-.06, .06), y + r.uniform(-.06, .06), z + .065 + k * .15), (1.2, .8, .13), rot + r.uniform(-7, 7), "#9a8a68" if k % 2 else "#8a7a58")
    if load and lod == 0:
        m.box("wood", (x, y, z + .13 + n * .15 + .3), (1.05, .75, .6), rot + r.uniform(-7, 7), "#6f5f4c")


def container(m, x, y, rot, color, lod, r):
    z = ground(x, y)
    L, W, H = 6.06, 2.44, 2.59
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def P(u, v, h):
        return (x + u * ca - v * sa, y + u * sa + v * ca, z + h)

    for s in (-1, 1):
        m.box("wood", P(s * (L / 2 - .6), 0, .05), (.24, W + .2, .1), rot, "#6f5f4c")
    m.box("metal", (x, y, z + .1 + H / 2), (L, W, H), rot, color)
    if lod: return
    for su in (-1, 1):
        for sv in (-1, 1):
            m.box("metal", P(su * (L / 2 - .07), sv * (W / 2 - .07), .1 + H / 2), (.14, .14, H + .02), rot, "#4a4640")
    for k in range(int((L - .6) / .36)):                           # vertical corrugation ribs
        u = -L / 2 + .3 + k * .36
        for sv in (-1, 1):
            m.box("metal", P(u, sv * (W / 2 + .015), .1 + H / 2), (.07, .03, H - .1), rot, color)
    for sv in (-1, 1):
        m.tube("metal", [P(L / 2 + .05, sv * W / 4, .3), P(L / 2 + .05, sv * W / 4, .1 + H - .15)], .03, sides=5, color="#8e8a80")


def build(cell, m, lod):
    r = rng(cell, "lane340")
    x0, y0, x1, y1 = cell_box(cell).bounds

    def put(x, y):
        return x0 + 2.5 < x < x1 - 2.5 and y0 + 2.5 < y < y1 - 2.5

    # board fences around the two houses at the north end of the lane: one along the
    # lane to the west, one across the house's south yard - positions verified clear
    for ax, ay, bx, by in ((-2287.0, 6552.0, -2287.0, 6562.0),
                           (-2283.5, 6549.3, -2274.0, 6549.3),
                           (-2297.0, 6536.5, -2285.0, 6536.5)):
        p0, p1 = (ax, ay), (bx, by)
        if put(*p0) and put(*p1) and clear_line(p0, p1, 1.2):
            fence(m, p0, p1, lod, r)
    # wood stacks and pallets by the houses
    if box_ok(-2289, 6514, 84, 1.4, 1.0, .5): pallets(m, -2289, 6514, 84, r.randint(2, 4), lod, r, load=True)
    if box_ok(-2334, 6494, 10, 1.4, 1.0, .5): pallets(m, -2334, 6494, 10, r.randint(2, 3), lod, r, load=r.random() < .7)
    if box_ok(-2276, 6512, -15, 1.4, 1.0, .5): pallets(m, -2276, 6512, -15, r.randint(1, 2), lod, r)
    # containers by the two sheds at the west edge, corners clear of shed and track
    if put(-2382, 6494) and box_ok(-2382, 6494, 0, 6.06, 2.44, .6):
        container(m, -2382, 6494, 0, "#5e6e62", lod, r)
    if put(-2386, 6594) and box_ok(-2386, 6594, 135, 6.06, 2.44, .6):
        container(m, -2386, 6594, 135, "#7a4a3a", lod, r)


def place(cell):
    """Bins and a bench by the shop row; a row of bollards where the parking ends."""
    r = rng(cell, "shops340")
    b = D.by_id.get("w26665804")
    if b is None: return
    ring = b["ring"]
    # the shop frontage: the edge facing Ефрем Каранфилов
    edge = None
    for e in b.get("edges") or []:
        if (e.get("road") or "") == "Ефрем Каранфилов":
            edge = e
    if edge is None: return
    i = edge["i"]
    p0, p1 = ring[i], ring[(i + 1) % len(ring)]
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
    nx, ny = uy, -ux                                     # outward normal of a CCW ring
    if _hsg().contains(Point(p0[0] + nx * 3, p0[1] + ny * 3)):   # normal points into the building? flip
        nx, ny = -nx, -ny
    for k in range(1, 12):                               # bins and a bench near the facade
        t = k / 12.0
        x, y = p0[0] + ux * L * t + nx * 2.6, p0[1] + uy * L * t + ny * 2.6
        if not free(x, y, .8): continue
        z = _surf_z(cell, x, y)
        if k in (3, 8):
            yield "furniture/bin_steel", x, y, z, math.degrees(math.atan2(ny, nx)), 1.0
        elif k == 6:
            yield "furniture/bench", x, y, z, math.degrees(math.atan2(ny, nx)), 1.0
    for k in range(0, 13):                               # bollards where the apron meets the road
        t = k / 12.0
        x, y = p0[0] + ux * L * t + nx * 7.6, p0[1] + uy * L * t + ny * 7.6
        if not free(x, y, .6): continue
        yield "furniture/bollard", x, y, _surf_z(cell, x, y), 0.0, 1.0