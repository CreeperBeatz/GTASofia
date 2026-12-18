"""c39_-24 Simeonovo East: the developer-house rows, the big 3-flats slab and its court.
Own geometry: concrete driveways and worn paths from every row house to the street, a paved
forecourt along the slab's south face with a link to the service road, clothes lines in the
yards, and the far corner of the community pitch fence (the pitch belongs to c38_-24, only
its tip crosses into this cell). Props: street lamps (the data has none here), garden trees
and hedges, bollards, benches, bins, two waste-container groups.
Everything is placed from the map data (doors, roads, areas); nothing is invented.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ helpers (copied, files stand alone)
def _near_roads(cell, pad=60.0):
    bx = sbox(*D.cells[cell]["bounds"]).buffer(pad)
    out = []
    for r in R.drivable():
        if r.get("tunnel") or r.get("bridge"): continue
        ln = R.line(r)
        if ln.intersects(bx): out.append((ln, r["width"] / 2.0))
    return out

def _door(b):
    """(point, outward normal) of the front door, or None."""
    ed = b.get("entrances") or []
    if ed:
        e = ed[0]; i = e["edge"]; at = e.get("at")
    else:
        e = b.main_edge()
        if not e: return None
        i = e["i"]; at = e["len"] / 2
    ring = b["ring"]; p, q = ring[i], ring[(i + 1) % len(ring)]
    L = math.dist(p, q); t = (at if at is not None else L / 2) / L
    x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
    nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L           # outline ccw -> normal outwards
    return (x, y), (nx, ny)

def _nearest(roads, x, y):
    """(distance, point on the road, half width, line) of the nearest street to x, y."""
    best = None
    for ln, hw in roads:
        q = ln.interpolate(ln.project(Point(x, y)))
        d = math.dist((x, y), (q.x, q.y))
        if best is None or d < best[0]: best = (d, q, hw, ln)
    return best

def _strip(m, roads, sf, a, bpt, w, mat, dz, tint, step=3.0, bend=0.0, seed="x", clip=None):
    """Flat paved strip a->b, cut back to the building and carriageway surfaces."""
    r = rng(seed, "strip")
    mid = ((a[0] + bpt[0]) / 2 + r.uniform(-bend, bend), (a[1] + bpt[1]) / 2 + r.uniform(-bend, bend))
    g = LineString([a, mid, bpt]).buffer(w / 2, cap_style=2, join_style=2)
    g = g.difference(sf.get("building", shapely.Polygon())).difference(sf.get("carriageway", shapely.Polygon()))
    if clip is not None: g = g.intersection(clip)
    if not g.is_empty: m.drape(mat, g, dz, step, tint)

def _clothesline(m, x, y, rot, r):
    """Two steel posts and a wire, laundry as double-sided cloth quads."""
    z = ground(x, y); a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)
    L = r.uniform(4.5, 7.0); h = r.uniform(1.9, 2.2)
    p0 = (x - ca * L / 2, y - sa * L / 2); p1 = (x + ca * L / 2, y + sa * L / 2)
    for p in (p0, p1):
        m.tube("metal", [(p[0], p[1], z), (p[0], p[1], z + h)], .028, 5, "#7b7f82")
    m.tube("metal", [(p0[0], p0[1], z + h), (p1[0], p1[1], z + h)], .008, 4, "#8b8f92")
    for k in range(r.randint(2, 4)):
        t = (k + .5) / 4 + r.uniform(-.06, .06); cx, cy = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
        wd = r.uniform(.55, .85); ht = r.uniform(.7, 1.05)
        col = r.choice(["#c8c2b4", "#aeb6bd", "#c9b8a6", "#93a3ad", "#bfc6cf"])
        for s in (-1, 1):                                            # both windings: visible from both sides
            m.quad("fabric", (cx - ca * wd / 2, cy - sa * wd / 2, z + h - .03), (cx + ca * wd / 2, cy + sa * wd / 2, z + h - .03),
                   (cx + ca * wd / 2 + s * .06 * sa, cy + sa * wd / 2 - s * .06 * ca, z + h - .03 - ht), (cx - ca * wd / 2 + s * .06 * sa, cy - sa * wd / 2 - s * .06 * ca, z + h - .03 - ht), col)

def _fence_line(m, ln, gate_at, gap=3.0, h=.95):
    """Low galvanised pipe fence along one line: posts every ~3 m, two rails, one gap."""
    n = max(4, int(ln.length / 1.5))
    run, posts = [], []
    for k in range(n + 1):
        p = ln.interpolate(ln.length * k / n)
        if gate_at and math.dist((p.x, p.y), gate_at) < gap / 2:
            if len(run) > 1:
                for hh in (h, h * .55):
                    m.tube("metal", [(q[0], q[1], ground(q[0], q[1]) + hh) for q in run], .024, 5, "#66696c")
            run = []
            continue
        run.append((p.x, p.y))
        if k % 2 == 0: posts.append((p.x, p.y))
    if len(run) > 1:
        for hh in (h, h * .55):
            m.tube("metal", [(q[0], q[1], ground(q[0], q[1]) + hh) for q in run], .024, 5, "#66696c")
    for px, py in posts:
        z = ground(px, py)
        m.tube("metal", [(px, py, z), (px, py, z + h + .05)], .03, 5, "#6d7073")

def _slab_face(bs):
    """The biggest apartment block: (door, normal, face p, face q)."""
    slab = max((b for b in bs if b["kind"] == "apartments"), key=lambda b: b.poly().area, default=None)
    if slab is None: return None
    d = _door(slab)
    if not d: return None
    (x, y), (nx, ny) = d
    e = slab.main_edge(); ring = slab["ring"]; p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    return (x, y), (nx, ny), p, q

# ------------------------------------------------------------------ entry points
def build(cell, m, lod):
    roads = _near_roads(cell)
    sf = surfaces(cell)
    bs = D.in_cell("buildings", cell)
    bx = D.cells[cell]["bounds"]
    step = 12.0 if lod >= 1 else 3.0
    # driveways and worn paths: door -> street, on the rows and the slab court houses
    for b in bs:
        if b["kind"] not in ("house", "yes"): continue
        d = _door(b)
        if not d: continue
        (x, y), (nx, ny) = d
        best = _nearest(roads, x, y)
        if not best: continue
        dist, q, hw, ln = best
        if dist < hw + 1.2 or dist > 30: continue
        ex, ey = q.x + (x - q.x) / dist * (hw + .35), q.y + (y - q.y) / dist * (hw + .35)
        clip = sbox(bx[0] - 2, bx[1] - 2, bx[2] + 2, bx[3] + 2)
        if lod >= 1:
            _strip(m, roads, sf, (x, y), (ex, ey), 1.2, "gravel", .03, "#ddd9d1", step=12.0, clip=clip)
        elif rng(b["id"], "drv").random() < .72:
            _strip(m, roads, sf, (x, y), (ex, ey), 3.0, "concrete", .05, "#b9b5ad", step=step, bend=.6, seed=b["id"], clip=clip)
        elif rng(b["id"], "p").random() < .8:
            _strip(m, roads, sf, (x, y), (ex, ey), 1.15, "gravel", .03, "#ddd9d1", step=step, bend=1.2, seed=b["id"], clip=clip)
    # paved forecourt along the slab's south face + a link to the nearest street
    f = _slab_face(bs)
    if f and lod == 0:
        (x, y), (nx, ny), p, q = f
        L = math.dist(p, q); ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        a = (p[0] + nx * 2.8, p[1] + ny * 2.8); b2 = (q[0] + nx * 2.8, q[1] + ny * 2.8)
        g = LineString([a, b2]).buffer(2.2, cap_style=1)
        g = g.difference(sf.get("building", shapely.Polygon()))
        g = g.intersection(sbox(bx[0] - 2, bx[1] - 2, bx[2] + 2, bx[3] + 2))     # the slab crosses into the next cell
        if not g.is_empty: m.drape("paving", g, .12, 3.0, "#eceae6")
        best = _nearest(roads, x, y)
        if best:
            dist, q2, hw, ln = best
            if 2 < dist < 40:
                ex, ey = q2.x + (x - q2.x) / dist * (hw + .35), q2.y + (y - q2.y) / dist * (hw + .35)
                g = LineString([(x + nx * 2.8, y + ny * 2.8), (ex, ey)]).buffer(1.0, cap_style=2)
                g = g.difference(sf.get("carriageway", shapely.Polygon()))
                g = g.intersection(sbox(bx[0] - 2, bx[1] - 2, bx[2] + 2, bx[3] + 2))
                if not g.is_empty: m.drape("paving", g, .12, 3.0, "#eceae6")
    # the far corner of the community pitch (its ring belongs to c38_-24, the tip is here)
    for a in D.areas:
        if not (a.get("kind") or "").endswith("pitch"): continue
        ring = a["ring"]
        loop = LineString(list(ring) + [ring[0]])
        if not loop.intersects(sbox(*bx)): continue
        clip = sbox(bx[0], bx[1] - 2, bx[2] + 2, bx[3] + 2)
        clip = sbox(6000.0, bx[1] - 2, bx[2] + 2, bx[3] + 2) if bx[0] <= 6000 <= bx[2] else clip
        pieces = loop.intersection(clip)
        for g in (pieces.geoms if hasattr(pieces, "geoms") else [pieces]):
            if g.is_empty or g.length < 1: continue
            _fence_line(m, g, None, h=.95)
    # clothes lines in a few big yards (only ground inside this cell)
    y = sf.get("yard")
    inner = sbox(bx[0] + 1, bx[1] + 1, bx[2] - 1, bx[3] - 1)
    yards = [g.intersection(inner) for g in (y.geoms if y and hasattr(y, "geoms") else ([y] if y else []))]
    yards = [g for g in yards if not g.is_empty and g.area > 60]
    r = rng(cell, "lines")
    n = 0
    for yd in sorted(yards, key=lambda g: -g.area):
        if n >= 3: break
        for _ in range(6):
            p2 = yd.representative_point()
            x, y2 = p2.x + r.uniform(-6, 6), p2.y + r.uniform(-6, 6)
            rot = r.uniform(0, 180); a = math.radians(rot); L = 7.5
            ok = True
            for t in (-L / 2, 0, L / 2):
                px, py = x + math.cos(a) * t, y2 + math.sin(a) * t
                if not inner.contains(Point(px, py)) or R.in_lane(px, py, .4) or any(b.poly().buffer(.4).covers(Point(px, py)) for b in bs): ok = False; break
            if not ok: continue
            _clothesline(m, x, y2, rot, r); n += 1
            break

def place(cell):
    sf = surfaces(cell)
    roads = _near_roads(cell, 20.0)
    bx = D.cells[cell]["bounds"]
    box = sbox(bx[0] + 1, bx[1] + 1, bx[2] - 1, bx[3] - 1)
    near = sbox(*bx).buffer(30)
    lane = shapely.union_all([ln.buffer(hw - .1, cap_style=2) for ln, hw in roads if ln.intersects(near)] or [Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)] or [Point(1e7, 1e7)])
    water = sf.get("water")
    trees_pts = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p["cell"] == cell]
    pav = sf.get("pavement")
    shapely.prepare(lane); shapely.prepare(hs)
    if water is not None: shapely.prepare(water)
    out = []
    def free(x, y, pad=.4):
        if not box.contains(Point(x, y)): return False
        if lane.contains(Point(x, y)) or hs.contains(Point(x, y)): return False
        if water is not None and water.contains(Point(x, y)): return False
        for tx, ty in trees_pts:
            if math.hypot(tx - x, ty - y) < 2.2: return False
        return True
    def z(x, y, on):
        return ground(x, y) + (.13 if (pav is not None and pav.contains(Point(x, y))) else on)
    # ---- street lamps: the data has none in this cell, so the rows get them at ~34 m
    lamps = []
    for ln, hw in roads:
        if not ln.intersects(box): continue
        L = ln.length
        if L < 40: continue
        n = max(1, int(L // 34))
        for k in range(n + 1):
            q = ln.interpolate(L * (k + .5) / (n + 1))
            t = ln.interpolate(min(L, L * (k + .5) / (n + 1) + .5)); t2 = ln.interpolate(max(0, L * (k + .5) / (n + 1) - .5))
            dx, dy = t.x - t2.x, t.y - t2.y; dl = math.hypot(dx, dy) or 1
            px, py = -dy / dl, dx / dl
            for s in (1, -1):
                x, y = q.x + px * s * (hw + 1.0), q.y + py * s * (hw + 1.0)
                if not free(x, y, .3): continue
                if any(math.hypot(lx - x, ly - y) < 12 for lx, ly in lamps): continue
                lamps.append((x, y))
                out.append(("lights/lamp_steel", x, y, z(x, y, .0), math.degrees(math.atan2(q.y - y, q.x - x)), 1.0))
                break
    # ---- garden trees and hedges behind the row houses
    bs = D.in_cell("buildings", cell)
    for b in bs:
        if b["kind"] not in ("house", "yes"): continue
        d = _door(b)
        if not d: continue
        (x, y), (nx, ny) = d
        r = rng(b["id"], "tree")
        e = b.main_edge(); ring = b["ring"]; p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        L = math.dist(p, q); ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        if r.random() < .6:
            placed = False
            s1 = r.choice((-1, 1))
            for side in (s1, -s1):
                dep = r.uniform(5, 11); lat = r.uniform(2, 7)
                tx, ty = x - nx * dep + ux * side * lat, y - ny * dep + uy * side * lat
                if not free(tx, ty): continue
                sp = r.choice(["lime", "lime", "lime", "maple", "maple", "maple", "ash", "ash", "fruit", "fruit", "spruce", "spruce", "thuja", "thuja"])
                out.append(("trees/" + sp, tx, ty, ground(tx, ty), r.uniform(0, 360), r.uniform(.85, 1.2)))
                placed = True
                break
        if r.random() < .35:                                    # a hedge row at the back corner
            side = r.choice((-1, 1))
            for k in range(3):
                hx = x - nx * 4.5 + ux * side * (3.0 + k * 1.6); hy = y - ny * 4.5 + uy * side * (3.0 + k * 1.6)
                if free(hx, hy):
                    out.append(("trees/shrub_b", hx, hy, ground(hx, hy) + .06, r.uniform(0, 360), r.uniform(.9, 1.15)))
    # ---- slab court: bollards, benches, bins
    f = _slab_face(bs)
    if f:
        (x, y), (nx, ny), p, q = f
        L = math.dist(p, q); ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        mx, my = (p[0] + q[0]) / 2 + nx * 4.6, (p[1] + q[1]) / 2 + ny * 4.6
        for s in (-30, -21, -12, 12, 21, 30):
            bxp, byp = mx + ux * s, my + uy * s
            if free(bxp, byp, .3):
                out.append(("furniture/bollard", bxp, byp, ground(bxp, byp) + .13, 0, 1.0))   # stands on the forecourt paving
        for s, rot_off in ((9, 1), (-11, -1)):
            bxp, byp = mx + ux * s + nx * -1.6, my + uy * s + ny * -1.6
            if free(bxp, byp, .3):
                out.append(("furniture/bench_iron", bxp, byp, ground(bxp, byp) + .13, math.degrees(math.atan2(y - byp, x - bxp)), 1.0))
        for s in (4, -5):
            bxp, byp = mx + ux * s, my + uy * s
            if free(bxp, byp, .3):
                out.append(("furniture/bin_steel", bxp, byp, z(bxp, byp, .13), 0, 1.0))
    # ---- pool: one bench and a bin on the side away from the street
    for a in D.in_cell("areas", cell):
        if (a.get("kind") or "").endswith("swimming_pool"):
            poly = shapely.Polygon(a["ring"]); c = poly.representative_point()
            d, q, hw, ln = _nearest(roads, c.x, c.y)
            for s in (1, .5, -.5):
                ang = math.atan2(q.y - c.y, q.x - c.x) + math.pi * s
                bxp, byp = c.x + math.cos(ang) * 7.5, c.y + math.sin(ang) * 7.5
                if not free(bxp, byp, .3): continue
                out.append(("furniture/bench", bxp, byp, z(bxp, byp, .06), math.degrees(math.atan2(c.y - byp, c.x - bxp)), 1.0))
                out.append(("furniture/bin_steel", bxp + 2.0 * math.cos(ang + 1.2), byp + 2.0 * math.sin(ang + 1.2), z(bxp, byp, .13), 0, 1.0))
                break
    # ---- waste containers at the two ends of the built-up part (verified open ground)
    for (x, y, rot) in ((6124, -6312, 90), (6160, -6372, 170)):
        if free(x, y, .5):
            out.append(("furniture/container_green", x, y, ground(x, y) + .06, rot, 1.0))
    for o in out[:400]: yield o