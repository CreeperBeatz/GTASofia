"""c05_-1 - caspated quarter of 1995-2011 apartment blocks on winding streets.

Hand details that complement the automatic prop placement:
  * paved entrance paths from every street-facing facade to the pavement,
  * clotheslines in the front yards between the blocks,
  * the EV charging point mapped at the service building on the corner
    of Bogomil Rainov / Ivan Susanin (w313252095),
  * the raised barrier of the parking driveway by the service road.
Nothing here invents shops or brands; sizes in metres, colours muted.
"""
import math
import shapely
from ks import D, ground, rng, surfaces
from ks import roads as R

PAVE_DZ = 0.13                 # paving above terrain, same as ground/paths
YARD_OK = ("yard", "grass", "bare")
PATH_W = 1.5                   # width of an entrance path
LINE_H = 2.25                  # clothesline wire height
LINE_HALF = 4.6                # half length of a clothesline
CLOTH = ("#a5484a", "#4a6d8c", "#c2b060", "#7d8a6a", "#d8d3c8", "#96607d")
EV_ANG = math.degrees(math.atan2(-0.36, 0.93))       # facade normal at the charger
BARRIERS = ((-658.0, -1688.8), (-663.0, -1692.3))    # posts of the two driveways, east ends


def _cls(sf, x, y):
    p = shapely.Point(x, y)
    for k, g in sf.items():
        if g.contains(p):
            return k
    return None


def _paths(cell, m, step):
    """One paved strip from each street-facing facade out to the pavement."""
    sf = surfaces(cell)
    keep = shapely.union_all([sf[k] for k in YARD_OK if sf.get(k) is not None and not sf[k].is_empty])
    for b in D.in_cell("buildings", cell):
        ring = b["ring"]
        for e in b["edges"]:
            if not e.get("road") or e["party"] > 0.5:
                continue
            rd = e.get("road_dist") or 0.0
            if rd < 4.0 or rd > 24.0:
                continue
            p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            nx, ny = e["normal"]
            tx, ty = -ny, nx
            w = PATH_W / 2
            L = min(rd - 1.0, 20.0)
            a = (mx - nx * 0.3, my - ny * 0.3)
            c = (mx + nx * L, my + ny * L)
            poly = shapely.Polygon([(a[0] - tx * w, a[1] - ty * w), (c[0] - tx * w, c[1] - ty * w),
                                    (c[0] + tx * w, c[1] + ty * w), (a[0] + tx * w, a[1] + ty * w)])
            g = poly.intersection(keep)
            if g.is_empty or g.area < 3:
                continue
            m.drape("paving", g, PAVE_DZ, step, color="#b6b2aa")


def _line(m, x, y, tx, ty, h, r):
    """A clothesline: two steel posts, two wires, a few hanging cloths."""
    gz = ground(x, y)
    for s in (-1, 1):
        px, py = x + tx * h * s, y + ty * h * s
        pz = ground(px, py)
        m.tube("metal_dark", [(px, py, pz - 0.05), (px, py, pz + LINE_H)], 0.045, 6, color="#63686b")
    for dz in (LINE_H, LINE_H - 0.35):
        m.tube("metal", [(x - tx * h, y - ty * h, gz + dz), (x + tx * h, y + ty * h, gz + dz)], 0.009, 4, color="#77797a")
    for u in r.sample([-h * 0.6, -h * 0.2, h * 0.25, h * 0.65], r.randint(2, 4)):
        cx, cy = x + tx * u, y + ty * u
        c = CLOTH[r.randrange(len(CLOTH))]
        w, hh = 0.38, 0.95
        m.quad("fabric", (cx - tx * w, cy - ty * w, gz + LINE_H - 0.02), (cx + tx * w, cy + ty * w, gz + LINE_H - 0.02),
               (cx + tx * w, cy + ty * w, gz + LINE_H - 0.02 - hh), (cx - tx * w, cy - ty * w, gz + LINE_H - 0.02 - hh), color=c)


def _laundry(cell, m, want):
    """Clotheslines in the front yards, scanned outwards from each facade."""
    sf = surfaces(cell)
    made = 0
    for b in D.in_cell("buildings", cell):
        if made >= want:
            break
        r = rng(b["id"], "laundry")
        if r.random() > 0.35:
            continue
        ring = b["ring"]
        done = False
        for e in b["edges"]:
            if made >= want or done:
                break
            if not e.get("road") or e["party"] > 0.5:
                continue
            p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
            if math.hypot(q[0] - p[0], q[1] - p[1]) < 9:
                continue
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            nx, ny = e["normal"]
            tx, ty = -ny, nx
            for off in (6.0, 8.0, 10.0, 12.5):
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


def _charger(m):
    """EV charging point at the service building w313252095, corner Rainov / Susanin."""
    ex, ey = -735.42, -1736.06                    # point on the facade, 12 m along edge 1
    nx, ny = 0.93, -0.36
    tx, ty = -ny, nx
    cx, cy = ex + nx * 0.8, ey + ny * 0.8         # cabinet centre
    gz = ground(cx, cy)
    # concrete pad
    pad = shapely.Polygon([(ex + nx * 0.1 - tx * 1.6, ey + ny * 0.1 - ty * 1.6),
                           (ex + nx * 1.9 - tx * 1.6, ey + ny * 1.9 - ty * 1.6),
                           (ex + nx * 1.9 + tx * 1.6, ey + ny * 1.9 + ty * 1.6),
                           (ex + nx * 0.1 + tx * 1.6, ey + ny * 0.1 + ty * 1.6)])
    m.drape("concrete", pad, 0.10, 2, color="#c9c6bd")
    m.box("metal", (cx, cy, gz + 0.10 + 0.675), (0.45, 0.85, 1.35), EV_ANG, color="#8d9496")
    fx, fy = cx + nx * 0.235, cy + ny * 0.235     # front face
    m.quad("flat", (fx - tx * 0.26, fy - ty * 0.26, gz + 0.55), (fx + tx * 0.26, fy + ty * 0.26, gz + 0.55),
           (fx + tx * 0.26, fy + ty * 0.26, gz + 1.15), (fx - tx * 0.26, fy - ty * 0.26, gz + 1.15), color="#232a2d")
    m.quad("flat", (fx - tx * 0.13, fy - ty * 0.13, gz + 1.22), (fx + tx * 0.13, fy + ty * 0.13, gz + 1.22),
           (fx + tx * 0.13, fy + ty * 0.13, gz + 1.48), (fx - tx * 0.13, fy - ty * 0.13, gz + 1.48), color="#2b57a5")
    m.tube("rubber", [(fx + tx * 0.16, fy + ty * 0.16, gz + 1.05), (fx + tx * 0.34, fy + ty * 0.34, gz + 0.55),
                      (fx + tx * 0.12, fy + ty * 0.12, gz + 0.34)], 0.022, 6, color="#33363a")
    for s in (-1, 1):                             # two bollards protect the unit
        bx, by = ex + nx * 1.5 + tx * 1.15 * s, ey + ny * 1.5 + ty * 1.15 * s
        bz = ground(bx, by)
        m.box("concrete", (bx, by, bz + 0.4), (0.16, 0.16, 0.8), 0, color="#b9b6ad")


def _barriers(m):
    """Raised barrier arm at each parking driveway on the service road."""
    for x, y in BARRIERS:
        gz = ground(x, y)
        best = None
        for r in R.drivable():
            ln = R.line(r)
            d = ln.distance(shapely.Point(x, y))
            if best is None or d < best[0]:
                best = (d, ln)
        p = best[1].interpolate(best[1].project(shapely.Point(x, y)))
        ax, ay = x - p.x, y - p.y
        la = math.hypot(ax, ay) or 1.0
        ax, ay = ax / la, ay / la
        rot = math.degrees(math.atan2(ay, ax))
        m.box("metal_dark", (x, y, gz + 0.5), (0.3, 0.3, 1.0), rot, color="#7d8286")
        m.tube("metal", [(x - ax * 0.4, y - ay * 0.4, gz + 0.98), (x + ax * 0.45, y + ay * 0.45, gz + 0.98),
                         (x + ax * 0.75, y + ay * 0.75, gz + 4.0)], 0.05, 6, color="#b8433a")


def build(cell, m, lod):
    if lod > 1:
        return
    step = 2 if lod == 0 else 4
    _paths(cell, m, step)
    if lod == 0:
        _laundry(cell, m, 6)
        _charger(m)
        _barriers(m)


def place(cell):
    # one bench in the yard by the Rainov / Susanin junction, facing the road
    x, y = -716.5, -1742.5
    yield "furniture/bench", x, y, ground(x, y) + 0.06, 90.0, 1.0