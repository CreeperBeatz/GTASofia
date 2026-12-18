"""c08_35 - old village wedge between Khan Kubrat and the Antarctica street net.
The generic modules give houses, garages, warehouses, roads and the detected trees.
This file adds what only a person who lives here knows:
  * worn dirt paths from the kerb to every front gate (nobody walks on the new paving),
  * small fenced vegetable gardens with fruit trees, clothes lines and sandboxes,
  * a bench under the big trees by the streets,
  * bins, bags and a picnic table by the warehouse yards.
Heights come from ground(x, y); nothing stands in a traffic lane or inside a building."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c08_35"
X0, Y0, X1, Y1 = -199.0, 5401.0, -1.0, 5599.0      # stay inside the cell box


def _polys():
    out = []
    for b in D.buildings:
        if b["cell"] == CELL and b.get("ring"):
            out.append((b["id"], Polygon(b["ring"]).buffer(-0.3)))
    return out


def _roads():
    """(line, width, kind) of every drivable way that belongs to or crosses this cell."""
    out = []
    for c in D.cells:
        for r in D.in_cell("roads", c):
            if r["kind"] in ("footway", "steps", "cycleway", "path", "pedestrian") or len(r["pts"]) < 2:
                continue
            ln = LineString(r["pts"])
            if ln.distance(Point((X0 + X1) / 2, (Y0 + Y1) / 2)) < 400:
                out.append((ln, r.get("width") or 6.0, r["kind"]))
    return out


def _free(sf, x, y, pad=.0):
    """True where nobody drives and no building stands: the spot may hold my things."""
    if not (X0 <= x <= X1 and Y0 <= y <= Y1):
        return False
    p = Point(x, y)
    for k in ("building", "carriageway", "tram_bed", "water", "cut"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, p):
            return False
    for k in ("pavement", "path_paved", "cycleway", "steps"):     # worn paths may touch, never stand on the new pavement
        g = sf.get(k)
        if g is not None and shapely.covers(g, p):
            return False
    if R.in_lane(x, y, .3):
        return False
    return True


def _tube(m, mat, pts, r, color=None, sides=5):
    m.tube(mat, pts, r, sides, color)


def _wire_fence(m, ring, z, r):
    """Low wire fence on thin metal posts: 4 rails, the bottom one sags a little."""
    pts = list(ring) + [ring[0]]
    acc = 0.0
    last = pts[0]
    for i in range(1, len(pts)):
        a, b = pts[i - 1], pts[i]
        d = math.dist(a, b)
        n = max(1, int(d / 2.2))
        for k in range(1, n + 1):
            x = a[0] + (b[0] - a[0]) * k / n
            y = a[1] + (b[1] - a[1]) * k / n
            _tube(m, "metal_dark", [(x, y, z), (x, y, z + 1.05 + r.uniform(-.05, .05))], .024, "#63605c", 4)
        acc += d
    for h, sag in ((1.0, 0.0), (.68, .015), (.33, .05)):
        line = []
        for i, (x, y) in enumerate(pts):
            line.append((x, y, z + h - sag * math.sin(math.pi * ((i % 7) / 7.0))))
        _tube(m, "metal", line, .012, "#7c7975", 4)


def _clothes_line(m, a, b, za, zb, r):
    """Two poles and one (slightly sagging) wire between them in a yard."""
    for (x, y, z) in (a, b):
        _tube(m, "metal", [(x, y, z), (x, y, z + 2.3)], .03, "#9a9c9e", 5)
        m.box("metal", (x, y, z + 2.32), (.1, .1, .05), color="#8b8d8f")
    n = 8
    pts = []
    for k in range(n + 1):
        t = k / n
        pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
                    za + (zb - za) * t + 2.25 - .22 * math.sin(math.pi * t) * r.uniform(.6, 1.2)))
    _tube(m, "rail", pts, .006, "#b9b6b0", 4)


def _dirt_path(m, a, b, r, w=1.1):
    """A worn strip of bare soil: quads following the ground, edges eaten away by steps."""
    ln = LineString([a, b])
    L = ln.length
    if L < 2:
        return
    n = max(2, int(L / 2.5))
    nx, ny = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
    prev = None
    soil = ["#8a7a64", "#8f7f68", "#847459", "#93826b"]
    for k in range(n + 1):
        t = k / n
        x = a[0] + (b[0] - a[0]) * t
        y = a[1] + (b[1] - a[1]) * t
        ww = w * .5 * r.uniform(.75, 1.15)
        z = ground(x, y) + .035
        p = ((x + nx * ww, y + ny * ww, z), (x - nx * ww, y - ny * ww, z))
        if prev:
            m.tri("soil", [prev[0], p[0], p[1]], color=soil[r.randrange(len(soil))])
            m.tri("soil", [prev[0], p[1], prev[1]], color=soil[r.randrange(len(soil))])
        prev = p


def _plot_ok(plot, sf):
    """A kitchen garden may only stand where no car drives: every metre of its edge
    and its whole inside must be free of road, building and pavement."""
    car = sf.get("carriageway")
    edge = plot.exterior
    n = max(8, int(edge.length / 1.5))
    for p in [edge.interpolate(t / n, normalized=True) for t in range(n + 1)]:
        if R.in_lane(p.x, p.y, .8) or (car and shapely.covers(car, p)):
            return False
        for k in ("building", "pavement", "path_paved"):
            g = sf.get(k)
            if g is not None and shapely.covers(g, p):
                return False
    x0, y0, x1, y1 = plot.bounds
    x, y = x0 + 1.2, y0 + 1.2
    while x < x1 - 1.0:
        yy = y0 + 1.2
        while yy < y1 - 1.0:
            if plot.contains(Point(x, yy)) and not _free(sf, x, yy):
                return False
            yy += 2.5
        x += 2.5
    return True


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    for k, g in sf.items():
        shapely.prepare(g)
    B = _polys()
    Rd = _roads()
    bpoly = shapely.MultiPolygon([p for _, p in B])
    r = rng(cell, "yard")

    houses = [b for b in D.buildings
              if b["cell"] == CELL and b["kind"] in ("house", "yes", "residential", "warehouse", "industrial")
              and (b["levels"] <= 2 and b["area"] < 200 or b["kind"] in ("warehouse", "industrial"))]

    # ---- worn paths from the kerb to the gate --------------------------------
    for b in houses:
        c = shapely.Point(b["centre"])
        poly = Polygon(b["ring"])
        near = min(Rd, key=lambda t: t[0].distance(c)) if Rd else None
        if near is None:
            continue
        ln, w, kind = near
        q = ln.interpolate(ln.project(c))
        d = math.dist((q.x, q.y), (c.x, c.y))
        if d < 2.5 or d > 30:
            continue
        ux, uy = (c.x - q.x) / d, (c.y - q.y) / d
        a = (q.x + ux * (w / 2 + .4), q.y + uy * (w / 2 + .4))
        seg = LineString([a, (c.x, c.y)])
        full = seg.length
        end_t = 1.0
        cut = seg.intersection(bpoly)
        if not cut.is_empty:
            gs = [g for g in getattr(cut, "geoms", [cut]) if g.geom_type in ("Point", "LineString")]
            if gs:
                d0 = min(seg.project(Point(g0.coords[0])) for g0 in gs)
                end_t = max(0.0, (d0 - .8) / max(1e-6, full))
        bb = (a[0] + (c.x - a[0]) * end_t, a[1] + (c.y - a[1]) * end_t)
        if math.dist(a, bb) < 3:
            continue
        # one gentle bend, never through a wall
        mid = ((a[0] + bb[0]) / 2 - uy * r.uniform(-1.2, 1.2), (a[1] + bb[1]) / 2 + ux * r.uniform(-1.2, 1.2))
        path = LineString([a, mid, bb])
        if path.intersects(bpoly):
            continue
        pts = [path.interpolate(t / 4, normalized=True) for t in range(1, 8)]
        if not all(_free(sf, p.x, p.y) or shapely.covers(sf.get("pavement", shapely.Polygon()), p) for p in pts):
            continue
        _dirt_path(m, a, mid, r, r.uniform(1.0, 1.6))
        _dirt_path(m, mid, bb, r, r.uniform(1.0, 1.6))

    # ---- fenced kitchen gardens beside some houses ---------------------------
    made = 0
    used = []                                                # plots already taken, so no two gardens share a fence
    for b in houses:
        if made >= 12 or r.random() > .55:
            continue
        poly = Polygon(b["ring"])
        cx, cy = b["centre"]
        best = None
        for ang in range(0, 360, 45):
            a = math.radians(ang + r.uniform(-12, 12))
            gx, gy = cx + math.cos(a) * 13, cy + math.sin(a) * 13
            if not (X0 + 8 <= gx <= X1 - 8 and Y0 + 8 <= gy <= Y1 - 8):
                continue
            plot = Polygon([(gx + sx * 5.5, gy + sy * 4.0) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            if plot.intersects(bpoly):
                continue
            if any(plot.intersects(p) for _, p in B):
                continue
            if not _plot_ok(plot, sf):
                continue
            if any(plot.intersects(u.buffer(3.0)) for u in used):
                continue
            best = plot
            used.append(plot)
            break
        if best is None:
            continue
        ring = list(best.exterior.coords)[:-1]
        z = [ground(x, y) for x, y in ring]
        zz = sum(z) / len(z)
        # low wire fence, gate gap on the side facing the house
        _wire_fence(m, ring, zz + .04, r)
        made += 1
        if r.random() < .7:                                   # beds of vegetables, three rows
            gx = sum(p[0] for p in ring) / len(ring)
            gy = sum(p[1] for p in ring) / len(ring)
            for row in (-2.2, -.6, 1.0):
                lx = r.uniform(6.5, 8.5)
                m.box("soil", (gx, gy + row, zz + .10), (lx, .6, .17), color="#6f5f49")
                if r.random() < .8:
                    m.box("grass", (gx + r.uniform(-.3, .3), gy + row, zz + .25), (lx - .4, .45, .18), color="#66743f")
        if r.random() < .75:
            a = (ring[0][0] + 1.2, ring[0][1] + 1.0, zz + .04)
            bb = (ring[2][0] - 1.2, ring[2][1] - 1.0, zz + .04)
            _clothes_line(m, a, bb, zz, zz, r)
        if r.random() < .45:                                  # sandbox
            sx, sy = ring[1][0] - 2.2, ring[1][1] + 2.2
            zs = ground(sx, sy) + .04
            for (cx2, cy2, lx, ly) in ((0, -1.2, 2.4, .12), (0, 1.2, 2.4, .12), (-1.2, 0, .12, 2.4), (1.2, 0, .12, 2.4)):
                m.box("wood", (sx + cx2, sy + cy2, zs + .16), (lx, ly, .32), color="#a8946f")
            m.polygon("sand", [(sx - 1.15, sy - 1.15), (sx + 1.15, sy - 1.15), (sx + 1.15, sy + 1.15), (sx - 1.15, sy + 1.15)], zs + .02)
    return


def place(cell):
    """Benches under the big street trees, a few kitchen gardens' fruit trees, bins by the warehouses."""
    sf = surfaces(cell)
    r = rng(cell, "place")
    B = _polys()
    bpoly = shapely.MultiPolygon([p for _, p in B])
    trees = [p for p in D.points.get("tree", []) if p["cell"] == CELL]

    # benches under the widest trees, a few metres towards the street
    n = 0
    for t in trees:
        if n >= 6:
            break
        if (t.get("crown") or 0) < 11 or r.random() > .6:
            continue
        x, y = t["x"], t["y"]
        a = r.uniform(0, 2 * math.pi)
        bx, by = x + math.cos(a) * 3.2, y + math.sin(a) * 3.2
        if not _free(sf, bx, by) or bpoly.contains(Point(bx, by)):
            continue
        n += 1
        yield "furniture/bench", bx, by, ground(bx, by) + .06, r.uniform(0, 360), 1.0

    # fruit trees stand in the fenced gardens of the village houses
    houses = [b for b in D.buildings
              if b["cell"] == CELL and b["kind"] in ("house", "yes") and b["levels"] <= 2 and b["area"] < 200]
    n = 0
    for b in houses:
        if n >= 8 or r.random() > .5:
            continue
        cx, cy = b["centre"]
        a = r.uniform(0, 2 * math.pi)
        fx, fy = cx + math.cos(a) * r.uniform(9, 15), cy + math.sin(a) * r.uniform(9, 15)
        if not _free(sf, fx, fy) or bpoly.contains(Point(fx, fy)):
            continue
        near_road = min((LineString(rr["pts"]).distance(Point(fx, fy)) for rr in D.in_cell("roads", CELL)
                         if rr["kind"] not in ("footway", "steps")), default=99)
        if near_road < 3.5:
            continue
        n += 1
        yield "trees/fruit", fx, fy, ground(fx, fy) + .06, r.uniform(0, 360), r.uniform(.8, 1.15)

    # bins, bags and a table where the warehouses and the shop sit
    for (x, y) in ((-92, 5412), (-42, 5428), (-33, 5591), (-17, 5585)):
        if not _free(sf, x, y) or bpoly.contains(Point(x, y)):
            continue
        yield "furniture/container", x, y, ground(x, y) + .06, r.uniform(0, 360), 1.0
        for k in range(r.randrange(2) + 1):
            tx, ty = x + r.uniform(-2, 2), y + r.uniform(-2, 2)
            if _free(sf, tx, ty):
                yield "furniture/trashbag", tx, ty, ground(tx, ty) + .06, r.uniform(0, 360), r.uniform(.8, 1.1)
    yield "furniture/picnic_table", -86, 5409, ground(-86, 5409) + .06, r.uniform(0, 180), 1.0