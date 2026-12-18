"""c07_34 — the villa and garage neighbourhood south-east of Moderno predgradie.

Low rent villas of the 1920s–40s (Шабла, Мукден, Мъглиж) give way to 1960–90s
single-storey houses and a garage cooperative at the east edge.  The cell file
lays what the map does not carry: the gravel and asphalt drives from the
pavement to every front door, the gate posts and open leaves where a drive
meets a garden fence, clotheslines and soil plots in the yards, and a bench
or two under the street trees.

lod 0 only; lod 1 draws nothing (the drives read as texture from afar).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = 'c07_34'
CLEAR = 0.025          # every surface stands this much above what is under it
PAVE_Z = 0.13          # pavement surface height (carriageway.py KERB_TOP - 8 mm)
YARD_Z = 0.06          # highest yard patch (terrain.py DZ)
APRON_Z = 0.08         # terrain.py APRON_DZ
GATE_W = 3.0           # gate opening between the posts

# drive surfaces by era, muted
DRIVES = {
    'old':   (('gravel', .5), ('asphalt_old', .3), ('paving_slab', .2)),
    'new':   (('asphalt_old', .5), ('gravel', .25), ('paving_slab', .15), ('clinker', .1)),
}
# textured ground mats carry their own colour — tints only nudge them (light, may only darken)
TINT = {'gravel': ("#cfccc5", "#d9d6cf", "#c2bfb8", "#d3cec6"),
        'asphalt_old': ("#a8a6a2", "#b2afaa", "#9c9995", "#aca9a4"),
        'paving_slab': ("#c9c5bd", "#d6d2ca", "#bcb9b1", "#cec9c1"),
        'clinker': ("#9c6a52", "#a5715a", "#8f6250", "#a06a54")}   # clinker has no texture: full colour


def _polys(g):
    if g is None: return []
    if g.geom_type == 'Polygon': return [g]
    out = []
    for q in getattr(g, 'geoms', []): out += _polys(q)
    return out


def _chain_segments(segs):
    """Chain (p, q) segments into polylines by shared endpoints (barriers.py logic)."""
    ends = {}
    for i, (a, b) in enumerate(segs):
        ends.setdefault(a, []).append((i, b))
        ends.setdefault(b, []).append((i, a))
    used = [False] * len(segs)
    runs = []
    for i, (a, b) in enumerate(segs):
        if used[i]: continue
        used[i] = True
        run = [a, b]
        for which in (1, 0):
            while True:
                p = run[-1] if which else run[0]
                step = None
                for j, q in ends.get(p, ()):
                    if not used[j]:
                        step = (j, q); break
                if step is None: break
                j, q = step
                used[j] = True
                if which: run.append(q)
                else: run.insert(0, q)
        runs.append(run)
    return runs


def _main_edge(b):
    """The edge that faces the street (long, free, near a road) — building data has no entrances here."""
    e = [e for e in b['edges'] if e.get('party', 0) < .5] or b['edges']
    return max(e, key=lambda e: e['len'] * (2.2 if e.get('road_dist', 99) < 20 else 1.4 if 'road_dist' in e else 1))


def _garden_fences(cell, houses):
    """The pavement-side fence runs barriers.py will build for this cell (its own logic,
    copied so the drives know where a fence crosses them)."""
    sf = surfaces(cell)
    yards, pav = sf.get('yard'), sf.get('pavement')
    if yards is None or pav is None: return []
    hp = [Polygon(b['ring']) for b in houses]
    pb = pav.buffer(0.9)
    mapped = [LineString(l['pts']) for l in D.in_cell('lines', cell) if l['kind'].startswith('barrier')]
    accepted = []
    for y in _polys(yards):
        if y.geom_type != 'Polygon' or y.area < 60: continue
        if not any(y.distance(h) < 14 for h in hp): continue
        segs = []
        bds = y.boundary
        for bl in (bds.geoms if bds.geom_type == 'MultiLineString' else [bds]):
            if bl.geom_type != 'LineString': continue
            cs = list(bl.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                if LineString([p, q]).intersection(pb).length > 1.0:
                    segs.append((p, q))
        if not segs: continue
        for run in _chain_segments(segs):
            ls = LineString(run)
            if ls.length < 3: continue
            if any(ls.distance(mp) < 1.3 for mp in mapped): continue
            if any(ls.distance(acc) < 1.2 for acc in accepted): continue
            accepted.append(ls)
    return accepted


def _surface_z(pav, yrd, apron):
    """z above ground for a point: over the pavement / yard / apron / plain ground."""
    pv = pav is not None and not pav.is_empty
    yv = yrd is not None and not yrd.is_empty
    av = apron is not None and not apron.is_empty
    if pv: pav = pav.buffer(.05)
    if yv: yrd = yrd.buffer(.05)
    if av: apron = apron.buffer(.05)

    def z(xs, ys):
        xs, ys = np.asarray(xs, float), np.asarray(ys, float)
        base = np.full(len(xs), 0.06)
        if yv: base = np.where(shapely.contains_xy(yrd, xs, ys), YARD_Z, base)
        if av: base = np.where(shapely.contains_xy(apron, xs, ys), APRON_Z, base)
        if pv: base = np.where(shapely.contains_xy(pav, xs, ys), PAVE_Z, base)
        return ground(xs, ys) + base + CLEAR
    return z


def _gate(m, x, y, ang, side, r, cb, ok):
    """Posts and two leaves folded open into the yard, where a drive meets a fence."""
    gx, gy = math.cos(ang), math.sin(ang)
    for u in (-GATE_W / 2 - .07, GATE_W / 2 + .07):
        px, py = x + u * gx, y + u * gy
        if not cb.contains(Point(px, py)) or ok(px, py): continue
        m.box('concrete', (px, py, ground(px, py) + .62), (.14, .14, 1.55), math.degrees(ang), '#b2aea5', bottom=False)
    col = '#4d545a' if r.random() < .7 else '#6f5f4c'
    for u in (-GATE_W / 2, GATE_W / 2):
        hx, hy = x + u * gx, y + u * gy
        if not cb.contains(Point(hx, hy)) or ok(hx, hy): continue
        hz = ground(hx, hy)
        # leaf direction: from the hinge toward the middle, swung open into the yard
        toward = -u / abs(u) if u else 1.0                                # unit sign toward the middle
        la = ang + (0 if toward > 0 else math.pi) + side * math.radians(112)
        lx, ly = math.cos(la), math.sin(la)
        w = GATE_W / 2 - .08
        tipx, tipy = hx + lx * w, hy + ly * w
        if not cb.contains(Point(tipx, tipy)) or ok(tipx, tipy): continue
        for v in (.18, 1.12):
            m.tube('metal', [(hx, hy, hz + v), (tipx, tipy, ground(tipx, tipy) + v)], .02, 4, col)
        for t in (.25, .5, .75, 1.0):
            bx, by = hx + lx * w * t, hy + ly * w * t
            m.tube('metal', [(bx, by, ground(bx, by) + .18), (bx, by, ground(bx, by) + 1.12)], .016, 4, col)


def _clothesline(m, x0, y0, x1, y1):
    for px, py in ((x0, y0), (x1, y1)):
        m.tube('wood', [(px, py, ground(px, py) - .05), (px, py, ground(px, py) + 1.3)], .035, 5, '#8b765e')
    z0, z1 = ground(x0, y0) + 1.26, ground(x1, y1) + 1.26
    m.tube('plastic', [(x0, y0, z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - .13), (x1, y1, z1)], .011, 4, '#d8d6d0')


def _plot(m, cx, cy, ang):
    """Two tilled soil beds beside each other in a yard."""
    ca, sa = math.cos(ang), math.sin(ang)
    for k in (-.95, .95):
        ox, oy = cx - sa * k, cy + ca * k
        ring = [(ox + ca * u - sa * v, oy + sa * u + ca * v)
                for u, v in ((-2.4, -.5), (2.4, -.5), (2.4, .5), (-2.4, .5))]
        m.drape('soil', Polygon(ring), .085, 2)


def build(cell, m, lod):
    if lod: return
    sf = surfaces(cell)
    pav, yrd, bld = sf.get('pavement'), sf.get('yard'), sf.get('building')
    apron = bld.buffer(1.2) if bld is not None and not bld.is_empty else None
    zsurf = _surface_z(pav, yrd, apron)
    houses = [b for b in D.in_cell('buildings', cell) if b['kind'] == 'house']
    fences = _garden_fences(cell, houses)
    r = rng(cell, 'drives')
    cb = cell_box(cell).buffer(-.15)
    blds = []
    for b in D.in_cell('buildings', cell):
        g = Polygon(b['ring']).buffer(.25)
        shapely.prepare(g)
        blds.append(g)

    def hits_bld(x, y):
        return any(shapely.covers(g, Point(x, y)) for g in blds)

    yard_polys = [y for y in _polys(yrd) if y.geom_type == 'Polygon']
    n_drive = 0
    for b in houses:
        bid = b['id']
        rb = rng(bid, 'drive')
        e = _main_edge(b)
        if e is None or e.get('party', 0) > .5: continue
        if e.get('road_dist', 99) > 26: continue
        ring = b['ring']
        p0, p1 = ring[e['i']], ring[(e['i'] + 1) % len(ring)]
        door = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
        near = R.drivable_near(door[0], door[1], 45)
        if not near: continue
        q = min(near, key=lambda q: R.line(q).distance(Point(door)) - q['width'] / 2)
        ls = R.line(q)
        s = ls.project(Point(door))
        rp = ls.interpolate(s)
        dx, dy = door[0] - rp.x, door[1] - rp.y
        L = math.hypot(dx, dy)
        if L < 3: continue
        ux, uy = dx / L, dy / L
        px, py = -uy, ux                                   # across the drive
        start = (rp.x + ux * (q['width'] / 2 + .12), rp.y + uy * (q['width'] / 2 + .12))
        end = (door[0] - ux * .8, door[1] - uy * .8)          # stop short of the wall: the apron shows at the door
        w = 2.6 + rb.random() * .7
        hw = w / 2 + .15

        def clear(x, y):
            """the whole strip width at (x, y) must miss the house"""
            if bld is None: return True
            for sx, sy in ((px, py), (-px, -py)):
                if shapely.covers(bld.buffer(.4), Point(x + sx * hw, y + sy * hw)): return False
            return True

        pts = [start]
        if not clear(*start): continue
        for t, j in ((.34, rb.uniform(-1.1, 1.1)), (.67, rb.uniform(-1.1, 1.1))):
            x = start[0] + (end[0] - start[0]) * t + px * j
            y = start[1] + (end[1] - start[1]) * t + py * j
            if R.in_lane(x, y, 0): x -= px * j; y -= py * j
            if clear(x, y): pts.append((x, y))
        if clear(*end): pts.append(end)
        drive = LineString(pts)
        clip = drive.intersection(cb)
        mat, acc = None, 0.0
        mix = DRIVES['old' if (b.get('year_est') or 1970) < 1965 else 'new']
        u = rb.random()
        for name, wt in mix:
            acc += wt
            if u <= acc: mat = name; break
        mat = mat or mix[-1][0]
        col = TINT[mat][int(rb.random() * len(TINT[mat])) % len(TINT[mat])]
        for g in getattr(clip, 'geoms', [clip]):
            if g.geom_type == 'LineString' and g.length > 2.5:
                m.ribbon(mat, [tuple(c) for c in g.coords], w, zsurf, color=col)
        n_drive += 1
        # gate where a garden fence crosses the drive
        for fl in fences:
            hit = fl.intersection(drive)
            for g in getattr(hit, 'geoms', [hit]):
                if g.is_empty or g.geom_type != 'Point': continue
                if not cb.contains(g) or hits_bld(g.x, g.y): continue
                t = fl.project(g)
                a0 = fl.interpolate(max(0, t - .8)); a1 = fl.interpolate(min(fl.length, t + .8))
                fa = math.atan2(a1.y - a0.y, a1.x - a0.x)
                cx, cy = b['centre']
                side = 1 if ((a1.x - a0.x) * (cy - g.y) - (a1.y - a0.y) * (cx - g.x)) > 0 else -1
                _gate(m, g.x, g.y, fa, side, rng(bid, 'gate', round(g.x), round(g.y)), cb, hits_bld)
    # yard life: clotheslines and soil plots, in the rooms the houses actually have
    for b in houses:
        bid = b['id']
        ry = rng(bid, 'yard')
        hp = Polygon(b['ring'])
        yd = next((y for y in yard_polys if y.distance(hp) < 2), None)
        if yd is None: continue
        inner = yd.difference(hp.buffer(.6))
        if inner.is_empty or inner.area < 50: continue
        cx, cy = inner.representative_point().coords[0]
        if R.in_lane(cx, cy, .5) or (bld is not None and shapely.covers(bld, Point(cx, cy))): continue
        def off_bld(x, y):
            return bld is None or not shapely.covers(bld, Point(x, y))

        if ry.random() < .3:
            a = ry.uniform(0, math.pi)
            x0, y0 = cx - math.cos(a) * 3, cy - math.sin(a) * 3
            x1, y1 = cx + math.cos(a) * 3, cy + math.sin(a) * 3
            if (not (R.in_lane(x0, y0, .3) or R.in_lane(x1, y1, .3))
                    and cb.contains(Point(x0, y0)) and cb.contains(Point(x1, y1))
                    and off_bld(x0, y0) and off_bld(x1, y1)):
                _clothesline(m, x0, y0, x1, y1)
        elif ry.random() < .4:
            ang = rng(bid, 'plot').uniform(0, math.pi)
            ca, sa = math.cos(ang), math.sin(ang)
            ok = cb.contains(Point(cx, cy).buffer(3.0, quad_segs=4))
            for k in (-.95, .95):
                ox, oy = cx - sa * k, cy + ca * k
                for u, v in ((-2.4, -.5), (2.4, -.5), (2.4, .5), (-2.4, .5)):
                    if not off_bld(ox + ca * u - sa * v, oy + sa * u + ca * v): ok = False
            if ok:
                _plot(m, cx, cy, ang)
    m.notes.append(f'{cell}: {n_drive} drives')


def place(cell):
    """A bench under some street trees, bins by the garages — nothing the map already places."""
    sf = surfaces(cell)
    pav, bld = sf.get('pavement'), sf.get('building')
    cb = cell_box(cell)
    roads = [(shapely.LineString(r['pts']), r) for r in D.in_cell('roads', cell) if len(r['pts']) > 1]

    def road_face(x, y):
        best, bd = None, 1e18
        for g, _r in roads:
            q = nearest_points(Point(x, y), g)[1]
            d = (q.x - x) ** 2 + (q.y - y) ** 2
            if d < bd: bd, best = d, (q.x, q.y)
        if best is None: return 0.0
        return math.degrees(math.atan2(best[1] - y, best[0] - x))

    def free(x, y, gap=.5):
        if not cb.contains(Point(x, y)): return False
        if R.in_lane(x, y, gap): return False
        if bld is not None and shapely.covers(bld, Point(x, y)): return False
        return True

    n = 0
    for p in D.points.get('tree', []):
        if n >= 4: break
        if p['cell'] != cell: continue
        rr = rng(p['x'], p['y'], 'benchspot')
        if rr.random() > .3: continue
        a = rr.uniform(0, 2 * math.pi)
        bx, by = p['x'] + 1.9 * math.cos(a), p['y'] + 1.9 * math.sin(a)
        if not free(bx, by, .6): continue
        z = ground(bx, by) + (PAVE_Z if pav is not None and shapely.covers(pav, Point(bx, by)) else 0.0)
        yield 'furniture/bench', bx, by, z, road_face(bx, by) + rr.uniform(-6, 6), .95 + .12 * rr.random()
        n += 1
    # waste bins and a container where the garages and the transportation shed stand
    for tx, ty, name, gap in ((-211.2, 5227.6, 'furniture/bin_steel', 2.6),
                              (-281.3, 5331.4, 'furniture/bin_steel', 3.0),
                              (-209.0, 5225.0, 'furniture/container_green', 4.0)):
        rr = rng(tx, ty, 'bin')
        near = R.drivable_near(tx, ty, 40)
        if not near: continue
        q = min(near, key=lambda q: R.line(q).distance(Point(tx, ty)))
        ls = R.line(q); s = ls.project(Point(tx, ty)); rp = ls.interpolate(s)
        dx, dy = tx - rp.x, ty - rp.y
        L = math.hypot(dx, dy) or 1
        bx, by = tx + dx / L * gap, ty + dy / L * gap
        if not free(bx, by, .8): continue
        z = ground(bx, by) + (PAVE_Z if pav is not None and shapely.covers(pav, Point(bx, by)) else 0.0)
        yield name, bx, by, z, rr.uniform(0, 360), 1.0