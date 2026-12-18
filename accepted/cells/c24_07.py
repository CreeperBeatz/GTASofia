"""Cell c24_07 — the hillside park above Резиденция Лозенец (Borisova gradina slope).

Steep terrain (z −14 … +6), 180 trees, sett service roads, stone steps and
gravel footways. The ground module already draws the paths; this adds what
people leave behind: worn dirt at the feet of steps and where paths meet,
a couple of benches with a view, picnic tables in the clearings.
"""
import math
import shapely
from shapely.geometry import Point
from ks import Mesh, Wall, Opening, D, ground, rng, surfaces, cell_box
from ks import roads as R


def _open(S, x, y, margin=1.2, B=None):
    if R.in_lane(x, y, margin):
        return False
    if B is None:
        bx = cell_box("c24_07").buffer(15)
        B = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(bx)]) or shapely.Point(1e7, 1e7)
    if B.buffer(-.3).contains(Point(x, y)):
        return False
    return True


def _patch(m, x, y, r, dz=.08):
    """A worn bare-earth patch, draped on the hillside, kept inside the cell."""
    e = shapely.Point(x, y).buffer(r, resolution=8).intersection(cell_box("c24_07").buffer(1.5))
    if e.is_empty:
        return
    m.drape("soil", e, dz=dz, step=2.0)


def _steps_roads(cell):
    """Footway / steps roads that cross this cell, as (kind, pts)."""
    out = []
    for rd in D.roads:
        if rd.get("cell") != cell:
            continue
        if rd["kind"] in ("steps", "footway"):
            out.append((rd["kind"], rd["pts"]))
    return out


def build(cell, m, lod):
    if lod > 0:
        return                                     # park detail is only worth it up close
    S = surfaces(cell)
    bx = cell_box("c24_07").buffer(15)
    B = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(bx)]) or shapely.Point(1e7, 1e7)
    r = rng(cell, "details")

    # ---- worn earth where steps end and where footways cross
    for kind, pts in _steps_roads(cell):
        for i, (px, py) in enumerate((pts[0][:2], pts[-1][:2])):
            other = pts[1][:2] if i == 0 else pts[-2][:2]
            dx, dy = px - other[0], py - other[1]
            n = math.hypot(dx, dy) or 1.0
            # a little beyond the end of the steps, where people step off
            x, y = px + dx / n * 1.6, py + dy / n * 1.6
            _patch(m, x, y, r.uniform(1.1, 1.9))

    # ---- worn spots along the long gravel walks (people cut corners)
    for kind, pts in _steps_roads(cell):
        if kind != "footway" or len(pts) < 6:
            continue
        line = shapely.LineString([p[:2] for p in pts])
        L = line.length
        for s in [L * f for f in (.18, .42, .63, .85)]:
            if r.random() < .7:
                q = line.interpolate(s)
                q = shapely.Point(q.x + r.uniform(-1.2, 1.2), q.y + r.uniform(-1.2, 1.2))
                _patch(m, q.x, q.y, r.uniform(.9, 1.6))

    # ---- a low dry-stone wall remnant along one path edge (the old park terrace)
    # two short walls of stacked stone beside a steps run
    for kind, pts in _steps_roads(cell):
        if kind != "steps" or len(pts) < 2:
            continue
        (x0, y0), (x1, y1) = pts[0][:2], pts[1][:2]
        dx, dy = x1 - x0, y1 - y0
        n = math.hypot(dx, dy)
        if n < 2 or n > 30:
            continue
        nx, ny = -dy / n, dx / n
        if ny < 0:
            nx, ny = -nx, -ny                      # keep the wall on the uphill side
        for side in (1, -1):
            if r.random() < .6:
                continue
            wx, wy = x0 + nx * 1.6 * side, y0 + ny * 1.6 * side
            # the wall is long: every point along it must be free
            along = [(-.45, 0), (0, 0), (.45, 0)]
            if not all(_open(S, wx + dx * u + nx * .2 * side, wy + dy * u + ny * .2 * side, 1.5, B) for u, _ in along):
                continue
            z = ground(wx, wy)
            m.box("stone", (wx + dx / 2, wy + dy / 2, z + .35), (n * .9, .45, .7), rot=math.degrees(math.atan2(dy, dx)))


def place(cell):
    """Benches at the steps landings and along Милин камък; picnic tables in clearings."""
    S = surfaces(cell)
    r = rng(cell, "place")
    out = []

    def ok(x, y, margin=1.0):
        return _open(S, x, y, margin)

    # benches: beside the lower landing of every second steps run, looking downhill
    steps = [(pts) for kind, pts in _steps_roads(cell) if kind == "steps"]
    for i, pts in enumerate(steps):
        if i % 2:
            continue
        (x0, y0), (x1, y1) = pts[0][:2], pts[-1][:2]
        # stand 2.5 m beyond the lower end, on the side away from the steps
        for (a, b) in ((x0, y0), (x1, y1)):
            other = (x1, y1) if (a, b) == (x0, y0) else (x0, y0)
            dx, dy = a - other[0], b - other[1]
            n = math.hypot(dx, dy) or 1.0
            x, y = a + dx / n * 2.6, b + dy / n * 2.6
            if not ok(x, y, 1.0):
                continue
            g = S.get("grass")
            rot = math.degrees(math.atan2(-dy, -dx))    # face back up the steps
            out.append(("furniture/bench_iron" if r.random() < .5 else "furniture/bench",
                        x, y, ground(x, y), rot + r.uniform(-8, 8), .92 + .16 * r.random()))

    # picnic tables where the service road opens into a clearing
    for x, y in [(3120, -60), (3098, -95), (3135, -140)]:
        if ok(x, y, 3.0):
            out.append(("furniture/picnic_table", x, y, ground(x, y), r.uniform(0, 180), 1.0))
            for dx in (-1.6, 1.6):
                bx, by = x + dx, y
                if ok(bx, by, 1.0):
                    out.append(("furniture/bench_flat", bx, by, ground(bx, by), 0.0 if dx < 0 else 180.0, 1.0))

    # benches along the long gravel walk: quarter and three-quarter points, off to the side
    walks = sorted([shapely.LineString([p[:2] for p in pts]) for kind, pts in _steps_roads(cell)
                    if kind == "footway"], key=lambda g: -g.length)
    for g in walks[:2]:
        for f, side in ((.25, 1), (.6, -1)):
            q = g.interpolate(g.length * f)
            t = g.interpolate(min(g.length * f + .5, g.length))
            ux, uy = t.x - q.x, t.y - q.y
            ln = math.hypot(ux, uy) or 1.0
            x, y = q.x - uy / ln * 2.2 * side, q.y + ux / ln * 2.2 * side
            if not ok(x, y, 1.0):
                continue
            rot = math.degrees(math.atan2(uy, ux)) - 90.0 * side
            out.append(("furniture/bench_iron" if r.random() < .4 else "furniture/bench",
                        x, y, ground(x, y), rot + r.uniform(-8, 8), .92 + .16 * r.random()))

    # a stone bin near the main entrance of the park
    for x, y in [(3148, -30), (3155, -100)]:
        if ok(x, y, 1.0):
            out.append(("furniture/bin_stone", x, y, ground(x, y), r.uniform(0, 360), 1.0))
    return out