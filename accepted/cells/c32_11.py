"""c32_11: the wooded strip along Цариградско шосе with the old fountain, the
paved promenade, the two monuments and бл. 4 at its north end. Adds: the mapped
fountain itself, a bench circle around it and the memorials, worn dirt spurs into
the wood, benches under the trees and small beds by the statues."""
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
        for d, x, y in cands[:1]:
            if d > 55:
                continue
            qx, qy = nearest_points(tgt, Point(x, y))[0].coords[0]
            strip = LineString([(x, y), (qx, qy)]).buffer(r.uniform(.7, .95), cap_style=2, join_style=2).difference(bad).intersection(keep)
            for piece in getattr(strip, "geoms", [strip]):
                if piece.is_empty or piece.area < 3:
                    continue
                m.drape("gravel", piece, .09, step=2.0)


def wood_spurs(cell, m, lod):
    """Dirt spurs where people cut through the wood: promenade to fountain,
    promenade to the monuments, one into the spruces."""
    if lod > 0:
        return
    sf = _sf(cell)
    bad = _union(sf, BAD)
    keep = cell_box(cell).buffer(1.4)
    for pts, w in ((((4652, 646), (4676, 652), (4700, 656)), 1.3),     # towards the waste baskets / east
                   (((4621, 691), (4640, 700), (4660, 706)), 1.3),     # statue -> promenade middle
                   (((4700, 640), (4720, 636), (4740, 632)), 1.3)):    # south spur into the wood
        strip = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).difference(bad).intersection(keep)
        for piece in getattr(strip, "geoms", [strip]):
            if piece.is_empty or piece.area < 3:
                continue
            m.drape("gravel", piece, .09, step=2.0, color="#b0a48e")


def beds(cell, m, lod, spots):
    if lod > 0:
        return
    sf = _sf(cell)
    bad = _union(sf, BAD)
    for (x, y, w, h) in spots:
        g = Polygon([(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)])
        if bad.intersects(g.buffer(.3)):
            continue
        m.drape("soil", g, .10, step=2.0)
        m.drape("stone", g.difference(g.buffer(-.12)), .16, step=2.0, color="#a89f8d")


def build(cell, m, lod):
    worn_links(cell, m, lod)
    wood_spurs(cell, m, lod)
    if lod > 0:
        return
    # small beds beside the two statues and the Vladimir Yourevlev memorial
    spots = []
    for kind in ("memorial", "artwork"):
        for p in (D.points or {}).get(kind, []):
            if p.get("cell") != cell:
                continue
            if kind == "artwork" and (p.get("tags") or {}).get("artwork_type") not in ("statue", "sculpture"):
                continue
            x, y = p["x"], p["y"]
            spots.append((x + 3.2, y + 1.2, 2.6, 1.3))
            spots.append((x - 3.2, y - 1.2, 2.6, 1.3))
    beds(cell, m, lod, spots)


def _spots(cell):
    sf = _sf(cell)
    bad, tgt = _union(sf, BAD), _union(sf, LINK)
    bld = _union(sf, ("building",))
    out = []
    r = rng(cell, "park")
    # fountain: the mapped amenity=fountain area gets the prop (place side); benches ring it
    for a in D.in_cell("areas", cell):
        if a["kind"] == "amenity=fountain":
            c = Polygon(a["ring"]).representative_point()
            for k in range(5):
                ang = math.radians(72 * k + 20)
                bx, by = c.x + math.cos(ang) * 6.5, c.y + math.sin(ang) * 6.5
                if _free(bx, by, sf, bad):
                    out.append(("furniture/bench_iron", bx, by, math.degrees(math.atan2(c.y - by, c.x - bx)) + 180, 1.0))
    # benches facing the memorials and statues
    for kind in ("memorial",):
        for p in (D.points or {}).get(kind, []):
            if p.get("cell") != cell:
                continue
            x, y = p["x"], p["y"]
            for dx, dy in ((4.5, 0), (-4.5, 0), (0, 4.5)):
                bx, by = x + dx, y + dy
                if _free(bx, by, sf, bad):
                    out.append(("furniture/bench_iron", bx, by, math.degrees(math.atan2(y - by, x - bx)) + 180, 1.0))
                    break
    # benches under the trees, towards the promenade
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell]
    trees.sort(key=lambda p: (round(p["x"] / 6), round(p["y"] / 6)))
    n = 0
    for p in trees:
        if n >= 5:
            break
        x, y = p["x"], p["y"]
        pt = Point(x, y)
        if bad.contains(pt.buffer(.4)) or bld.distance(pt) < 3:
            continue
        q = nearest_points(tgt, pt)[0].coords[0]
        if tgt.distance(pt) > 18:
            continue
        L = max(1e-6, math.hypot(q[0] - x, q[1] - y))
        bx, by = x + (q[0] - x) / L * 2.4, y + (q[1] - y) / L * 2.4
        if not _free(bx, by, sf, bad):
            continue
        out.append(("furniture/bench" if r.random() < .5 else "furniture/bench_iron", bx, by,
                    math.degrees(math.atan2(q[1] - by, q[0] - bx)), 1.0))
        n += 1
    # shrubs in the statue beds
    for kind in ("memorial", "artwork"):
        for p in (D.points or {}).get(kind, []):
            if p.get("cell") != cell:
                continue
            if kind == "artwork" and (p.get("tags") or {}).get("artwork_type") not in ("statue", "sculpture"):
                continue
            x, y = p["x"], p["y"]
            for (sx, sy) in ((x + 3.2, y + 1.2), (x - 3.2, y - 1.2)):
                for k in (-0.8, 0.8):
                    px, py = sx + k, sy
                    if _free(px, py, sf, bad, .2):
                        out.append(("trees/shrub", px, py, r.uniform(0, 360), .7 + .35 * r.random()))
    return out


def place(cell):
    sf = _sf(cell)
    # the mapped fountain itself
    for a in D.in_cell("areas", cell):
        if a["kind"] == "amenity=fountain":
            c = Polygon(a["ring"]).representative_point()
            yield "furniture/fountain", c.x, c.y, float(ground(c.x, c.y)) + .06, 0.0, 1.0
    for nm, x, y, rot, sc in _spots(cell):
        z = float(ground(x, y)) + (.13 if _cls(x, y, sf) in ("pavement", "path_paved") else .06)
        yield nm, x, y, z, rot, sc