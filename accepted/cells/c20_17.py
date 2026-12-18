"""c20_17 - courtyards and street life of the Alabin / Tsar Samuil / Bistritsa / Ivan Denkoglu
block in central Sofia. Pre-war courtyard blocks: worn gravel paths from the gates to the
yard doors, clothes lines strung between the poles, kitchen gardens fenced with low wire,
benches and bins at the gates, cafe terraces on the pavement (Grape Central, Parij, Avrasiya,
Kara Ivan, Roots), entrance slabs. Heights always from ground(x, y)."""
import math
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- named sizes (m) -------------------------------------------------------------
PATH_W = 1.15          # worn path half width
PATH_DZ = 0.09         # worn paths ride just above the yard ground (0.06)
SLAB_DZ = 0.10         # entrance slabs in the yard
TERR_DZ = 0.16         # cafe terrace paving, above the pavement (0.13)
POLE_H = 2.35          # clothes line poles
POLE_R = 0.045
WIRE_R = 0.012
FENCE_H = 0.95         # low wire fence of the kitchen gardens
GARD_W, GARD_L = 3.6, 5.2
TABLE_H, TABLE_R = 0.74, 0.36
CHAIR_S = 0.42
CLOTH = ["#9c5a4e", "#5c7482", "#d3ccba", "#75805e", "#87686e", "#bfae90"]
METAL_C = "#5f6266"        # aged galvanised iron: fence posts, wires, poles, table legs
CAFE_KINDS = ("amenity=cafe", "amenity=bar", "amenity=restaurant", "amenity=fast_food")


def _hs(bx):
    """Building footprints near the cell, whatever cell their centre lies in."""
    return [b.poly() for b in D.buildings if b.poly().intersects(bx)]


def _sf(cell):
    """{class: list of polygons} of the cell surfaces."""
    out = {}
    for k, v in surfaces(cell).items():
        out[k] = list(v.geoms) if hasattr(v, "geoms") else [v]
    return out


def _yards(sf, min_area=140):
    return sorted([g for g in sf.get("yard", []) if g.area >= min_area], key=lambda g: -g.area)


def _clear(x, y, hs, pad=0.35):
    """True where nothing is built and no car drives."""
    if R.in_lane(x, y, .2): return False
    p = Point(x, y)
    for g in hs:
        if g.buffer(pad).contains(p): return False
    return True


def _seg_clear(p, q, hs, pad=0.8, step=0.5):
    """True where the whole segment p->q avoids buildings, lanes and the cell edge."""
    n = max(2, int(math.dist(p, q) / step))
    return all(_clear(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n, hs, pad) for k in range(n + 1))


def _z(x, y, sf):
    """Prop standing height: pavement level on paving, on the ground elsewhere."""
    p = Point(x, y)
    for k in ("pavement", "path_paved", "steps"):
        for g in sf.get(k, []):
            if g.contains(p): return ground(x, y) + .13
    return ground(x, y) + .06


def _circle(x, y, r, n=10):
    return [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _edge_pt(b, edge, at):
    """Point at 'at' metres along outline edge k, plus its outward normal and tangent."""
    ed = next(e for e in b.edges if e["i"] == edge)
    i = edge
    p0, p1 = b.ring[i], b.ring[(i + 1) % len(b.ring)]
    t = at / max(1e-6, ed["len"])
    px, py = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
    L = max(1e-6, math.dist(p0, p1))
    return px, py, ed["normal"][0], ed["normal"][1], (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L


def _ring(gx, gy, ang, hw, hl):
    ca, sa = math.cos(ang), math.sin(ang)
    return [(gx + ca * u - sa * v, gy + sa * u + ca * v) for u, v in ((-hw, -hl), (hw, -hl), (hw, hl), (-hw, hl))]


def _gardens(cell, sf, hs, bx):
    """Kitchen gardens and clothes lines inside the big yards, same in build() and place().
    Every corner and every metre of every line must avoid buildings, lanes and the cell edge."""
    out = []
    for i, g in enumerate(_yards(sf, 300)):
        r = rng(cell, "garden%d" % i)
        c = g.representative_point()
        ang = r.uniform(0, math.pi)
        gx = c.x + math.cos(ang + 1.2) * r.uniform(2, 5)
        gy = c.y + math.sin(ang + 1.2) * r.uniform(2, 5)
        ring = _ring(gx, gy, ang, GARD_W / 2 + .3, GARD_L / 2 + .3)
        if bx.buffer(1.5).covers(shapely.MultiPoint(ring)) and all(_clear(x, y, hs, 1.2) for x, y in ring):
            out.append(("garden", gx, gy, ang))
        for k in range(2 if g.area > 900 else 1):
            la = ang + k * .22 + r.uniform(-.08, .08)     # near-parallel lines, not an X
            off = k * 2.8                                 # 2nd line 2.8 m to the side
            lx = c.x - math.sin(ang) * off
            ly = c.y + math.cos(ang) * off
            L = r.uniform(7.0, 11.0)
            dx, dy = math.cos(la), math.sin(la)
            p1 = (lx - dx * L / 2, ly - dy * L / 2)
            p2 = (lx + dx * L / 2, ly + dy * L / 2)
            if bx.buffer(1.0).covers(shapely.MultiPoint([p1, p2, (lx, ly)])) and _seg_clear(p1, p2, hs, .8):
                out.append(("line", lx, ly, la, L))
    return out


def build(cell, m, lod):
    sf = _sf(cell)
    bx = shapely.box(*D.cells[cell]["bounds"])
    hs = _hs(bx)
    paths = shapely.unary_union(sf.get("path_paved", []) + sf.get("pavement", []))

    # ---- worn gravel paths: stubs from the yard centre to the nearest pavement gate
    for i, g in enumerate(_yards(sf)):
        c = g.representative_point()
        q = nearest_points(c, paths)[1]
        if q.distance(c) < 3.0 or q.distance(g) > 6.0 or not bx.buffer(-1.0).covers(q):
            continue
        r = rng(cell, "path%d" % i)
        mid = ((c.x + q.x) / 2 + r.uniform(-1.5, 1.5), (c.y + q.y) / 2 + r.uniform(-1.5, 1.5))
        line = LineString([(c.x, c.y), mid, (q.x, q.y)]).buffer(PATH_W, cap_style=2).intersection(bx)
        for part in (line.geoms if hasattr(line, "geoms") else [line]):
            m.drape("gravel", part, PATH_DZ, 3.0)
    if lod > 0:
        return

    # ---- clothes lines and kitchen gardens in the yards
    for item in _gardens(cell, sf, hs, bx):
        if item[0] == "garden":
            _, gx, gy, ang = item
            ring = _ring(gx, gy, ang, GARD_W / 2, GARD_L / 2)
            m.drape("soil", shapely.Polygon(ring), 0.10, 2.0)
            per = []
            for i in range(4):
                p, q = ring[i], ring[(i + 1) % 4]
                n = max(1, int(math.dist(p, q) / 1.7))
                for k in range(n):
                    t = k / n
                    per.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
            z0 = ground(gx, gy)
            for x, y in per:
                m.box("metal_dark", (x, y, z0 + FENCE_H / 2), (.06, .06, FENCE_H), color=METAL_C)
            for h in (.45, .85):
                m.tube("metal_dark", [(x, y, z0 + h) for x, y in ring] + [(ring[0][0], ring[0][1], z0 + h)], WIRE_R, 4, color=METAL_C)
        else:
            _, lx, ly, la, L = item
            r = rng(lx, ly, "cl")
            dx, dy = math.cos(la), math.sin(la)
            p1 = (lx - dx * L / 2, ly - dy * L / 2)
            p2 = (lx + dx * L / 2, ly + dy * L / 2)
            if not (_clear(*p1, hs, 1.0) and _clear(*p2, hs, 1.0)):
                continue
            z1, z2 = ground(*p1), ground(*p2)
            for (x, y), z in ((p1, z1), (p2, z2)):
                m.tube("metal_dark", [(x, y, z), (x, y, z + POLE_H)], POLE_R, 6, color=METAL_C)
            mid = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2, (z1 + z2) / 2 + POLE_H - .12)
            m.tube("metal_dark", [(p1[0], p1[1], z1 + POLE_H), mid, (p2[0], p2[1], z2 + POLE_H)], WIRE_R, 4, color=METAL_C)
            for k in range(3):
                if r.random() < .45: continue
                t = .18 + .32 * k + r.uniform(-.05, .05)
                x = p1[0] + (p2[0] - p1[0]) * t
                y = p1[1] + (p2[1] - p1[1]) * t
                sag = .10 * math.sin(math.pi * t)
                z = z1 + (z2 - z1) * t + POLE_H - .14 - sag
                w = r.uniform(.4, .7); h = r.uniform(.6, 1.1)
                nx, ny = -dy * .07, dx * .07
                m.quad("fabric", (x - dx * w / 2, y - dy * w / 2, z), (x + dx * w / 2, y + dy * w / 2, z),
                       (x + dx * w / 2 + nx, y + dy * w / 2 + ny, z - h), (x - dx * w / 2 + nx, y - dy * w / 2 + ny, z - h),
                       color=r.choice(CLOTH))

    # ---- cafe terraces on the pavement where the data names a cafe or bar
    for b in D.in_cell("buildings", cell):
        terr = []                                                # one terrace per cluster of POIs, not per POI
        for p in b.pois:
            if p.get("kind") not in CAFE_KINDS: continue
            px, py, nx, ny, tx, ty = _edge_pt(b, p["edge"], p["at"])
            c0 = (px + nx * 1.5, py + ny * 1.5, nx, ny, tx, ty)
            for t in terr:
                if math.dist(t[0][:2], c0[:2]) < 6.5:
                    t.append(c0); break
            else:
                terr.append([c0])
        for group in terr:
            cx = sum(g[0] for g in group) / len(group)
            cy = sum(g[1] for g in group) / len(group)
            nx, ny, tx, ty = group[0][2], group[0][3], group[0][4], group[0][5]
            ring = [(cx + tx * u + nx * v, cy + ty * u + ny * v)
                    for u, v in ((-2.2, -1.0), (2.2, -1.0), (2.2, 1.0), (-2.2, 1.0))]
            if not (bx.buffer(1.0).covers(shapely.MultiPoint(ring))
                    and all(_clear(x, y, hs, .4) for x, y in ring)):
                continue
            m.drape("paving_slab", shapely.Polygon(ring), TERR_DZ, 2.0)
            z = ground(cx, cy) + TERR_DZ
            for off in (-1.1, 0.6):
                x, y = cx + tx * off, cy + ty * off
                m.tube("metal", [(x, y, z), (x, y, z + TABLE_H)], .035, 6, color=METAL_C)
                m.polygon("plastic", _circle(x, y, TABLE_R), z + TABLE_H, color="#b8b0a4")
                for s in (-1, 1):
                    sx, sy = x + nx * s * .62, y + ny * s * .62
                    if not _clear(sx, sy, hs, .35): continue
                    m.box("plastic", (sx, sy, z + .22), (CHAIR_S, CHAIR_S, .44),
                          rot=math.degrees(math.atan2(ty, tx)), color="#8d9a94")

    # ---- entrance slabs where the register names a staircase / door
    for b in D.in_cell("buildings", cell):
        for e in b.entrances or []:
            px, py, nx, ny, tx, ty = _edge_pt(b, e["edge"], e["at"])
            cx, cy = px + nx * .9, py + ny * .9
            ring = [(cx + tx * u + nx * v, cy + ty * u + ny * v)
                    for u, v in ((-1.2, -.8), (1.2, -.8), (1.2, .8), (-1.2, .8))]
            if not all(_clear(x, y, hs, .2) for x, y in ring): continue
            m.drape("paving_slab", shapely.Polygon(ring), SLAB_DZ, 2.0)


def place(cell):
    """Benches, bins and shrubs: the furniture the points do not carry."""
    sf = _sf(cell)
    bx = shapely.box(*D.cells[cell]["bounds"])
    hs = _hs(bx)
    r = rng(cell, "place")
    spots = [(2252, 1872), (2262, 1884), (2356, 1834), (2368, 1898), (2340, 1962), (2246, 1917), (2343, 1926)]
    for x, y in spots:
        if not _clear(x, y, hs, 0.5): continue
        yield "furniture/bench_iron", x, y, _z(x, y, sf), r.uniform(0, 360), .95 + .1 * r.random()
    for x, y in ((2246, 1866), (2362, 1846), (2374, 1908)):
        if not _clear(x, y, hs, 0.4): continue
        yield "furniture/bin_steel", x, y, ground(x, y) + .06, r.uniform(0, 360), 1.0
    for item in _gardens(cell, sf, hs, bx):
        if item[0] != "garden": continue
        _, gx, gy, ang = item
        rr = rng(gx, gy, "shrub")
        for k in range(3):
            x = gx + rr.uniform(-GARD_W / 2 + .5, GARD_W / 2 - .5)
            y = gy + rr.uniform(-GARD_L / 2 + .5, GARD_L / 2 - .5)
            if _clear(x, y, hs, 0.3):
                yield "trees/shrub", x, y, ground(x, y) + .06, rr.uniform(0, 360), rr.uniform(.8, 1.3)