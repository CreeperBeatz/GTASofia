"""c28_15 - the SW end of бул. Цар Освободител (№25-31) before the university.
Terraces at Franco's pizza and Бар Беше Лилавото, benches in the block courtyards,
benches on the boulevard pavement under the trees."""
import math
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R
from shapely.geometry import Point, Polygon

TOP = ["#c9c2b2", "#b7ab94", "#cfc8b8", "#b9ae96"]        # table tops, sun-faded plastic/wood
CHAIR = ["#8f9a94", "#a3aca6", "#b7b1a2", "#9aa5a0"]      # monobloc chairs
PARASOL = ["#a8503c", "#77855f", "#c2b28a", "#8a5a44"]    # faded terracotta, olive, sand
POLE = "#55524d"
TABLE_R, TABLE_H, SEAT_H = .37, .74, .44


def _z(cell, x, y):
    """Terrain height plus the surface's own dz, so nothing floats or sinks."""
    try:
        p = Point(x, y)
        for cls, dz in (("pavement", .13), ("path_paved", .13), ("steps", .13), ("path_unpaved", .02),
                        ("grass", .06), ("yard", .06), ("wood", .06), ("flowerbed", .06), ("parking", .0)):
            g = surfaces(cell).get(cls)
            if g is not None and g.contains(p): return ground(x, y) + dz
    except Exception:
        pass
    return ground(x, y) + .13


def _anchor(b, name):
    """(mx, my, ux, uy, nx, ny, L) at the middle of the wall that carries a named ground-floor POI.
    The ring winding is not always CCW, so the outward side is decided by leaving the building polygon."""
    for p in b.pois:
        if (p.get("name") or "") != name or p.get("edge") is None or p.get("at") is None: continue
        Rr = b.ring; P0, Q = Rr[p["edge"]], Rr[(p["edge"] + 1) % len(Rr)]
        L = math.dist(P0, Q)
        if L < 2: continue
        t = min(max(p["at"] / L, .12), .88)
        ux, uy = (Q[0] - P0[0]) / L, (Q[1] - P0[1]) / L
        mx, my = P0[0] + (Q[0] - P0[0]) * t, P0[1] + (Q[1] - P0[1]) * t
        poly = Polygon(Rr)
        for sg in (1, -1):
            if not poly.covers(Point(mx + uy * 3 * sg, my - ux * 3 * sg)): return mx, my, ux, uy, uy * sg, -ux * sg, L
        return None
    return None


def _chair(m, x, y, z, fx, fy, rot, color):
    """One monobloc-style chair: seat, back, centre pedestal. (fx, fy) = direction it faces."""
    m.box("plastic", (x, y, z + SEAT_H), (.42, .40, .05), rot, color, bottom=False)
    m.box("plastic", (x - fx * .19, y - fy * .19, z + SEAT_H + .21), (.42, .05, .40), rot, color)
    m.tube("metal_dark", [(x, y, z), (x, y, z + SEAT_H - .02)], .035, 6, POLE)


def _terrace(m, cell, bid, name, r, polys):
    b = D.by_id.get(bid)
    if not b: return
    a = _anchor(b, name)
    if not a: return
    mx, my, ux, uy, nx, ny, L = a
    box = cell_box(cell)
    def free(x, y, gap):
        return box.covers(Point(x, y)) and not any(p.covers(Point(x, y)) for p in polys) and not R.in_lane(x, y, gap)
    for off in (2.5, 3.3, 1.9):                      # first depth that stands on open pavement
        cx, cy = mx + nx * off, my + ny * off
        if free(cx, cy, .6): break
    else: return
    ntab = max(2, min(3, int((L - 3) / 3.2)))
    for i in range(ntab):
        s = (i - (ntab - 1) / 2) * 2.4
        tx, ty = cx + ux * s, cy + uy * s
        if not free(tx, ty, .5): continue
        tz = _z(cell, tx, ty)
        m.revolve("plastic", [(0, .0), (.27, .03), (.05, .08), (0, .08)], (tx, ty, tz), 8, POLE, smooth=False)
        m.tube("metal_dark", [(tx, ty, tz + .05), (tx, ty, tz + TABLE_H - .04)], .05, 6, POLE)
        m.revolve("plastic", [(0, TABLE_H - .04), (TABLE_R, TABLE_H - .04), (TABLE_R, TABLE_H), (0, TABLE_H)],
                  (tx, ty, tz), 10, r.choice(TOP), smooth=False)
        for sd in (-1, 1):                           # chairs face the table
            hx, hy = tx + nx * .78 * sd, ty + ny * .78 * sd
            if not free(hx, hy, .55): continue
            _chair(m, hx, hy, _z(cell, hx, hy), -nx * sd, -ny * sd,
                   math.degrees(math.atan2(ny * sd, nx * sd)), r.choice(CHAIR))
        if i == ntab // 2 and r.random() < .85:      # parasol through the middle table
            if all(free(tx + 1.35 * math.cos(t), ty + 1.35 * math.sin(t), .3)
                   for t in [k * math.pi / 4 for k in range(8)]):
                m.tube("metal_dark", [(tx, ty, tz), (tx, ty, tz + 2.4)], .03, 6, POLE)
                m.revolve("fabric", [(0, 2.45), (1.35, 2.0)], (tx, ty, tz), 8, r.choice(PARASOL), smooth=False)


def build(cell, m, lod):
    if lod: return                                    # terraces are near-view detail only
    polys = [Polygon(b.ring) for b in D.buildings if b.ring]
    for bid, name in (("w346983140", "Franco's pizza"), ("w346983140", "Бар Беше Лилавото")):
        _terrace(m, cell, bid, name, rng(bid, "terrace", name), polys)


def place(cell):
    """Courtyard benches and bins, plus a few benches on the wide boulevard pavement."""
    for b in D.in_cell("buildings", cell):
        if not (b.levels or 0) >= 4 or not b.holes: continue
        h = max(b.holes, key=len)
        poly = Polygon(h)
        if poly.area < 60: continue
        cx, cy = poly.centroid.x, poly.centroid.y
        r = rng(b.id, "court")
        for k in range(r.randint(2, 3)):
            px, py = cx + r.uniform(-10, 10), cy + r.uniform(-10, 10)
            if not poly.contains(Point(px, py)) or R.in_lane(px, py, .6): continue
            rot = math.degrees(math.atan2(cy - py, cx - px))
            yield "furniture/bench_iron", px, py, _z(cell, px, py), rot, 1.0
            if k == 0:
                yield "furniture/bin_steel", px + r.uniform(-1.5, 1.5), py + r.uniform(-1.5, 1.5), \
                      _z(cell, px, py), r.uniform(0, 360), 1.0
    # benches under the plane trees on the boulevard, both pavements
    for sgn in (1, -1):
        for i, t in enumerate((.15, .38, .62, .85)):
            x, y = 3995 - 70 * t + sgn * 10.5, 1470 + 75 * t + sgn * 12
            px, py = x + sgn * 6, y - sgn * 5.5
            if R.in_lane(px, py, .8): continue
            r = rng("boul", i, sgn)
            yield "furniture/bench_iron", px, py, _z(cell, px, py), math.degrees(math.atan2(-sgn * 6, sgn * 5.5)) + 180, 1.0