"""c19_26 (Banishora, bl. 34-41A along Опълченска): courtyard life the map data does not carry.

Worn dirt paths from every entrance out to the pavement, concrete entrance pads under the
doors, and a couple of soil beds by the staircases. All drapes sit >=3 cm above the grass /
yard sheet they run on; nothing is placed in a traffic lane or inside a building.
Standalone: helpers are copied here, no imports from other cell files."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces

BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
WALK = ("grass", "yard", "pavement", "path_paved", "playground")     # ground a worn path may cross
SOFT = ("grass", "yard")                                             # ground the path is drawn on


def _cls(sf, pt):
    for k in BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt):
            return k
    for k, g in sf.items():
        if k not in BLOCK and g is not None and shapely.covers(g, pt):
            return k
    return None


def _edge_normal(b, i):
    e = b.edges[i]
    n = e.get("normal")
    if n:
        return (float(n[0]), float(n[1]))
    p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    return dy / L, -dx / L                                            # CCW ring: out is right of travel


def _paths(b, sf, box):
    """[(poly, width)] of worn dirt: from each entrance outward until a hard surface or 16 m."""
    out = []
    r = rng(b.id, "wornpath")
    for en in (b.entrances or []):
        i = en.get("edge")
        if i is None or not (0 <= i < len(b.ring)):
            continue
        p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        L = math.dist(p, q) or 1.0
        if not (0.6 < en.get("at", 0) < L - 0.6):
            continue
        nx, ny = _edge_normal(b, i)
        dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        f = en["at"] / L
        door = (p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f)
        pts = [door]
        t = 0.0
        while t < 16.0:
            t += 0.7
            x, y = door[0] + nx * t, door[1] + ny * t
            if not box.contains(Point(x, y)):
                break
            c = _cls(sf, Point(x, y))
            if c is None:
                break
            pts.append((x, y))
            if c not in SOFT + ("path_paved",) and len(pts) > 2:
                break
        if len(pts) < 3:
            continue
        w = 0.7 + 0.5 * r.random()
        poly = LineString(pts).buffer(w, cap_style=2, join_style=2)
        out.append(poly)
    return out


def build(cell, m, lod):
    if lod > 0:                                                       # far view: the ground sheets read fine alone
        return
    sf = surfaces(cell)
    bx = D.cells[cell]["bounds"]
    box = shapely.box(bx[0] - 1, bx[1] - 1, bx[2] + 1, bx[3] + 1)
    soft = shapely.union_all([g for k, g in sf.items() if k in SOFT and g is not None])
    if soft.is_empty:
        return
    for b in D.in_cell("buildings", cell):
        b = D.by_id[b["id"]]
        for poly in _paths(b, sf, box):
            q = poly.intersection(soft)
            for piece in (q.geoms if getattr(q, "geom_type", "") == "MultiPolygon" else [q]):
                if getattr(piece, "geom_type", "") != "Polygon" or piece.area < 1.5:
                    continue
                m.drape("soil", piece, 0.09, 2.5)                     # dirt 3 cm over the grass / yard sheet
        # concrete pad under each door, standing on the sheet outside the wall
        for en in (b.entrances or []):
            i = en.get("edge")
            if i is None or not (0 <= i < len(b.ring)):
                continue
            p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
            L = math.dist(p, q) or 1.0
            f = min(max(en.get("at", 0) / L, 0), 1)
            nx, ny = _edge_normal(b, i)
            cx, cy = p[0] + (q[0] - p[0]) * f + nx * 1.15, p[1] + (q[1] - p[1]) * f + ny * 1.15
            dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            hw, hd = 1.3, 1.15                                        # 2.6 x 2.3 m pad
            ring = [(cx - dx * hw - nx * hd, cy - dy * hw - ny * hd), (cx + dx * hw - nx * hd, cy + dy * hw - ny * hd),
                    (cx + dx * hw + nx * hd, cy + dy * hw + ny * hd), (cx - dx * hw + nx * hd, cy - dy * hw + ny * hd)]
            poly = shapely.Polygon(ring).intersection(box).difference(shapely.union_all(
                [g for k, g in sf.items() if k == "building" and g is not None]))
            if getattr(poly, "geom_type", "") != "Polygon" or poly.area < 1.0:
                continue
            m.drape("paving_slab", poly, 0.11, 2.0)