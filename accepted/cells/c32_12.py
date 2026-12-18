"""c32_12: ж.к. Яворов western blocks, BTA office and the kindergarten, between
Цариградско шосе, алея Армения and Георги Марков. 1957-59 brick blocks around
green courts. This file adds what the map does not carry: worn gravel links from
every entrance to the pavement, small courtyard playgrounds where people mapped
one, flower beds by the entrances, clothes lines and benches under the trees."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

BAD = ("building", "carriageway", "tram_bed", "water", "steps", "cut")
LINK = ("path_paved", "pavement", "path_unpaved")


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
    """True where something can stand: off the buildings and out of the traffic."""
    p = Point(x, y)
    if bad.contains(p.buffer(margin)):
        return False
    if R.in_lane(x, y, .5):
        return False
    return _cls(x, y, sf) in ("grass", "yard", "wood", "bare", "soil", None)


def worn_links(cell, m, lod):
    """Gravel footpaths: from each block to the nearest pavement, worn by feet."""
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
            for s in (1, -1):                                     # outward first
                x, y = mx + nx * 2.6 * s, my + ny * 2.6 * s
                if not poly.contains(Point(x, y)):
                    cands.append((tgt.distance(Point(x, y)), x, y))
                    break
        cands.sort()
        n = 2 if b["area"] > 900 else 1
        for d, x, y in cands[:n]:
            if d > 55:
                continue
            qx, qy = nearest_points(tgt, Point(x, y))[0].coords[0]
            strip = LineString([(x, y), (qx, qy)]).buffer(r.uniform(.7, .95), cap_style=2, join_style=2).difference(bad).intersection(keep)
            for piece in getattr(strip, "geoms", [strip]):
                if piece.is_empty or piece.area < 3:
                    continue
                m.drape("gravel", piece, .09, step=2.0, color="#b7ab97" if r.random() < .3 else None)


def flower_beds(cell, m, lod, spots):
    """Small stone-edged beds by the entrances: soil, low kerb, a few shrubs (in place())."""
    if lod > 0:
        return
    sf = _sf(cell)
    bad = _union(sf, BAD)
    for (x, y, w, h) in spots:
        g = Polygon(box := [(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)])
        if bad.intersects(g.buffer(.3)):
            continue
        m.drape("soil", g, .10, step=2.0)
        ring = g.difference(g.buffer(-.12))
        m.drape("stone", ring, .16, step=2.0, color="#a89f8d")


def clothes_line(m, x0, y0, x1, y1, sag=.18):
    """Two steel poles and a wire between them, a bit of washed laundry."""
    za = float(ground(x0, y0)) + .06
    zb = float(ground(x1, y1)) + .06
    for (x, y, z) in ((x0, y0, za), (x1, y1, zb)):
        m.tube("metal", [(x, y, z), (x, y, z + 2.15)], .035, 5, "#7e8388")
    n = 6
    pts = []
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        z = za + (zb - za) * t + 2.05 - sag * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal", pts, .012, 4, "#8f9498")
    for t, col in ((.3, "#c9c4b6"), (.55, "#aeb9c2")):
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        z = za + (zb - za) * t + 2.02 - sag * math.sin(math.pi * t)
        m.quad("fabric", (x, y, z), (x + .55 * (x1 - x0) / math.hypot(x1 - x0, y1 - y0) * .8, y + .55 * (y1 - y0) / math.hypot(x1 - x0, y1 - y0) * .8, z),
               (x + .02, y - .01, z - .8), (x - .5 * (x1 - x0) / math.hypot(x1 - x0, y1 - y0) * .8 + .02, y - .5 * (y1 - y0) / math.hypot(x1 - x0, y1 - y0) * .8 - .01, z - .8), col)


def sandbox(cell, m, lod, x, y, r=3.6):
    """Worn sand circle where the courtyard playground was mapped."""
    if lod > 0:
        return
    sf = _sf(cell)
    bad = _union(sf, BAD)
    g = Point(x, y).buffer(r, resolution=12)
    if bad.intersects(g):
        return
    m.drape("sand", g, .075, step=2.0)
    m.drape("wood", Point(x, y).buffer(r + .35, resolution=12).difference(g), .09, step=2.0, color="#8a7a62")


def build(cell, m, lod):
    worn_links(cell, m, lod)
    if lod > 0:
        return
    # entrances of the mapped doors, pushed 4 m out: the beds sit beside them
    sf = _sf(cell)
    bad = _union(sf, BAD)
    beds = []
    for b in D.in_cell("buildings", cell):
        ring, E = b["ring"], {e["i"]: e for e in b["edges"]}
        for en in (b["entrances"] or []):
            i = en.get("edge")
            e = E.get(i)
            if not e:
                continue
            p, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.dist(p, q) or 1
            f = min(max(en["at"] / L, 0), 1)
            ex, ey = p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f
            nx, ny = e["normal"]
            if Polygon(ring).contains(Point(ex + nx * 4, ey + ny * 4)):
                nx, ny = -nx, -ny
            x, y = ex + nx * 4.2, ey + ny * 4.2
            if bad.contains(Point(x, y).buffer(1.2)) or R.in_lane(x, y, .5):
                continue
            along = math.hypot(q[0] - p[0], q[1] - p[1])
            beds.append((x, y, 3.6, 1.5))
    flower_beds(cell, m, lod, beds[:4])
    # courtyard playgrounds people mapped
    for p in D.points.get("playground", []):
        if p.get("cell") == cell:
            sandbox(cell, m, lod, p["x"], p["y"])
    # clothes lines in the courts of бл. 11 / 12Б and бл. 1 / 2
    for (x0, y0, x1, y1) in ((4724, 968, 4736, 972), (4697, 862, 4707, 858)):
        if all(_free(x, y, sf, bad) for (x, y) in ((x0, y0), (x1, y1))):
            clothes_line(m, x0, y0, x1, y1)


# ---------------------------------------------------------------- props
def _spots(cell):
    """(name, x, y, rot, scale) for benches, shrubs and play sets; deterministic."""
    sf = _sf(cell)
    bad, tgt = _union(sf, BAD), _union(sf, LINK)
    out = []
    r = rng(cell, "court")
    bld = _union(sf, ("building",))
    # benches under the courtyard trees, facing the nearest path
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell]
    trees.sort(key=lambda p: (round(p["x"] / 5), round(p["y"] / 5)))
    n = 0
    for p in trees:
        if n >= 6:
            break
        x, y = p["x"], p["y"]
        pt = Point(x, y)
        if bld.contains(pt) or bld.distance(pt) > 30 or bad.contains(pt.buffer(.4)):
            continue
        q = nearest_points(tgt, pt)[0].coords[0]
        bx, by = x + (q[0] - x) / max(1e-6, math.hypot(q[0] - x, q[1] - y)) * 2.2, y + (q[1] - y) / max(1e-6, math.hypot(q[0] - x, q[1] - y)) * 2.2
        if not _free(bx, by, sf, bad):
            continue
        rot = math.degrees(math.atan2(q[1] - by, q[0] - bx))
        out.append(("furniture/bench" if r.random() < .6 else "furniture/bench_iron", bx, by, rot, 1.0))
        n += 1
    # play sets on the mapped courtyard playgrounds
    for p in D.points.get("playground", []):
        if p.get("cell") != cell:
            continue
        x, y = p["x"], p["y"]
        for nm, dx, dy in (("furniture/slide", -1.2, .8), ("furniture/swing", 1.6, -.6)):
            px, py = x + dx, y + dy
            if _free(px, py, sf, bad):
                out.append((nm, px, py, r.uniform(0, 360), .85))
    # shrubs in the beds
    for (bx, by, w, h) in getattr(_spots, "_beds", []):
        for k in (-1, 0, 1):
            px, py = bx + k * w * .28, by
            if _free(px, py, sf, bad, .2):
                out.append(("trees/shrub" if r.random() < .5 else "trees/shrub_b", px, py, r.uniform(0, 360), .8 + .4 * r.random()))
    return out


def place(cell):
    sf = _sf(cell)
    bad = _union(sf, BAD)
    # remember where the beds went so shrubs can join them
    beds = []
    for b in D.in_cell("buildings", cell):
        ring, E = b["ring"], {e["i"]: e for e in b["edges"]}
        for en in (b["entrances"] or []):
            e = E.get(en.get("edge"))
            if not e:
                continue
            p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
            L = math.dist(p, q) or 1
            f = min(max(en["at"] / L, 0), 1)
            ex, ey = p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f
            nx, ny = e["normal"]
            if Polygon(ring).contains(Point(ex + nx * 4, ey + ny * 4)):
                nx, ny = -nx, -ny
            x, y = ex + nx * 4.2, ey + ny * 4.2
            if bad.contains(Point(x, y).buffer(1.2)) or R.in_lane(x, y, .5):
                continue
            beds.append((x, y, 3.6, 1.5))
    _spots._beds = beds[:4]
    for nm, x, y, rot, sc in _spots(cell):
        z = float(ground(x, y)) + (.13 if _cls(x, y, sf) in ("pavement", "path_paved") else .06)
        yield nm, x, y, z, rot, sc