"""c06_22 - blk 24-27 row, the park "Лебеда", kindergartens, blk 42 panel, playground.

The data-driven props (trees, lamps, playground, bus shelter) place themselves; this file
adds what the map has no points for: benches and bins at the staircase entrances, a waste
corner beside each block, a few benches along the park paths, bike racks at the
kindergartens, and a concrete apron under every entrance door.
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06, "flowerbed": .06,
       "playground": .06, "parking": .0, "carriageway": .0, "tram_bed": .0, "bare": .02, "industrial": .0}


def _dz_at(sf, x, y):
    for k, dz in _DZ.items():
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)):
            return dz
    return .06


def _ents(cell):
    """(x, y, nx, ny, tx, ty, bid): the real staircase doors; where the map records none
    (common here), two points on the road-facing wall of every block and the school stand
    in for the doors the data forgot."""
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


def _poly_of(bid):
    b = D.by_id[bid]
    return Polygon(b.ring)


def place(cell):
    box = cell_box(cell)
    sf = surfaces(cell)
    polys = {b.id: _poly_of(b.id) for b in D.buildings if b.cell == cell}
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
            bx, by = x + tx * 2.6 * s + nx * 1.1, y + ty * 2.6 * s + ny * 1.1
            k = ok(bx, by, .3)
            if k and r.random() < .55:
                bx, by = k
                yield "furniture/bench_iron", bx, by, ground(bx, by) + _dz_at(sf, bx, by), rot + r.uniform(-5, 5), r.uniform(.94, 1.05)
        wx, wy = x + nx * .9 + tx * 1.6, y + ny * .9 + ty * 1.6
        k = ok(wx, wy, .2)
        if k:
            wx, wy = k
            yield "furniture/bin_steel", wx, wy, ground(wx, wy) + _dz_at(sf, wx, wy), rot, 1.0

    # ---- a waste corner (one grey container + one green bell) beside each block, on the yard side
    for b in D.buildings:
        if b.cell != cell or b.kind != "apartments":
            continue
        e = max(b["edges"], key=lambda e: e["len"])
        ring = list(b.ring)
        i = e["i"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        t = .5
        nx, ny = e["normal"]
        cx, cy = p[0] + (q[0] - p[0]) * t + nx * 3.2, p[1] + (q[1] - p[1]) * t + ny * 3.2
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

    # ---- benches on the park paths, facing along them
    n = 0
    for cls in ("path_paved", "path_unpaved"):
        g = sf.get(cls)
        if g is None:
            continue
        geoms = g.geoms if hasattr(g, "geoms") else [g]
        for q in sorted(geoms, key=lambda q: -q.area):
            if q.area < 80 or n >= 6:
                continue
            line = q.exterior
            for f in (.22, .58):
                if n >= 6:
                    break
                pt = line.interpolate(f, normalized=True)
                c = q.representative_point()
                bx, by = pt.x + (c.x - pt.x) * .06, pt.y + (c.y - pt.y) * .06
                k = ok(bx, by, .3)
                if not k:
                    continue
                bx, by = k
                rot = math.degrees(math.atan2(pt.y - by, pt.x - bx))
                yield "furniture/bench_iron", bx, by, ground(bx, by) + _dz_at(sf, bx, by), rot, 1.0
                n += 1

    # ---- bike racks at the two kindergartens, by their longest wall
    for b in D.buildings:
        if b.cell != cell or b.kind != "kindergarten":
            continue
        e = max(b["edges"], key=lambda e: e["len"])
        ring = list(b.ring)
        i = e["i"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        nx, ny = e["normal"]
        bx, by = (p[0] + q[0]) / 2 + nx * 1.6, (p[1] + q[1]) / 2 + ny * 1.6
        k = ok(bx, by, .3)
        if not k:
            continue
        bx, by = k
        rot = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        yield "furniture/bike_rack", bx, by, ground(bx, by) + _dz_at(sf, bx, by), rot, 1.0

    # ---- a small play set on each playground: the map records the point but no area,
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
    """concrete apron under each entrance door (only where the door does not open onto a pavement)"""
    sf = surfaces(cell)
    box = cell_box(cell).buffer(-1.4)
    for x, y, nx, ny, tx, ty, bid, real in _ents(cell):
        if not real:
            continue
        ax, ay = x + nx * .8, y + ny * .8
        if not box.contains(Point(ax, ay)):
            continue                                   # the block crosses the cell border
        if _dz_at(sf, ax, ay) in (.0, .13):
            continue                                   # on the carriageway or under the pavement
        g = ground(ax, ay)
        rot = math.degrees(math.atan2(ty, tx))
        m.box("concrete", (ax, ay, g + .10), (2.4, 1.5, .12), rot=rot, color="#b6b1a3")