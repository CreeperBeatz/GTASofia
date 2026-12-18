"""c46_02: the old base's edge on the 4-lane "Посланик Джеймс Пардю": brick barracks blocks,
a warehouse hall, a shop row, small houses with yards.
build(): a worn gravel apron in front of the hall doors (clipped to the yard).
place(): street lamps on the big road and the service roads, a few cars at the warehouse,
benches and bins by the shop row, small trees in the house yards.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as R

CAR = ["punto", "compact", "hatch", "hatch5", "logan", "suzuki", "saloon", "merc", "wagon", "tucson", "q7", "minivan", "vaz", "ducato"]
_DZ = {"pavement": .13, "path_paved": .13, "grass": .06, "yard": .06, "bare": .06, "industrial": .06,
       "parking": .00, "path_unpaved": .02, "carriageway": .00}
_STAND = ("pavement", "path_paved", "grass", "yard", "bare", "parking", "path_unpaved", "industrial")


def _sur(cell):
    sf = surfaces(cell)
    for g in sf.values():
        if g is not None and not g.is_empty:
            shapely.prepare(g)
    return sf


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and not g.is_empty and g.contains(pt):
            return k
    return None


def _in_box(x, y, cell, m=1.0):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    return x0 + m <= x < x1 - m and y0 + m <= y < y1 - m


def _geom(b, e):
    ring = b["ring"]; p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1.0
    nx, ny = dy / L, -dx / L
    cx, cy = b["centre"]
    if nx * ((p[0] + q[0]) / 2 - cx) + ny * ((p[1] + q[1]) / 2 - cy) < 0:
        nx, ny = -nx, -ny
    return (p[0], p[1]), L, (dx / L, dy / L), (nx, ny)


def _doorwall(b, min_len=2.7):
    best = None
    for e in b["edges"]:
        if e["party"] >= .5 or e.get("road_dist") is None:
            continue
        p, L, udir, nrm = _geom(b, e)
        if L < min_len:
            continue
        if best is None or e["road_dist"] < best[0]:
            best = (e["road_dist"], p, L, udir, nrm)
    return best


def _rect(cx, cy, adeg, hl, hw):
    c, s = math.cos(math.radians(adeg)), math.sin(math.radians(adeg))
    return Polygon([(cx + u * hl * c - v * hw * s, cy + u * hl * s + v * hw * c) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])


# ------------------------------------------------------------------ build: gravel apron at the hall
def build(cell, m, lod):
    if lod > 0:
        return
    sf = _sur(cell)
    b = next((t for t in D.buildings if t["id"] == "w166110272"), None)
    if b is None:
        return
    dw = _doorwall(b)
    if dw is None:
        return
    _, p, L, udir, nrm = dw
    cx, cy = p[0] + udir[0] * L / 2 + nrm[0] * 4.0, p[1] + udir[1] * L / 2 + nrm[1] * 4.0
    poly = _rect(cx, cy, math.degrees(math.atan2(udir[1], udir[0])), L / 2 + 1.5, 4.0)
    for kind in ("yard", "bare", "industrial", "grass", "parking"):
        g = sf.get(kind)
        if g is None or g.is_empty:
            continue
        piece = poly.intersection(g)
        if piece.is_empty or piece.area < .5:
            continue
        m.drape("gravel", piece, _DZ.get(kind, .06) + .02, 2.0)


# ------------------------------------------------------------------ place
def place(cell):
    sf = _sur(cell)
    out, taken = [], []
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    bb = SBox(x0 - 40, y0 - 40, x1 + 40, y1 + 40)

    # ---- cars in front of the warehouse hall doors
    for b in D.buildings:
        if b["cell"] != cell:
            continue
        r = rng(b["id"], "cars")
        if b["levels"] > 1 or b["area"] > 900 or b["kind"] != "yes":
            continue
        dw = _doorwall(b)
        if dw is None or not (6.0 <= dw[0] <= 13.0):
            continue
        _, p, L, udir, nrm = dw
        n = max(1, round(L / 6.0))
        a = math.degrees(math.atan2(udir[1], udir[0]))
        for k in range(n):
            if r.random() > .6:
                continue
            u = (k + .5) * L / n
            cx, cy = p[0] + udir[0] * u + nrm[0] * 4.5, p[1] + udir[1] * u + nrm[1] * 4.5
            if not _in_box(cx, cy, cell, .5):
                continue
            c = _cls(sf, cx, cy)
            if c in (None, "building", "water", "carriageway", "tram_bed"):
                continue
            if R.blocks_lane(cx, cy, a, 2.3, .95):
                q = R.push_out(cx, cy, 1.0)
                if q is None:
                    continue
                cx, cy = q
                if R.blocks_lane(cx, cy, a, 2.3, .95):
                    continue
            if any(math.dist((cx, cy), t) < 3.2 for t in taken):
                continue
            taken.append((cx, cy))
            out.append(("vehicles/" + r.choice(CAR), cx, cy, ground(cx, cy) + _DZ.get(c, 0.0), a, 1.0))

    # ---- street lamps
    for rd in D.in_cell("roads", cell):
        if rd["kind"] in ("footway", "steps", "path", "cycleway", "pedestrian", "track", "construction", "bridleway") or len(rd["pts"]) < 2:
            continue
        ln = LineString(rd["pts"])
        part = ln.intersection(bb)
        if part.is_empty or part.length < 20:
            continue
        r = rng(rd["id"], "lamp")
        w = rd.get("width") or 6.0
        big = rd["kind"] in ("unclassified", "residential", "tertiary", "secondary", "primary")
        step = 30.0 + r.uniform(-3, 4)
        s = 10.0 + r.uniform(0, 10)
        while s < part.length - 8:
            p = part.interpolate(s)
            a1 = part.interpolate(min(part.length, s + .5)); a0 = part.interpolate(max(0, s - .5))
            ddeg = math.degrees(math.atan2(a1.y - a0.y, a1.x - a0.x))
            px, py = -math.sin(math.radians(ddeg)), math.cos(math.radians(ddeg))
            sides = (1, -1) if (big or int(s / step) % 2 == 0) else (-1, 1)
            for side in sides:
                off = w / 2 + 1.0 + r.uniform(0, .5)
                qx, qy = p.x + px * off * side, p.y + py * off * side
                if not _in_box(qx, qy, cell, 1.5):
                    continue
                c = _cls(sf, qx, qy)
                if c not in _STAND or R.in_lane(qx, qy):
                    continue
                if any(math.dist((qx, qy), t) < 14 for t in taken):
                    continue
                taken.append((qx, qy))
                rot = math.degrees(math.atan2(p.y - qy, p.x - qx))
                out.append(("lights/lamp_steel", qx, qy, ground(qx, qy) + _DZ.get(c, 0.0), rot, .95))
                break
            s += step

    # ---- benches and bins in front of the shop row
    b = next((t for t in D.buildings if t["id"] == "w166110192"), None)
    r = rng("w166110192", "shop")
    if b is not None:
        dw = _doorwall(b)
        if dw is not None:
            _, p, L, udir, nrm = dw
            a = math.degrees(math.atan2(udir[1], udir[0]))
            for fx in (.25, .62):
                bx, by = p[0] + udir[0] * L * fx + nrm[0] * 2.4, p[1] + udir[1] * L * fx + nrm[1] * 2.4
                c = _cls(sf, bx, by)
                if c in _STAND and not R.in_lane(bx, by) and _in_box(bx, by, cell, .5):
                    out.append(("furniture/bench", bx, by, ground(bx, by) + _DZ.get(c, 0.0), a, 1.0))
                    taken.append((bx, by))
                    sx, sy = bx + udir[0] * 2.0 + nrm[0] * .6, by + udir[1] * 2.0 + nrm[1] * .6
                    c2 = _cls(sf, sx, sy)
                    if c2 in _STAND and not R.in_lane(sx, sy):
                        out.append(("furniture/bin_steel", sx, sy, ground(sx, sy) + _DZ.get(c2, 0.0), a, 1.0))

    # ---- small trees in the house yards
    for bid, fx, fy in (("w438468753", .8, 6.0), ("w438468744", .3, 7.0), ("w438468753", .2, -6.0)):
        b = next((t for t in D.buildings if t["id"] == bid), None)
        if b is None:
            continue
        r2 = rng(bid, "tree")
        dw = _doorwall(b)
        if dw is None:
            continue
        _, p, L, udir, nrm = dw
        tx, ty = p[0] + udir[0] * L * fx + nrm[0] * fy, p[1] + udir[1] * L * fx + nrm[1] * fy
        c = _cls(sf, tx, ty)
        if c not in ("grass", "yard", "bare") or not _in_box(tx, ty, cell, 2) or R.in_lane(tx, ty):
            continue
        if any(math.dist((tx, ty), t) < 5 for t in taken):
            continue
        taken.append((tx, ty))
        out.append(("trees/fruit", tx, ty, ground(tx, ty) + _DZ.get(c, 0.0), r2.uniform(0, 360), r2.uniform(.8, 1.1)))

    yield from out