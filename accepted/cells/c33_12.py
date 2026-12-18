"""c33_12: ж.к. Яворов eastern blocks around градинка Хулио Паленсия, the corner
blocks on Цар Иван Асен II and the car park south of бл. 8. Adds the worn links
between the blocks and the pavements, the garden's footpaths and flower bed,
small courtyard playgrounds on the mapped points, benches under the trees."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

BAD = ("building", "carriageway", "tram_bed", "water", "steps", "cut")
LINK = ("path_paved", "pavement", "path_unpaved")

GARDEN = (4848, 802, 4965, 901)          # градинка Хулио Паленсия, clipped to this cell


def _sf(cell):
    return surfaces(cell)


def _union(sf, keys):
    gs = [sf[k] for k in keys if k in sf and not sf[k].is_empty]
    return shapely.union_all(gs) if gs else shapely.Point(1e7, 1e7)


def _cls(x, y, sf):
    for k, g in sf.items():
        if g.contains(Point(x, y)):
            return k
    return None


def _free(x, y, sf, bad, margin=.4):
    p = Point(x, y)
    if bad.contains(p.buffer(margin)):
        return False
    if R.in_lane(x, y, .5):
        return False
    return _cls(x, y, sf) in ("grass", "yard", "wood", "bare", None)


def worn_links(cell, m, lod):
    sf = _sf(cell)
    bad, tgt = _union(sf, BAD), _union(sf, LINK)
    shapely.prepare(bad); shapely.prepare(tgt)
    keep = cell_box(cell).buffer(1.4)
    r = rng(cell, "worn")
    for b in D.in_cell("buildings", cell):
        ring, E = b["ring"], {e["i"]: e for e in b["edges"]}
        poly = Polygon(ring)
        cands = []
        for i in range(len(ring)):
            e = E.get(i)
            if not e or e["len"] < 5 or (e.get("party") or 0) > .5:
                continue
            p, q = ring[i], ring[(i + 1) % len(ring)]
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            nx, ny = e["normal"]
            for s in (1, -1):
                x, y = mx + nx * 2.6 * s, my + ny * 2.6 * s
                if not poly.contains(Point(x, y)):
                    cands.append((tgt.distance(Point(x, y)), x, y))
                    break
        cands.sort()
        for d, x, y in cands[:2 if b["area"] > 900 else 1]:
            if d > 55:
                continue
            qx, qy = nearest_points(tgt, Point(x, y))[0].coords[0]
            strip = LineString([(x, y), (qx, qy)]).buffer(r.uniform(.7, .95), cap_style=2, join_style=2).difference(bad).intersection(keep)
            for piece in getattr(strip, "geoms", [strip]):
                if piece.is_empty or piece.area < 3:
                    continue
                m.drape("gravel", piece, .09, step=2.0, color="#b7ab97" if r.random() < .3 else None)


def garden_paths(cell, m, lod):
    """Градинка Хулио Паленсия: the mapped dirt trail gets kerbed entries and a
    side walk to the pavement on Цар Иван Асен II side, plus a stone-edged bed."""
    if lod > 0:
        return
    sf = _sf(cell)
    bad = _union(sf, BAD)
    keep = cell_box(cell).buffer(1.4)
    r = rng(cell, "garden")
    for pts, w in ((((4862, 897), (4858, 918), (4852, 934)), 1.5),    # north gate towards бл. 22
                   (((4905, 866), (4932, 856), (4952, 842)), 1.5),    # east gate to the pavement
                   (((4852, 836), (4838, 824), (4830, 812)), 1.5)):   # south-west gate to бл. 8
        strip = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).difference(bad).intersection(keep)
        for piece in getattr(strip, "geoms", [strip]):
            if piece.is_empty or piece.area < 3:
                continue
            m.drape("gravel", piece, .09, step=2.0)
    # the bed: soil in a low stone ring, shrubs come through place()
    c = Point(4888, 872)
    bed = c.buffer(3.4, resolution=16)
    if not bad.intersects(bed):
        m.drape("soil", bed, .10, step=2.0)
        m.drape("stone", bed.difference(bed.buffer(-.15)), .20, step=2.0, color="#a89f8d")


def sandbox(cell, m, lod, x, y, r=3.2):
    if lod > 0:
        return
    sf = _sf(cell)
    bad = _union(sf, BAD)
    g = Point(x, y).buffer(r, resolution=12)
    if bad.intersects(g):
        return
    m.drape("sand", g, .075, step=2.0)
    m.drape("wood", Point(x, y).buffer(r + .3, resolution=12).difference(g), .09, step=2.0, color="#8a7a62")


def build(cell, m, lod):
    worn_links(cell, m, lod)
    garden_paths(cell, m, lod)
    if lod > 0:
        return
    for p in D.points.get("playground", []):
        if p.get("cell") == cell:
            sandbox(cell, m, lod, p["x"], p["y"])


def _spots(cell):
    sf = _sf(cell)
    bad, tgt = _union(sf, BAD), _union(sf, LINK)
    bld = _union(sf, ("building",))
    out = []
    r = rng(cell, "court")
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell]
    trees.sort(key=lambda p: (round(p["x"] / 5), round(p["y"] / 5)))
    n = 0
    for p in trees:
        if n >= 7:
            break
        x, y = p["x"], p["y"]
        pt = Point(x, y)
        if bld.contains(pt) or bld.distance(pt) > 30 or bad.contains(pt.buffer(.4)):
            continue
        q = nearest_points(tgt, pt)[0].coords[0]
        L = max(1e-6, math.hypot(q[0] - x, q[1] - y))
        bx, by = x + (q[0] - x) / L * 2.2, y + (q[1] - y) / L * 2.2
        if not _free(bx, by, sf, bad):
            continue
        out.append(("furniture/bench" if r.random() < .6 else "furniture/bench_iron", bx, by,
                    math.degrees(math.atan2(q[1] - by, q[0] - bx)), 1.0))
        n += 1
    # benches by the garden bed and on Цар Иван Асен II
    for (x, y, rot) in ((4884, 866, 200), (4892, 878, 20), (4972, 968, 135), (4986, 980, 135)):
        if _free(x, y, sf, bad):
            out.append(("furniture/bench_iron", x, y, rot, 1.0))
    # shrubs in the garden bed
    for k in range(6):
        a = math.radians(60 * k + 15)
        px, py = 4888 + math.cos(a) * 2.2, 872 + math.sin(a) * 2.2
        if _free(px, py, sf, bad, .2):
            out.append(("trees/shrub" if r.random() < .5 else "trees/shrub_b", px, py, r.uniform(0, 360), .8 + .4 * r.random()))
    # play sets on the mapped points
    for p in D.points.get("playground", []):
        if p.get("cell") != cell:
            continue
        x, y = p["x"], p["y"]
        for nm, dx, dy in (("furniture/slide", -1.1, .7), ("furniture/swing", 1.5, -.5)):
            px, py = x + dx, y + dy
            if _free(px, py, sf, bad):
                out.append((nm, px, py, r.uniform(0, 360), .85))
    return out


def place(cell):
    sf = _sf(cell)
    for nm, x, y, rot, sc in _spots(cell):
        z = float(ground(x, y)) + (.13 if _cls(x, y, sf) in ("pavement", "path_paved") else .06)
        yield nm, x, y, z, rot, sc