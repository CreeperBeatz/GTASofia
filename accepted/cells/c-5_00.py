"""Cell c-5_00: бул. Цар Борис III with the old village strip west of it, the chapel
Св. Пантелеймон, the industrial belt to the east and the Four Seasons Residence construction
site in the south. What the generic modules leave empty: worn paving from the pavement to the
village front doors, gravel drives to the sheds, front flower beds and clothes lines, the
chapel forecourt flower beds, the hoarding around the construction plots with its gravel
entrance from the lift gate, and a few cars parked on the service strip.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_W, PATH_DZ = 1.3, .11          # worn footpath: width, height above the terrain
DRIVE_W, DRIVE_DZ = 3.2, .08        # gravel driveway to a garage / shed
SOIL_DZ = .09
POLE_H = 2.3                        # clothes-line poles
HOARD_H = 2.1                       # construction hoarding panels
HOARD_COLS = ("#5d6a70", "#6a7377", "#77807d", "#59636a")
UTIL_KINDS = ("garage", "carport", "shed", "warehouse", "roof")
VILLA_KINDS = ("house", "yes")
CONSTR = ("landuse=construction",)


def _road_lines(cell):
    out = []
    for r in D.in_cell("roads", cell):
        pts = [p[:2] for p in r["pts"]]
        if len(pts) > 1: out.append((LineString(pts), r))
    return out


def _strip(a, b, w):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d))
    if L < 1e-6: return None
    n = np.array([-d[1], d[0]]) / L * w / 2
    return Polygon([a - n, b - n, b + n, a + n])


def _door(b, e):
    """Point on the road-facing edge where the front door / gate is."""
    r = rng(b.id, "door")
    ring = b.ring; i = e["i"]
    p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
    return p + (q - p) * (.38 + .24 * r.random())


def _fronts(cell):
    """(building, road-facing edge, nearest road line, width) for small buildings that face a street."""
    out = []
    roads = _road_lines(cell)
    if not roads: return out
    for b in D.in_cell("buildings", cell):
        if b.kind in ("industrial", "office", "retail", "commercial"): continue
        if (b.area or 0) > 430 or (b.levels or 0) > 4: continue
        E = [e for e in (b.edges or []) if e.get("road")]
        if not E: continue
        e = min(E, key=lambda e: e.get("road_dist", 99))
        if e.get("party", 0) > .5: continue
        p = np.asarray(b.ring[e["i"]], float)
        L, rec = min(roads, key=lambda t: t[0].distance(Point(p)))
        out.append((b, e, L, rec.get("width", 6.0) or 6.0))
    return out


def build(cell, m, lod):
    cb = cell_box(cell)
    fronts = _fronts(cell)
    others = [Polygon(b.ring).buffer(.4) for b in D.in_cell("buildings", cell)
              if b.kind not in ("garage", "carport", "shed")]
    for o in others: shapely.prepare(o)
    step = 2 if lod == 0 else 8

    # ---- front paths and gravel drives
    for b, e, L, w_road in fronts:
        r = rng(b.id, "door")
        d = _door(b, e)
        n = np.asarray(e["normal"], float)
        s = L.project(Point(d)); rp = np.array(L.interpolate(s).coords[0])
        t1 = float(np.hypot(*(d - rp))) - w_road / 2 - .35
        is_util = b.kind in UTIL_KINDS
        w, dz, mat, tmin = (DRIVE_W, DRIVE_DZ, "gravel", .8) if is_util else (PATH_W, PATH_DZ, "paving", 1.2)
        if t1 < tmin: continue
        g = _strip(d + n * .25, d + n * t1, w).intersection(cb)
        if g.is_empty or g.area < 1.0: continue
        if any(o.intersects(g) for o in others): continue
        m.drape(mat, g, dz, step)

    if lod == 0:
        inner = cb.buffer(-3)
        villas = [(b, e, L) for b, e, L, _ in fronts if b.kind in VILLA_KINDS and (b.area or 0) < 300]

        # ---- front flower beds beside some doors
        for b, e, L in villas:
            r = rng(b.id, "garden")
            if r.random() > .55: continue
            d = _door(b, e)
            n = np.asarray(e["normal"], float)
            t = np.array([-n[1], n[0]])
            c = d + n * 1.8 + t * (2.2 + r.random() * 2.5) * (1 if r.random() < .5 else -1)
            g = _strip(c - t * 1.4, c + t * 1.4, 1.5)
            if g is None or not inner.contains(g): continue
            if any(o.intersects(g) for o in others): continue
            m.drape("soil", g, SOIL_DZ, 2, "#8a7a62")

        # ---- clothes lines in the back yards
        for b, e, L in villas:
            r = rng(b.id, "line")
            if r.random() > .35: continue
            n = np.asarray(e["normal"], float)
            c0 = np.asarray(b.centre, float)
            c = c0 - n * (max(b.box) / 2 + 4.5 + r.random() * 3)
            if not cb.buffer(-5).contains(Point(c).buffer(3.2)): continue
            if any(o.distance(Point(c)) < 2.0 for o in others): continue
            if R.in_lane(c[0], c[1], 1.0): continue
            t = np.array([-n[1], n[0]])
            for sgn in (-1, 1):
                p = c + t * sgn * 2.4
                zb = ground(p[0], p[1]); top = zb + POLE_H; a = .05
                for (u0, v0), (u1, v1) in (((-a, -a), (a, -a)), ((a, -a), (a, a)), ((a, a), (-a, a)), ((-a, a), (-a, -a))):
                    m.quad("wood", (p[0] + u0, p[1] + v0, zb), (p[0] + u1, p[1] + v1, zb),
                           (p[0] + u1, p[1] + v1, top), (p[0] + u0, p[1] + v0, top))
            A, B = c - t * 2.4, c + t * 2.4
            for h in (2.18, 1.72):
                za, zb2 = ground(A[0], A[1]) + h, ground(B[0], B[1]) + h
                nn = np.array([t[1], -t[0]]) * .012
                m.quad("metal_dark", (A[0] - nn[0], A[1] - nn[1], za), (B[0] - nn[0], B[1] - nn[1], zb2),
                       (B[0] + nn[0], B[1] + nn[1], zb2 + .03), (A[0] + nn[0], A[1] + nn[1], za + .03))
                m.quad("metal_dark", (B[0] - nn[0], B[1] - nn[1], zb2), (A[0] - nn[0], A[1] - nn[1], za),
                       (B[0] + nn[0], B[1] + nn[1], za + .03), (B[0] + nn[0], B[1] + nn[1], zb2 + .03))

    # ---- construction hoarding around the plots, gate at the lift gate
    gates = [Point(p["x"], p["y"]) for p in D.points.get("lift_gate", []) if p["cell"] == cell]
    for a in D.in_cell("areas", cell):
        if a.get("kind") not in CONSTR or a.get("area", 0) < 800: continue
        ring = list(Polygon(a["ring"]).exterior.coords)[:-1]
        if len(ring) < 3: continue
        r = rng(a["id"], "hoard")
        for i in range(len(ring)):
            p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
            seg = LineString([p, q]).intersection(cb)
            if seg.is_empty: continue
            parts = getattr(seg, "geoms", [seg])
            for part in parts:
                cs = list(part.coords)
                if len(cs) < 2: continue
                mid = np.asarray(cs[len(cs) // 2], float)
                if any(Point(mid).distance(g) < 3.0 for g in gates): continue   # gate opening
                bad = False
                for k in range(0, len(cs), max(1, (len(cs) - 1) // 4)):
                    if R.in_lane(cs[k][0], cs[k][1], .5): bad = True; break
                if bad: continue
                for j in range(len(cs) - 1):
                    u, v = np.asarray(cs[j], float), np.asarray(cs[j + 1], float)
                    if float(np.hypot(*(v - u))) < .3: continue
                    z0 = min(ground(u[0], u[1]), ground(v[0], v[1])) - .1
                    col = r.choice(HOARD_COLS) if lod == 0 else HOARD_COLS[0]
                    n = np.array([-(v - u)[1], (v - u)[0]]); n /= max(np.hypot(*n), 1e-9)
                    for s in (1, -1):                          # panels both sides, 3 cm apart
                        off = n * .015 * s
                        m.quad("metal", (u[0] + off[0], u[1] + off[1], z0), (v[0] + off[0], v[1] + off[1], z0),
                               (v[0] + off[0], v[1] + off[1], z0 + HOARD_H), (u[0] + off[0], u[1] + off[1], z0 + HOARD_H),
                               color=col)

    # ---- gravel entrance from the road to the gate
    for gp in gates:
        roads = _road_lines(cell)
        if not roads: break
        L = min(roads, key=lambda t: t[0].distance(gp))[0]
        s = L.project(gp); rp = np.array(L.interpolate(s).coords[0])
        v = np.array([gp.x, gp.y]) - rp; dv = float(np.hypot(*v))
        if dv < 2 or dv > 60: continue
        end = np.array([gp.x, gp.y]) - v / dv * 2.0
        g = _strip(rp + v / dv * (min(dv, 60) * 0 + 1.0), end, 4.0).intersection(cb)
        if g.is_empty or g.area < 2: continue
        if any(o.intersects(g) for o in others): continue
        m.drape("gravel", g, .06, step)


def place(cell):
    """Chapel forecourt benches; a few cars on the service strip by the industrial belt."""
    cb = cell_box(cell).buffer(-6)
    S = surfaces(cell)
    r = rng(cell, "cars")

    # cars: sample the yard / bare ground, keep out of lanes and off the buildings
    ground_zones = [S[k] for k in ("yard", "bare") if S.get(k) is not None]
    bpoly = [Polygon(b.ring).buffer(1.5) for b in D.in_cell("buildings", cell)]
    for o in bpoly: shapely.prepare(o)
    kinds = ("punto", "logan", "hatch", "compact", "wagon", "saloon", "ducato", "vaz", "suzuki", "tucson")
    n = 0
    for z in ground_zones:
        if z.is_empty or n >= 6: continue
        x0, y0, x1, y1 = z.bounds
        for _ in range(40):
            if n >= 6: break
            x = r.uniform(x0, x1); y = r.uniform(y0, y1)
            p = Point(x, y)
            if not z.contains(p) or R.in_lane(x, y, 1.2): continue
            if any(o.covers(p) for o in bpoly): continue
            q = R.push_out(x, y, 1.0)
            if q is None or math.dist(q, (x, y)) > 3: continue
            if R.in_lane(q[0], q[1], 1.0): continue
            a = r.uniform(0, 180)
            zc = float(ground(q[0], q[1])) + .04
            if S.get("pavement") is not None and S["pavement"].contains(Point(q)): zc += .10
            yield "vehicles/" + kinds[r.randrange(len(kinds))], q[0], q[1], zc, a, 1.0
            n += 1

    # chapel forecourt: two benches facing the boulevard
    b = D.by_id.get("w364582277")
    if b is not None:
        E = [e for e in (b.edges or []) if e.get("road")]
        if E:
            e = min(E, key=lambda e: e.get("road_dist", 99))
            nrm = np.asarray(e["normal"], float)
            c = np.asarray(b.centre, float)
            t = np.array([-nrm[1], nrm[0]])
            for sgn in (-1, 1):
                p = c + nrm * 7.5 + t * sgn * 4.2
                if not cb.contains(Point(p).buffer(1.2)): continue
                if any(Polygon(bb.ring).buffer(.4).covers(Point(p)) for bb in D.in_cell("buildings", cell)): continue
                if R.in_lane(p[0], p[1], .5): continue
                z = float(ground(p[0], p[1]))
                if S.get("pavement") is not None and S["pavement"].contains(Point(p)): z += .13
                rot = math.degrees(math.atan2(-nrm[1], -nrm[0]))    # bench looks at the chapel
                yield "furniture/bench", p[0], p[1], z, rot, 1.0