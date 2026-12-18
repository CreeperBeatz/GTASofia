"""c38_17 - villa quarter of south Poduyane (Blagoevgrad, Velcho Atanasov, Brichaebor,
Kobiline Branishte, Yundola, Atanas Uzinov): 1-2 floor co-op houses of the 60s-80s with
gardens, small 2-4 floor blocks, 2000s flats on the main street and the big kv. Poduyane
bl. 202 at the south-east corner.

What the generic modules leave empty here, filled by hand:
  - worn dirt paths from every front door across the garden to the pavement (the mapped
    path_paved only covers the two official crossings),
  - clothes lines in the side yards,
  - a small paved forecourt with a bench and a bin at the bl. 202 convenience shop,
  - benches under the trees of the green wedges, bins by the shops, shrubs in the gardens.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R


def _geoms(cell):
    sf = surfaces(cell)
    g = lambda k: sf[k] if sf.get(k) is not None and not sf[k].is_empty else None
    bld, pav, road = g("building"), g("pavement"), g("carriageway")
    open_ = shapely.union_all([x for x in (sf.get("yard"), sf.get("grass")) if x is not None and not x.is_empty])
    if bld is not None:
        open_ = open_.difference(bld.buffer(.6))
    if pav is not None:
        open_ = open_.difference(pav)
    if road is not None:
        open_ = open_.difference(road)
    shapely.prepare(open_)
    return dict(sf=sf, bld=bld, pav=pav, road=road, open=open_)


def _on_pav(G, x, y):
    p = G["pav"]
    return p is not None and p.contains(Point(x, y))


def _z(G, x, y):
    return float(ground(x, y)) + (0.13 if _on_pav(G, x, y) else 0.0)


def build(cell, m, lod):
    G = _geoms(cell)
    clip = cell_box(cell)
    r = rng(cell, "cell")
    houses = [b for b in D.in_cell("buildings", cell)
              if b.kind == "house" or (b.kind == "apartments" and (b.levels or 0) <= 3)]

    # ---- worn dirt paths: front door -> pavement -------------------------------
    for b in houses:
        e = b.main_edge()
        if not e:
            continue
        i = e["i"]
        p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        nx, ny = e["normal"]
        sx, sy = (p[0] + q[0]) / 2 + nx * .8, (p[1] + q[1]) / 2 + ny * .8
        if G["pav"] is None:
            continue
        _, tp = nearest_points(Point(sx, sy), G["pav"])
        tx, ty = tp.x, tp.y
        d = math.hypot(tx - sx, ty - sy)
        if not (1.5 < d < 16):
            continue
        line = LineString([(sx, sy), (tx, ty)])
        if G["bld"] is not None and line.intersects(G["bld"]):     # through a neighbour: no
            continue
        poly = line.buffer(.62, cap_style=1).intersection(clip)
        poly = shapely.intersection(poly, shapely.union_all([G["sf"].get("yard"), G["sf"].get("grass")]))
        if poly.is_empty or poly.area < 1.5:
            continue
        m.drape("soil", poly, .085, 4 if lod == 0 else 8)

    # ---- clothes lines in side yards -------------------------------------------
    if lod == 0:
        n = 0
        for b in houses:
            if n >= 12:
                break
            rr = rng(b.id, "line")
            if rr.random() > .4:
                continue
            e = b.main_edge()
            if not e:
                continue
            i = e["i"]
            p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
            a = rr.uniform(-.5, .5)
            dx, dy = e["normal"][0] - a * (q[1] - p[1]), e["normal"][1] + a * (q[0] - p[0])
            L = math.hypot(dx, dy) or 1
            dx, dy = dx / L, dy / L
            cx, cy = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            for dist in (5.5, 8.0):
                x, y = cx + dx * dist, cy + dy * dist
                if not G["open"].contains(Point(x, y)):
                    continue
                ang = rr.uniform(0, math.pi)
                ux, uy = math.cos(ang), math.sin(ang)
                p1 = (x - ux * 2.5, y - uy * 2.5)
                p2 = (x + ux * 2.5, y + uy * 2.5)
                if not (G["open"].contains(Point(*p1)) and G["open"].contains(Point(*p2))):
                    continue
                if R.in_lane(*p1) or R.in_lane(*p2):
                    continue
                z0 = float(ground(x, y))
                for px, py in (p1, p2):
                    m.tube("wood", [(px, py, z0 - .1), (px, py, z0 + 2.1)], .045, 5)
                m.tube("metal_dark", [(p1[0], p1[1], z0 + 2.0), (x, y, z0 + 1.88), (p2[0], p2[1], z0 + 2.0)], .014, 4)
                n += 1
                break

    # ---- forecourt of the bl. 202 convenience shop ------------------------------
    b202 = D.by_id.get("w166205097")
    if b202:
        cands = []
        for p0 in [p for p in b202.pois if p.get("kind", "").startswith("shop")]:
            cands.append(b202.edges[p0["edge"]])
        street = [e for e in b202.edges if e["party"] < .5]
        if street:
            cands.append(min(street, key=lambda e: e.get("road_dist", 99)))
        for e in cands:
            i = e["i"]
            p, q = b202.ring[i], b202.ring[(i + 1) % len(b202.ring)]
            L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
            ex, ey = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            nx, ny = e["normal"]
            cx, cy = ex + nx * 2.6, ey + ny * 2.6
            if G["open"].contains(Point(cx, cy)):
                apron = sbox(cx - 3.5, cy - 2.5, cx + 3.5, cy + 2.5).intersection(clip)
                m.drape("paving_slab", apron, .095, 4)
                z = float(ground(cx, cy)) + .095
                m.box("concrete", (cx + nx * 1.2, cy + ny * 1.2, z + .21), (2.0, .45, .42),
                      rot=math.degrees(math.atan2(ny, nx)), color="#b9b3a6")   # low wall-seats by the door
                break


def place(cell):
    G = _geoms(cell)
    clip = cell_box(cell)
    r = rng(cell, "props")

    # ---- shrubs in the gardens ---------------------------------------------------
    for b in D.in_cell("buildings", cell):
        if b.kind not in ("house",) and not (b.kind == "apartments" and (b.levels or 0) <= 2):
            continue
        rr = rng(b.id, "garden")
        e = b.main_edge()
        if not e:
            continue
        i = e["i"]
        p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        cx, cy = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        for _ in range(3):
            if rr.random() > .55:
                continue
            d = rr.uniform(2.5, 7.0)
            a = rr.uniform(-1.2, 1.2)
            nx, ny = e["normal"]
            x = cx + (nx * math.cos(a) - math.sin(a) * (q[1] - p[1]) / (math.hypot(q[0] - p[0], q[1] - p[1]) or 1)) * d
            y = cy + (ny * math.cos(a) + math.sin(a) * (q[0] - p[0]) / (math.hypot(q[0] - p[0], q[1] - p[1]) or 1)) * d
            if not clip.contains(Point(x, y)) or not G["open"].contains(Point(x, y)):
                continue
            if R.in_lane(x, y):
                continue
            yield "trees/" + rr.choice(["shrub", "shrub_b"]), x, y, float(ground(x, y)), rr.uniform(0, 360), rr.uniform(.8, 1.4)

    # ---- benches under the trees of the green wedges ------------------------------
    grass = G["sf"].get("grass")
    trees = [t for t in D.points.get("tree", []) if t["cell"] == cell]
    n = 0
    for t in trees:
        if n >= 6 or grass is None or not grass.contains(Point(t["x"], t["y"])):
            continue
        rr = rng(t["x"], t["y"], "bench")
        if rr.random() > .3:
            continue
        a = rr.uniform(0, 2 * math.pi)
        x, y = t["x"] + math.cos(a) * 2.2, t["y"] + math.sin(a) * 2.2
        if not clip.contains(Point(x, y)) or not G["open"].contains(Point(x, y)):
            continue
        yield "furniture/bench_iron", x, y, float(ground(x, y)), math.degrees(math.atan2(t["y"] - y, t["x"] - x)) + 90, 1.0
        n += 1

    # ---- bins by the two shopfronts and the big block -----------------------------
    shops = ["w247010288", "w166205097"]
    for bid in shops:
        b = D.by_id.get(bid)
        if not b:
            continue
        e = b.main_edge()
        if not e:
            continue
        i = e["i"]
        p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        x, y = R.push_out((p[0] + q[0]) / 2 + e["normal"][0] * 3.0, (p[1] + q[1]) / 2 + e["normal"][1] * 3.0, .8)
        if not clip.contains(Point(x, y)):
            continue
        yield "furniture/bin_steel", x, y, _z(G, x, y), rng(bid, "bin").uniform(0, 360), 1.0

    # ---- waste container by the 6-floor block on Kobiline Branishte ---------------
    b = D.by_id.get("w1174050140")
    if b and b.main_edge():
        e = b.main_edge()
        i = e["i"]
        p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        x, y = R.push_out((p[0] + q[0]) / 2 + e["normal"][0] * 4, (p[1] + q[1]) / 2 + e["normal"][1] * 4, 1.0)
        if clip.contains(Point(x, y)) and not R.in_lane(x, y):
            yield "furniture/container_green", x, y, float(ground(x, y)), math.degrees(math.atan2(e["normal"][1], e["normal"][0])), 1.0