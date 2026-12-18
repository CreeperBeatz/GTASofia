"""Cell c14_29 — the old part of Sveta Troitsa (Света Троица): rows of "фондови жилища"
(блоковете 35-46, built 1929-1954), two storeys under hipped tile roofs, along Иван Йосифов,
Никола Михайловски and the service lane; the railway cutting with its belt of trees crosses
the north-west corner. No square, no shop street here: the life is in the front gardens.
build(): worn dirt paths from the pavement to every front door, low metal garden fences with
a gap where the path crosses on some plots, soil flowerbeds by two doors, clothes lines in
two gardens, short traces from the path into the side yards.
place(): shrubs along the house fronts and in the beds, benches with bins by the junctions,
a postbox and a hydrant at the crossings.
"""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

_cache = {}

# ---- small helpers (copied per cell file, they must stand alone) ----

def _sf(cell):
    return surfaces(cell)


def _union(cell, *keys):
    sf = _sf(cell)
    g = None
    for k in keys:
        q = sf.get(k)
        if q is None or q.is_empty:
            continue
        g = q if g is None else g.union(q)
    return g


def _houses(cell):
    if cell not in _cache:
        bx = cell_box(cell).buffer(30)
        g = [Polygon(b["ring"]) for b in D.buildings if Polygon(b["ring"]).intersects(bx)]
        _cache[cell] = shapely.union_all(g) if g else Point(1e9, 1e9)
        shapely.prepare(_cache[cell])
    return _cache[cell]


def _in(g, x, y):
    return g is not None and not g.is_empty and g.contains(Point(x, y))


def _free(cell, x, y, margin=.25):
    """Usable spot: no traffic lane, no building, no water, no carriageway."""
    if R.in_lane(x, y, margin):
        return False
    if _houses(cell).contains(Point(x, y)):
        return False
    sf = _sf(cell)
    for k in ("water", "carriageway", "building", "tram_bed"):
        if _in(sf.get(k), x, y):
            return False
    return True


_DZ = (("pavement", .13), ("path_paved", .13), ("steps", .13), ("cycleway", .13),
       ("grass", .06), ("wood", .06), ("flowerbed", .06), ("playground", .06), ("pitch", .06),
       ("path_unpaved", .02))


def _z(cell, x, y):
    sf = _sf(cell)
    for k, dz in _DZ:
        if _in(sf.get(k), x, y):
            return ground(x, y) + dz
    return ground(x, y)


def _cell_buildings(cell):
    return [b for b in D.buildings if b["cell"] == cell]


def _street_edges(b):
    """Edges that face a real street: (edge, p, q, outward normal, length)."""
    out = []
    Rr = b["ring"]
    for e in b["edges"]:
        if e.get("party", 0) > .5 or not e.get("road"):
            continue
        i = e["i"]
        p, q = Rr[i], Rr[(i + 1) % len(Rr)]
        n = e.get("normal") or (0.0, 0.0)
        ln = math.hypot(q[0] - p[0], q[1] - p[1])
        if ln < 3 or e["len"] < 3:
            continue
        out.append((e, p, q, n, ln))
    return out


METAL = "#5c625e"          # green-grey tube fence, rusted at the feet
METAL2 = "#6d726e"
WOODF = "#8a7455"          # weathered plank fence


def _fence_run(m, pts, gap_line, r):
    """Low tube fence along pts (2D), skipping any part within 1.4 m of gap_line."""
    posts, run = [], []
    def flush():
        if len(run) >= 2:
            for a, b in zip(run, run[1:]):
                L = math.dist(a, b)
                if L < .3:
                    continue
                mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                rot = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
                for h, col in ((.42, METAL), (.92, METAL2)):
                    m.box("metal", (mx, my, ground(mx, my) + h), (L, .05, .05), rot, col, bottom=False)
            for a in run:
                x, y = a
                m.box("metal", (x, y, ground(x, y) + .55), (.07, .07, 1.1), 0, METAL, bottom=False)
        run.clear()
    last = None
    for (x, y) in pts:
        if gap_line is not None and gap_line.distance(Point(x, y)) < 1.4:
            flush()
            last = None
            continue
        if last is not None and math.dist(last, (x, y)) > 3.2:
            flush()
        run.append((x, y))
        last = (x, y)
    flush()


def build(cell, m, lod):
    if lod > 1:
        return
    bx = cell_box(cell)
    sf = _sf(cell)
    r = rng(cell, "court")
    hard = _union(cell, "carriageway", "pavement", "path_paved", "path_unpaved", "building", "water", "parking", "industrial")
    soft = _union(cell, "grass", "yard", "bare")
    if soft is None:
        return
    houses = _houses(cell)
    beds = _cache.setdefault(cell + "beds", [])
    fences = 0
    step = 2 if lod == 0 else 6

    for b in _cell_buildings(cell):
        rb = rng(b["id"], "front")
        for e, p, q, n, ln in _street_edges(b):
            # --- worn path from the wall to the pavement, at the middle bay where the door is
            mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            hit = None
            d = 1.2
            while d < 34:
                x, y = mid[0] + n[0] * d, mid[1] + n[1] * d
                if not bx.contains(Point(x, y)):
                    break
                if _in(hard, x, y):
                    hit = (x, y)
                    break
                d += .5
            if hit is None or d < 2.2:
                continue
            w = .5 + .18 * rb.random()
            line = LineString([(mid[0] + n[0] * .8, mid[1] + n[1] * .8),
                               (hit[0] + n[0] * 1.2, hit[1] + n[1] * 1.2)])
            strip = line.buffer(w, cap_style=2).intersection(soft).intersection(bx)
            if strip.is_empty:
                continue
            m.drape("soil" if rb.random() < .7 else "gravel", strip, .075, step)
            # short trace on into the side yard
            if rb.random() < .4 and lod == 0:
                side = 1 if rb.random() < .5 else -1
                dx, dy = (q[0] - p[0]) / ln, (q[1] - p[1]) / ln
                t2 = LineString([(mid[0] + n[0] * d * .7, mid[1] + n[1] * d * .7),
                                 (mid[0] + n[0] * d * .7 + dx * side * rb.uniform(3, 7),
                                  mid[1] + n[1] * d * .7 + dy * side * rb.uniform(3, 7))])
                t2s = t2.buffer(.4, cap_style=2).intersection(soft).intersection(bx)
                if not t2s.is_empty and t2s.area > 2:
                    m.drape("soil", t2s, .07, step)
            # --- low fence at the garden edge on some plots
            if lod == 0 and fences < 4 and ln >= 12 and rb.random() < .55:
                u, prof = 1.0, []
                while u < ln - 1.0:
                    px, py = p[0] + (q[0] - p[0]) / ln * u, p[1] + (q[1] - p[1]) / ln * u
                    bd, ok = None, False
                    for dd in range(3, 26):
                        x, y = px + n[0] * dd, py + n[1] * dd
                        if not bx.contains(Point(x, y)) or houses.contains(Point(x, y)):
                            break
                        if _in(hard, x, y):
                            bd, ok = dd - .6, True
                            break
                    prof.append((u, bd) if ok else (u, None))
                    u += 1.2
                good = [bd for _, bd in prof if bd]
                if len(good) > len(prof) * .5 and (max(good) - min(good)) < 3.5:
                    dm = sum(good) / len(good)
                    pts = [(p[0] + (q[0] - p[0]) / ln * u + n[0] * bd, p[1] + (q[1] - p[1]) / ln * u + n[1] * bd)
                           for u, bd in prof if bd]
                    if len(pts) >= 4:
                        _fence_run(m, pts, line, rb)
                        fences += 1
            # --- soil bed by the door, shrubs go there in place()
            if lod == 0 and rb.random() < .4:
                s = 1 if rb.random() < .5 else -1
                bxp = mid[0] + n[0] * 2.2 + (q[0] - p[0]) / ln * s * rb.uniform(1.6, 2.6)
                byp = mid[1] + n[1] * 2.2 + (q[1] - p[1]) / ln * s * rb.uniform(1.6, 2.6)
                bed = Point(bxp, byp).buffer(rb.uniform(.9, 1.4), resolution=8).intersection(soft)
                if not bed.is_empty and bed.area > 1:
                    m.drape("soil", bed, .12, 2)
                    beds.append((bxp, byp))
            # --- clothes line in one open garden (both posts + the line itself must be clear)
            if lod == 0 and rb.random() < .18:
                s = 1 if rb.random() < .5 else -1
                ax, ay = (q[0] - p[0]) / ln, (q[1] - p[1]) / ln
                cx, cy = mid[0] + n[0] * 5.5 + ax * s * 3.5, mid[1] + n[1] * 5.5 + ay * s * 3.5
                x1, y1 = cx + ax * 3.0, cy + ay * 3.0
                x2, y2 = cx - ax * 3.0, cy - ay * 3.0
                if (all(_free(cell, x, y, .3) and not _in(hard, x, y) for x, y in ((cx, cy), (x1, y1), (x2, y2)))
                        and houses.intersection(LineString([(x1, y1), (x2, y2)])).is_empty):
                    for x, y in ((x1, y1), (x2, y2)):
                        m.box("metal", (x, y, ground(x, y) + 1.1), (.06, .06, 2.2), 0, METAL2, bottom=False)
                    m.box("metal", (cx, cy, ground(cx, cy) + 2.1), (6.0, .025, .025),
                          math.degrees(math.atan2(ay, ax)), "#b9b5ac", bottom=False)


def place(cell):
    r = rng(cell, "props")
    beds = _cache.get(cell + "beds", [])
    sf = _sf(cell)
    houses = _houses(cell)

    def ok(x, y, m=.3):
        return _free(cell, x, y, m) and not _in(_union(cell, "building"), x, y)

    # ---- shrubs in the flowerbeds
    for x, y in beds:
        for k in range(3):
            sx, sy = x + r.uniform(-1.0, 1.0), y + r.uniform(-1.0, 1.0)
            if ok(sx, sy, .2):
                yield "trees/" + r.choice(("shrub", "shrub_b", "shrub")), sx, sy, ground(sx, sy), r.uniform(0, 360), r.uniform(.6, 1.0)
    # ---- shrubs along the house fronts, kept off the worn paths
    made = 0
    full = False
    for b in _cell_buildings(cell):
        if full:
            break
        rb = rng(b["id"], "bush")
        for e, p, q, n, ln in _street_edges(b):
            if full:
                break
            if ln < 10:
                continue
            for k in range(3):
                if made > 14:
                    full = True
                    break
                t = rb.uniform(.12, .88)
                off = rb.uniform(1.6, 3.6)
                x = p[0] + (q[0] - p[0]) * t + n[0] * off
                y = p[1] + (q[1] - p[1]) * t + n[1] * off
                if not ok(x, y, .25):
                    continue
                if any(math.dist((x, y), (bx_, by_)) < 2.2 for bx_, by_ in beds):
                    continue
                made += 1
                yield "trees/" + rb.choice(("shrub", "shrub_b")), x, y, ground(x, y), rb.uniform(0, 360), rb.uniform(.55, .95)
    # ---- benches with a bin by the two junctions, facing the street
    near = []
    for rd in R.drivable():
        if rd.get("bridge") or rd.get("tunnel"):
            continue
        near.append(R.line(rd))
    def face_road(x, y):
        best, ba = 1e9, 0.0
        for L in near:
            s = L.project(Point(x, y))
            q = L.interpolate(s)
            if q.distance(Point(x, y)) < best:
                best, ba = q.distance(Point(x, y)), math.degrees(math.atan2(q.y - y, q.x - x))
        return ba
    for x, y in ((1092.0, 4287.0),):
        if not _in(sf.get("pavement"), x, y) or not ok(x, y, .35):
            continue
        rot = face_road(x, y) - 90
        yield "furniture/bench_iron", x, y, _z(cell, x, y), rot, 1.0
        for sgn in (1, -1):
            bx2 = x + math.cos(math.radians(rot + 90 * sgn)) * 1.4
            by2 = y + math.sin(math.radians(rot + 90 * sgn)) * 1.4
            if ok(bx2, by2, .3):
                yield "furniture/bin_steel", bx2, by2, _z(cell, bx2, by2), r.uniform(0, 360), 1.0
                break
    # ---- postbox and hydrant at the crossing corner
    for name, x, y in (("furniture/postbox", 1090.0, 4286.0), ("furniture/hydrant", 1094.0, 4288.0)):
        if _in(sf.get("pavement"), x, y) and ok(x, y, .3):
            yield name, x, y, _z(cell, x, y), r.uniform(0, 360), 1.0