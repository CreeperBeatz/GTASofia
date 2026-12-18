"""Cell c-2_-9 — villa quarter on the north-west slope of Boyana.
Cobbled Герганица and Байкал, quiet Десислава / Скакавица, the head of Севастократор Калоян
and the first houses of Три кладенци: 1-2 storey houses with gardens, a few 3-5 storey
blocks at the corners, garage co-ops behind.

What the shared modules leave empty here, this file fills in (lod 0 only):
  * a worn path from every front door into the garden, stopping before the garden
    fence, the pavement and the nearest car lane;
  * clothes lines with a little laundry in the side yards;
  * a worn earth track into the construction plot by the mapped gate;
  * place(): waste containers and a bench by the corner block of Сев. Калоян 63
    (supermarket, post office), bins and a bike rack by the restaurant and the
    pharmacy, building blocks on the construction plot.

Nothing stands in a traffic lane or inside a building; every height comes from
ground(x, y). All variety comes from rng(b.id, ...) / rng(cell, ...).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point
from ks import D, ground, rng, surfaces, Mesh
from ks import roads as R
from ks.classify import arch as _arch

# ------------------------------------------------------------------ sizes (m)
PATH_W = 1.2            # worn path to the front door
PATH_STEP = .7
PATH_MAX = 9.0
PATH_DZ = .10           # above the yard patches (.06) and the building apron (.08)
LINE_H = 2.3            # clothes-line posts
LINE_L = (4.5, 6.5)
CLOTH = ["#e8e6e0", "#b8c8d4", "#d4a898", "#d8cfa8", "#a8b8a0", "#f0efe8", "#c8d8c0"]
TRACK_W = 2.6           # earth track into the construction plot


def _polys(g):
    if g is None or g.is_empty:
        return []
    return [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon"]


def _door(b):
    """((x, y), (nx, ny)) of the front door exactly where gen/arch/house.py draws it:
    the mapped entrance edge or the main edge, in the middle bay of that wall —
    but only when that wall has 3+ bays and is not a party wall."""
    if b.get("parts"):
        return None                                          # part houses get no door at all
    ed = b.get("entrances") or []
    if ed:
        i = int(ed[0]["edge"]) % len(b["ring"])
    else:
        i = (b.main_edge() or {}).get("i")
        if i is None:
            return None
        i = int(i) % len(b["ring"])
    e = next((e for e in b["edges"] if e["i"] == i), None)
    if e and e["party"] > .5:
        return None
    ring = b["ring"]
    p = np.array(ring[i], float)
    q = np.array(ring[(i + 1) % len(ring)], float)
    L = float(np.hypot(*(q - p)))
    if L < 1.2:
        return None
    n_bay = max(1, round(L / (3.4 + .8 * min(1, max(0, (Polygon(ring).area - 160) / 120)))))
    if n_bay < 3:
        return None
    s = L / n_bay
    du = (n_bay // 2) * s + (s - 1.0) / 2 + .5               # centre of the 1 m door opening
    u = (q - p) / L
    d0 = p + u * du
    n = np.array([u[1], -u[0]])                       # counter-clockwise ring: this side is outwards
    c = np.mean([np.array(pt, float) for pt in ring], 0)
    if float(np.dot(n, d0 - c)) < 0:
        n = -n
    return d0, n


def _dpath(m, mat, pts, w, dz, color=None):
    """A worn strip along a polyline, draped on the terrain."""
    P = np.asarray(pts, float)
    d = np.gradient(P, axis=0)
    n = np.column_stack([-d[:, 1], d[:, 0]])
    ln = np.linalg.norm(n, axis=1)
    ln[ln < 1e-9] = 1
    n /= ln[:, None]
    left = P + n * (w / 2)
    right = P - n * (w / 2)
    ring = np.vstack([left, right[::-1]])
    m.drape(mat, Polygon(ring), dz, 1.0, color)


def _line(m, p1, p2, r):
    """Two steel posts with two wires between them and a little laundry."""
    ca, sa = math.cos(math.atan2(p2[1] - p1[1], p2[0] - p1[0])), math.sin(math.atan2(p2[1] - p1[1], p2[0] - p1[0]))
    z1, z2 = float(ground(*p1)), float(ground(*p2))
    for (x, y), z in ((p1, z1), (p2, z2)):
        m.tube("metal_dark", [(x, y, z - .05), (x, y, z + LINE_H)], .03, 4, "#5d6165")
    for off in (-.22, .22):
        ox, oy = -sa * off, ca * off
        m.tube("metal", [(p1[0] + ox, p1[1] + oy, z1 + LINE_H - .04),
                         (p2[0] + ox, p2[1] + oy, z2 + LINE_H - .04)], .008, 3, "#8a8d90")
    for _ in range(r.randrange(4)):                                 # what is hanging today
        t = .12 + .76 * r.random()
        side = -.22 if r.random() < .5 else .22
        px = p1[0] + (p2[0] - p1[0]) * t - sa * side
        py = p1[1] + (p2[1] - p1[1]) * t + ca * side
        z = z1 + (z2 - z1) * t + LINE_H - .06
        w = .5 + .5 * r.random()
        h = .6 + .55 * r.random()
        a = (px - ca * w / 2, py - sa * w / 2, z)
        b = (px + ca * w / 2, py + sa * w / 2, z)
        c = (b[0], b[1], z - h)
        d = (a[0], a[1], z - h)
        col = r.choice(CLOTH)
        m.quad("fabric", a, b, c, d, col)
        m.quad("fabric", d, c, b, a, col)


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod:
        return                                              # far away: none of this reads
    sf = surfaces(cell)
    yards = _polys(sf.get("yard"))
    pav, carr, bare = sf.get("pavement"), sf.get("carriageway"), sf.get("bare")
    box = shapely.box(*D.cells[cell]["bounds"]).buffer(25)
    allb = [b for b in D.buildings if box.contains(Point(b["centre"]))]
    bpolys = [(b["id"], Polygon(b.ring)) for b in allb]
    pavb = pav.buffer(.3) if pav is not None else None
    carrb = carr.buffer(.25) if carr is not None else None

    # ---- worn paths from the front doors into the gardens (only houses of this cell:
    #      their gardens are this cell's yard surfaces, so nothing leaves the cell box)
    for b in allb:
        if b["cell"] != cell or _arch(b) != "house" or (b.get("levels") or 1) > 3:
            continue
        dr = _door(b)
        if dr is None:
            continue
        d0, n = dr
        ypoly = None
        for g in yards:
            if g.buffer(.3).contains(Point(*(d0 + n * 1.2))):
                ypoly = g
                break
        if ypoly is None:
            continue
        inner = ypoly.buffer(-.8)                        # the whole worn strip stays on the yard
        pts, ran = [], 0
        t = 0.0
        while t < PATH_MAX:
            p = d0 + n * t
            good = inner.contains(Point(*p))
            if good and pavb is not None:
                good = not pavb.contains(Point(*p))
            if good and carrb is not None:
                good = not carrb.contains(Point(*p))
            if good and R.in_lane(p[0], p[1], .35):
                good = False
            if good:
                good = not any(bp.buffer(-.15).contains(Point(*p)) for bid, bp in bpolys if bid != b["id"])
            if good:
                pts.append(tuple(p))
                ran += 1
            elif ran:
                break
            t += PATH_STEP
        if len(pts) < 3:
            continue
        r = rng(b["id"], "path")
        mat = r.choice(("soil", "soil", "gravel", "paving_slab"))
        _dpath(m, mat, pts, PATH_W * r.uniform(.85, 1.15), PATH_DZ)

    # ---- clothes lines in the side yards
    r0 = rng(cell, "yard")
    n_line = 0
    for g in sorted(yards, key=lambda q: -q.area):
        if n_line >= 8:
            break
        if g.area < 130 or r0.random() > .3:
            continue
        inner = g.buffer(-2.3)
        if inner.is_empty or inner.area < 6:
            continue
        base = inner.representative_point()
        for _ in range(6):
            ang = r0.uniform(0, math.pi)
            L = r0.uniform(*LINE_L)
            ca, sa = math.cos(ang), math.sin(ang)
            p1 = (base.x - ca * L / 2, base.y - sa * L / 2)
            p2 = (base.x + ca * L / 2, base.y + sa * L / 2)
            ok = True
            for (x, y) in (p1, p2, (base.x, base.y)):
                if not inner.contains(Point(x, y)) or R.in_lane(x, y, .6):
                    ok = False
                    break
                if any(bp.buffer(-.3).contains(Point(x, y)) for _, bp in bpolys):
                    ok = False
                    break
            if ok:                                                  # nothing between the posts either
                for t in (.25, .5, .75):
                    x, y = p1[0] + (p2[0] - p1[0]) * t, p1[1] + (p2[1] - p1[1]) * t
                    if any(bp.buffer(-.3).contains(Point(x, y)) for _, bp in bpolys):
                        ok = False
                        break
            if not ok:
                continue
            _line(m, p1, p2, rng(round(base.x), round(base.y), "line"))
            n_line += 1
            break

    # ---- worn earth track into the construction plot by the gate
    #      the gate stands on the road; the plot (a diagonal strip with a house in it)
    #      touches the road right there, so the track starts at the nearest point of the
    #      plot boundary and runs on inside it, towards the far end of the strip.
    gates = [p for p in D.points.get("gate", []) if p.get("cell") == cell]
    for g in sorted(_polys(bare), key=lambda q: -q.area)[:1]:
        if g.area < 150:
            continue
        gp = Point(gates[0]["x"], gates[0]["y"]) if gates else g.representative_point()
        entry = g.exterior.interpolate(g.exterior.project(gp))
        g_in = g.buffer(-1.0)
        verts = sorted(set(g.exterior.coords), key=lambda v: -math.hypot(v[0] - gp.x, v[1] - gp.y))
        for v in verts[1:]:                                        # the far end of the strip first
            d = np.array([v[0] - entry.x, v[1] - entry.y])
            ln = float(np.hypot(*d))
            if ln < 4:
                continue
            d /= ln
            pts, t, ran = [], 0.0, 0
            while t < min(ln, 12.0):
                p = (entry.x + d[0] * t, entry.y + d[1] * t)
                if g_in.contains(Point(*p)):
                    pts.append(p)
                    ran += 1
                elif ran:
                    break
                t += .8
            if len(pts) >= 5:
                _dpath(m, "soil", pts, TRACK_W, .10)
                break


# ------------------------------------------------------------------ place
def place(cell):
    sf = surfaces(cell)
    pav = sf.get("pavement")

    def spot(x, y, outward=0.0):
        """Nearest spot outside the traffic lanes; z on the terrain (+ kerb height on pavement)."""
        if R.in_lane(x, y, .3):
            q = R.push_out(x, y, .6)
            if q is None:
                return None
            x, y = q
        z = float(ground(x, y)) + (.13 if pav is not None and pav.contains(Point(x, y)) else 0.0)
        return x, y, z

    def street_side(bid, off=2.0):
        """(x, y, rot_road, rot_out) off metres outside the longest street-facing edge.
        rot_road = along the wall (things that stand parallel to it), rot_out = towards the street."""
        b = D.by_id[bid]
        ring = b["ring"]
        best = None
        for e in b["edges"]:
            if not e.get("road"):
                continue
            if best is None or e["len"] > best[0]:
                best = (e["len"], e)
        if best is None:
            e = b.main_edge()
            best = (e["len"], e)
        _, e = best
        i = e["i"]
        p, q = np.array(ring[i], float), np.array(ring[(i + 1) % len(ring)], float)
        L = float(np.hypot(*(q - p))) or 1
        u = (q - p) / L
        mid = (p + q) / 2
        n = np.array(e.get("normal") or [u[1], -u[0]], float)
        n = n / (np.linalg.norm(n) or 1)
        c = np.mean([np.array(pt, float) for pt in ring], 0)
        if float(np.dot(n, mid - c)) < 0:
            n = -n
        x, y = mid + n * off
        return x, y, math.degrees(math.atan2(u[1], u[0])), math.degrees(math.atan2(n[1], n[0]))

    # ---- containers + bench by the corner block of Сев. Калоян 63 (supermarket, post office)
    x, y, rot, rout = street_side("w1310916457", 2.2)
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for k, (dx, nm) in enumerate(((-1.1, "furniture/container"), (1.1, "furniture/container_green"))):
        s = spot(x + ca * dx, y + sa * dx)
        if s:
            yield nm, s[0], s[1], s[2], rot + (2 if k else -3), 1.0
    s = spot(x + ca * 5.0, y + sa * 5.0)
    if s:
        yield "furniture/bench_iron", s[0], s[1], s[2], rout, 1.0     # back to the block, facing the street

    # ---- bins and a bike rack by the restaurant "Да поседнем"
    x, y, rot, rout = street_side("w404480693", 1.6)
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    s = spot(x + ca * 2.2, y + sa * 2.2)
    if s:
        yield "furniture/bike_rack", s[0], s[1], s[2], rot, 1.0
    s = spot(x - ca * 2.4, y - sa * 2.4)
    if s:
        yield "furniture/bin_steel", s[0], s[1], s[2], rot + 20, 1.0

    # ---- a bin by the pharmacy in Десислава 14
    x, y, rot, rout = street_side("w170718697", 1.4)
    s = spot(x, y)
    if s:
        yield "furniture/bin_stone", s[0], s[1], s[2], rot, 1.0

    # ---- building blocks and a bag on the construction plot by the gate
    sf2 = surfaces(cell)
    for g in sorted(_polys(sf2.get("bare")), key=lambda q: -q.area)[:1]:
        if g.area < 150:
            continue
        r = rng(cell, "site")
        for _ in range(3):
            p = g.representative_point()
            for _ in range(8):
                q = Point(p.x + r.uniform(-6, 6), p.y + r.uniform(-6, 6))
                if g.buffer(-1.5).contains(q) and not R.in_lane(q.x, q.y, .5):
                    s = spot(q.x, q.y)
                    if s:
                        yield "furniture/block", s[0], s[1], s[2], r.uniform(0, 180), r.uniform(.8, 1.2)
                    break
        s = spot(*[float(v) for v in g.representative_point().coords[0]])
        if s:
            yield "furniture/trashbag", s[0], s[1], s[2], r.uniform(0, 360), 1.0