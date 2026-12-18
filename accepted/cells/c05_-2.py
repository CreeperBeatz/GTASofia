"""c05_-2 - south part: 1995-2010 blocks on Papakochev / Hristova, an old village
by the forested hill in the SW, and a fenced construction plot in the west.

Hand details that complement the automatic prop placement:
  * a gravel footpath from the meadow and the village into the wood,
  * clotheslines in the old houses' yards,
  * the construction plot: site fence with an opening where the road joins,
    gravel heap, concrete pipe stack and a site cabin.
Sizes in metres, colours muted; nothing invented on the facades.
"""
import math
import shapely
from ks import D, ground, rng, surfaces
from ks import roads as R

YARD_OK = ("yard", "grass", "bare")
LINE_H = 2.2
LINE_HALF = 3.6
CLOTH = ("#a5484a", "#4a6d8c", "#c2b060", "#7d8a6a", "#d8d3c8", "#96607d")
FOOTPATH = [(-720.5, -1960.5), (-726.0, -1957.0), (-732.0, -1951.0), (-739.0, -1948.5),
            (-746.0, -1951.0), (-751.0, -1954.0)]          # meadow -> village -> wood
SPUR = [(-724.5, -1958.0), (-722.5, -1962.5), (-720.8, -1965.0)]   # spur to the 1915 house
PLOT = [(-781.6, -1864.0), (-746.0, -1883.5), (-736.2, -1866.8), (-771.3, -1847.2)]
PLOT_ANG = math.degrees(math.atan2(-1883.5 + 1864.0, -746.0 + 781.6))     # along the SW edge


def _cls(sf, x, y):
    p = shapely.Point(x, y)
    for k, g in sf.items():
        if g.contains(p):
            return k
    return None


def _line(m, x, y, tx, ty, h, r):
    gz = ground(x, y)
    for s in (-1, 1):
        px, py = x + tx * h * s, y + ty * h * s
        pz = ground(px, py)
        m.tube("metal_dark", [(px, py, pz - 0.05), (px, py, pz + LINE_H)], 0.04, 6, color="#63686b")
    for dz in (LINE_H, LINE_H - 0.32):
        m.tube("metal", [(x - tx * h, y - ty * h, gz + dz), (x + tx * h, y + ty * h, gz + dz)], 0.009, 4, color="#77797a")
    for u in r.sample([-h * 0.55, -h * 0.15, h * 0.3, h * 0.6], r.randint(2, 3)):
        cx, cy = x + tx * u, y + ty * u
        c = CLOTH[r.randrange(len(CLOTH))]
        w, hh = 0.36, 0.9
        m.quad("fabric", (cx - tx * w, cy - ty * w, gz + LINE_H - 0.02), (cx + tx * w, cy + ty * w, gz + LINE_H - 0.02),
               (cx + tx * w, cy + ty * w, gz + LINE_H - 0.02 - hh), (cx - tx * w, cy - ty * w, gz + LINE_H - 0.02 - hh), color=c)


def _laundry(cell, m, want):
    """Clotheslines in the yards of the old village houses."""
    sf = surfaces(cell)
    made = 0
    for b in D.in_cell("buildings", cell):
        if made >= want:
            break
        if (b.get("year_est") or 0) > 1985 and b.get("kind") != "house":
            continue
        r = rng(b["id"], "laundry")
        if r.random() > 0.5:
            continue
        ring = b["ring"]
        done = False
        for e in b["edges"]:
            if made >= want or done:
                break
            p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            if L < 6:
                continue
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            nx, ny = e["normal"]
            tx, ty = -ny, nx
            for off in (4.5, 6.5, 8.5):
                x, y = mx + nx * off, my + ny * off
                if _cls(sf, x, y) not in YARD_OK or R.in_lane(x, y, 0.4):
                    continue
                if any(_cls(sf, x + tx * LINE_HALF * s, y + ty * LINE_HALF * s) not in YARD_OK
                       or R.in_lane(x + tx * LINE_HALF * s, y + ty * LINE_HALF * s, 0.4) for s in (-1, 1)):
                    continue
                _line(m, x, y, tx, ty, LINE_HALF, r)
                made += 1
                done = True
                break


def _footpath(m):
    z = lambda xs, ys: ground(xs, ys) + 0.09
    m.ribbon("gravel", FOOTPATH, 1.7, z, color="#ddd6c6")
    m.ribbon("gravel", SPUR, 1.1, z, color="#ddd6c6")


def _plot(m):
    """Site fence around the construction plot, opening where a road joins it."""
    sf = surfaces("c05_-2")
    ring = [shapely.Point(x, y) for x, y in PLOT]
    posts = []
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = p.distance(q)
        n = max(1, int(L / 2.6))
        for t in [j / n for j in range(n)]:
            x, y = p.x + (q.x - p.x) * t, p.y + (q.y - p.y) * t
            if _cls(sf, x, y) in ("carriageway", "pavement", "path_paved", "building") or R.in_lane(x, y, 0.3):
                posts.append(None)
            else:
                posts.append((x, y))
    r = rng("c05_-2", "plot")
    for i, p in enumerate(posts):
        if p is None:
            continue
        gz = ground(p[0], p[1])
        m.box("metal_dark", (p[0], p[1], gz + 0.95), (0.12, 0.12, 1.9), 0, color="#87898b")
        q = posts[(i + 1) % len(posts)]
        if q is None or math.hypot(q[0] - p[0], q[1] - p[1]) > 3.6:
            continue
        gz2 = ground(q[0], q[1])
        col = "#9aa0a4" if r.random() < 0.5 else "#82888c"
        m.quad("metal", (p[0], p[1], gz + 0.12), (q[0], q[1], gz2 + 0.12),
               (q[0], q[1], gz2 + 1.78), (p[0], p[1], gz + 1.78), color=col)
    # gravel heap, pipe stack, site cabin inside the plot
    gz = ground(-757.0, -1872.0)
    m.revolve("gravel", [(0, 0), (2.8, 0), (2.3, 0.8), (1.0, 1.4), (0, 1.5)], (-757.0, -1872.0, gz), 12, color="#d6d0c2")
    ca, sa = math.cos(math.radians(PLOT_ANG)), math.sin(math.radians(PLOT_ANG))
    gz = ground(-750.0, -1868.0)
    for dx, dz in ((-0.62, 0.32), (0.0, 0.32), (0.62, 0.32), (-0.31, 0.86), (0.31, 0.86)):
        px, py = -750.0 - sa * dx, -1868.0 + ca * dx      # across the pipe axis
        m.tube("concrete", [(px - ca * 1.7, py - sa * 1.7, gz + dz), (px + ca * 1.7, py + sa * 1.7, gz + dz)],
               0.3, 10, color="#c4c1b8")
    cx, cy = -752.0, -1874.5                            # site cabin, SE corner of the plot
    ca2, sa2 = math.cos(math.radians(PLOT_ANG)), math.sin(math.radians(PLOT_ANG))
    px_, py_ = math.cos(math.radians(PLOT_ANG + 90)), math.sin(math.radians(PLOT_ANG + 90))
    gz = ground(cx, cy)
    m.box("metal", (cx, cy, gz + 1.3), (3.0, 2.4, 2.6), PLOT_ANG, color="#7f888c")
    ox, oy = cx + px_ * 1.24, cy + py_ * 1.24           # door on the long side, 4 cm proud
    m.quad("flat", (ox - ca2 * 0.4, oy - sa2 * 0.4, gz + 0.1), (ox - ca2 * 0.4, oy - sa2 * 0.4, gz + 2.0),
           (ox + ca2 * 0.4, oy + sa2 * 0.4, gz + 2.0), (ox + ca2 * 0.4, oy + sa2 * 0.4, gz + 0.1), color="#4a5256")


def build(cell, m, lod):
    if lod > 1:
        return
    if lod == 0:
        _footpath(m)
        _laundry(cell, m, 4)
        _plot(m)
    else:
        _footpath(m)


def place(cell):
    # bench at the footpath entrance in the meadow, looking along the path
    x, y = -722.5, -1959.5
    yield "furniture/bench", x, y, ground(x, y) + 0.06, 141.0, 1.0