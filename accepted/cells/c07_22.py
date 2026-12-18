"""c07_22 - Lidl on bulevart Stamboliyski, blk 39-41, the 11-floor tower, car repair and
vehicle-inspection sheds on the service road.

Adds what the map has no points for: bins and benches at the staircase entrances, a waste
corner by each block, a row of bollards protecting the Lidl entrance, bins at the small
shops, and a bin by the bus stop.
"""
import math
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06, "flowerbed": .06,
       "playground": .06, "parking": .0, "carriageway": .0, "tram_bed": .0, "bare": .02, "industrial": .0}

LIDL = "w167325037"
SHOPS = ("w167324345", "w409152189", "w403393298", "m1969922852")


def _dz_at(sf, x, y):
    for k, dz in _DZ.items():
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)):
            return dz
    return .06


def _ents(cell):
    """(x, y, nx, ny, tx, ty, bid): the real doors; where the map records none (common
    here), two points on the road-facing wall of every block and the school stand in."""
    out = []
    for b in D.buildings:
        if b.cell != cell:
            continue
        ring = list(b.ring)
        got = []
        for e in b.get("entrances") or []:
            i = e["edge"]
            p, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            if L < .5:
                continue
            t = min(max(e.get("at", 0), 0), L) / L
            x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            nx, ny = b["edges"][i]["normal"]
            tx, ty = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            got.append((x, y, nx, ny, tx, ty, b.id, True))
        if got or b.kind not in ("apartments", "school"):
            out.extend(got)
            continue
        e = max([e for e in b["edges"] if "road" in e and e["len"] > 12] or b["edges"], key=lambda e: e["len"])
        i = e["i"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        nx, ny = e["normal"]
        tx, ty = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        for f in (.35, .65):
            out.append((p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f, nx, ny, tx, ty, b.id, False))
    return out


def _long_edge(b):
    e = max(b["edges"], key=lambda e: e["len"])
    ring = list(b.ring)
    i = e["i"]
    p, q = ring[i], ring[(i + 1) % len(ring)]
    return p, q, e["normal"]


def place(cell):
    box = cell_box(cell)
    sf = surfaces(cell)
    polys = {b.id: Polygon(b.ring) for b in D.buildings if b.cell == cell}
    by = {b.id: b for b in D.buildings if b.cell == cell}
    r = rng(cell, "furniture")

    def ok(x, y, gap=.5):
        """(x, y) if a prop may stand there (pushed out of a traffic lane), else None"""
        if not box.contains(Point(x, y)):
            return None
        if R.in_lane(x, y, .25):
            q = R.push_out(x, y, .6)
            if q is None:
                return None
            x, y = q
        for q in polys.values():
            if q.buffer(gap).contains(Point(x, y)):
                return None
        return x, y

    # ---- benches and bins beside every staircase entrance
    for n, (x, y, nx, ny, tx, ty, bid, real) in enumerate(_ents(cell)):
        rot = math.degrees(math.atan2(ny, nx))
        for s in ((1, -1) if real else (1,)):
            bx, by_ = x + tx * 2.6 * s + nx * 1.1, y + ty * 2.6 * s + ny * 1.1
            k = ok(bx, by_, .3)
            if k and r.random() < .55:
                bx, by_ = k
                yield "furniture/bench_iron", bx, by_, ground(bx, by_) + _dz_at(sf, bx, by_), rot + r.uniform(-5, 5), r.uniform(.94, 1.05)
        wx, wy = x + nx * .9 + tx * 1.6, y + ny * .9 + ty * 1.6
        k = ok(wx, wy, .2)
        if k:
            wx, wy = k
            yield "furniture/bin_steel", wx, wy, ground(wx, wy) + _dz_at(sf, wx, wy), rot, 1.0

    # ---- a waste corner beside each apartment block
    for b in D.buildings:
        if b.cell != cell or b.kind != "apartments":
            continue
        p, q, (nx, ny) = _long_edge(b)
        cx, cy = (p[0] + q[0]) / 2 + nx * 3.2, (p[1] + q[1]) / 2 + ny * 3.2
        k = ok(cx, cy, .5)
        if not k:
            continue
        cx, cy = k
        rot = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        yield "furniture/container", cx, cy, ground(cx, cy) + _dz_at(sf, cx, cy), rot, 1.0
        gx, gy = cx + ny * 1.6, cy - nx * 1.6
        k = ok(gx, gy, .3)
        if k:
            gx, gy = k
            yield "furniture/container_green", gx, gy, ground(gx, gy) + _dz_at(sf, gx, gy), rot, 1.0

    # ---- bollards across the Lidl forecourt so cars do not climb the pavement
    b = by.get(LIDL)
    if b is not None:
        p, q, (nx, ny) = _long_edge(b)
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        tx, ty = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        n = max(2, min(14, int(L // 3.0)))
        for i in range(n + 1):
            s = .12 + .76 * i / n
            bx, by_ = p[0] + (q[0] - p[0]) * s + nx * 1.2, p[1] + (q[1] - p[1]) * s + ny * 1.2
            k = ok(bx, by_, .2)
            if k:
                bx, by_ = k
                yield "furniture/bollard", bx, by_, ground(bx, by_) + _dz_at(sf, bx, by_), 0.0, 1.0

    # ---- one bin at each small shop, by its front door side
    for sid in SHOPS:
        b = by.get(sid)
        if b is None:
            continue
        p, q, (nx, ny) = _long_edge(b)
        wx, wy = (p[0] + q[0]) / 2 + nx * 1.1, (p[1] + q[1]) / 2 + ny * 1.1
        k = ok(wx, wy, .2)
        if k:
            wx, wy = k
            yield "furniture/bin_steel", wx, wy, ground(wx, wy) + _dz_at(sf, wx, wy), math.degrees(math.atan2(ny, nx)), 1.0

    # ---- a bin beside the bus stop
    for pt in D.points.get("bus_stop", []):
        if pt.get("cell") != cell:
            continue
        bx, by_ = pt["x"] + 1.5, pt["y"]
        k = ok(bx, by_, .2)
        if k:
            bx, by_ = k
            yield "furniture/bin_steel", bx, by_, ground(bx, by_) + _dz_at(sf, bx, by_), 0.0, 1.0

    # ---- a small play set on the playground: the map records the point but no area,
    #      and the furniture module only furnishes areas
    for pt in D.points.get("playground", []):
        if pt.get("cell") != cell:
            continue
        px, py = pt["x"], pt["y"]
        r0 = rng(px, py, "playset")
        ang = r0.uniform(0, 360)
        for nm, dx, dy in (("swing", -2.4, .6), ("slide", 1.9, -1.1), ("spring_rider", .4, 2.6)):
            k = ok(px + dx, py + dy, .5)
            if k:
                x, y = k
                yield "furniture/" + nm, x, y, ground(x, y) + .06, ang, .88


def build(cell, m, lod):
    """concrete apron under each entrance door (only where it does not open onto a pavement)"""
    sf = surfaces(cell)
    box = cell_box(cell).buffer(-1.4)
    for x, y, nx, ny, tx, ty, bid, real in _ents(cell):
        if not real:
            continue
        ax, ay = x + nx * .8, y + ny * .8
        if not box.contains(Point(ax, ay)):
            continue                                   # the block crosses the cell border
        if _dz_at(sf, ax, ay) in (.0, .13):
            continue
        g = ground(ax, ay)
        rot = math.degrees(math.atan2(ty, tx))
        m.box("concrete", (ax, ay, g + .10), (2.4, 1.5, .12), rot=rot, color="#b6b1a3")