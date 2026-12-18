"""c38_-24 Simeonovo East: villa streets, the community pitch and pool, the wood edge.
Own geometry: worn gravel paths from doors to the street, low pipe fence round the pitch
(clipped at the cell border x=6000, the far corner is fenced by c39_-24), clothes lines in
the big yards, a worn link from the pitch gate to the street. Props: benches by the pitch,
pool and wood, bins by the shop and the pitch, two waste-container groups.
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

def _path(m, cell, roads, sf, b, w, mat, dz, tint, step=4.0, bend=True):
    """Worn strip from the front door to the edge of the nearest street."""
    d = _door(b)
    if not d: return
    (x, y), (nx, ny) = d
    best = _nearest(roads, x, y)
    if not best: return
    dist, q, hw, ln = best
    if dist < hw + 1.5 or dist > 34: return
    ex, ey = q.x + (x - q.x) / dist * (hw + .35), q.y + (y - q.y) / dist * (hw + .35)
    r = rng(b["id"], "path")
    mid = ((x + ex) / 2 + (nx * r.uniform(-1.2, 1.2) if bend else 0), (y + ey) / 2 + (ny * r.uniform(-1.2, 1.2) if bend else 0))
    g = LineString([(x, y), mid, (ex, ey)]).buffer(w / 2, cap_style=2, join_style=2)
    g = g.difference(sf.get("building", shapely.Polygon())).difference(sf.get("carriageway", shapely.Polygon()))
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

# ------------------------------------------------------------------ entry points
def build(cell, m, lod):
    roads = _near_roads(cell)
    sf = surfaces(cell)
    bs = D.in_cell("buildings", cell)
    if lod >= 1:
        # far away: only the worn paths, coarse
        for b in bs:
            if b["kind"] in ("house", "yes") and rng(b["id"], "p").random() < .5:
                _path(m, cell, roads, sf, b, 1.1, "gravel", .03, "#dcd8d0", step=12.0, bend=False)
        return
    # worn gravel paths door -> street, on most houses
    for b in bs:
        if b["kind"] in ("house", "yes", "retail") and rng(b["id"], "p").random() < .62:
            _path(m, cell, roads, sf, b, 1.15, "gravel", .03, "#d8d4cb")
    # the community pitch: low pipe fence, gate towards the nearest street.
    # The pitch ring pokes 5 m over the cell border at x=6000; fence only our side,
    # c39_-24 fences the far corner (same line, shared endpoints, no overlap).
    for a in D.in_cell("areas", cell):
        if (a.get("kind") or "").endswith("pitch"):
            ring = a["ring"]
            loop = LineString(list(ring) + [ring[0]])
            best = None
            for ln, hw in roads:
                for p in ring:
                    d = ln.project(Point(*p)); q = ln.interpolate(d)
                    if best is None or math.dist(p, (q.x, q.y)) < best[0]: best = (math.dist(p, (q.x, q.y)), q.x, q.y)
            gap = (best[1], best[2]) if best else ring[0]
            clip = sbox(D.cells[cell]["bounds"][0] - 2, D.cells[cell]["bounds"][1] - 2, 6000.0, D.cells[cell]["bounds"][3] + 2)
            pieces = loop.intersection(clip)
            for g in (pieces.geoms if hasattr(pieces, "geoms") else [pieces]):
                if g.is_empty or g.length < 1: continue
                _fence_line(m, g, gap, gap=3.2, h=.95)
            # worn link from the gate to the street
            if best and roads:
                ln, hw = min(roads, key=lambda t: LineString(t[0]).distance(Point(gap)))
                q = ln.interpolate(ln.project(Point(gap)))
                dist = math.dist(gap, (q.x, q.y))
                if 2 < dist < 30:
                    ex = q.x + (gap[0] - q.x) / dist * (hw + .35)
                    ey = q.y + (gap[1] - q.y) / dist * (hw + .35)
                    g = LineString([gap, (ex, ey)]).buffer(.6, cap_style=2)
                    g = g.difference(sf.get("carriageway", shapely.Polygon()))
                    if not g.is_empty: m.drape("gravel", g, .03, 4.0, "#d8d4cb")
    # clothes lines in a few big yards
    y = sf.get("yard")
    yards = [g for g in (y.geoms if y and hasattr(y, "geoms") else ([y] if y else [])) if g.area > 60]
    r = rng(cell, "lines")
    n = 0
    for yd in sorted(yards, key=lambda g: -g.area):
        if n >= 4: break
        for _ in range(6):
            p = yd.representative_point()
            x, y2 = p.x + r.uniform(-6, 6), p.y + r.uniform(-6, 6)
            rot = r.uniform(0, 180); a = math.radians(rot); L = 7.5
            ok = True
            for t in (-L / 2, 0, L / 2):
                px, py = x + math.cos(a) * t, y2 + math.sin(a) * t
                if R.in_lane(px, py, .4) or any(b.poly().buffer(.4).covers(Point(px, py)) for b in bs): ok = False; break
            if not ok: continue
            _clothesline(m, x, y2, rot, r); n += 1
            break

def place(cell):
    sf = surfaces(cell)
    roads = _near_roads(cell)
    bs = D.in_cell("buildings", cell)
    water = sf.get("water")
    # benches: two along the pitch edge nearest the street, facing the pitch
    for a in D.in_cell("areas", cell):
        k = a.get("kind") or ""
        if k.endswith("pitch"):
            poly = shapely.Polygon(a["ring"]); c = poly.representative_point()
            ring = list(a["ring"]) + [a["ring"][0]]
            got = 0
            for i in range(len(ring) - 1):
                if got >= 2: break
                p, q = ring[i], ring[i + 1]
                if max(p[0], q[0]) > 5999: continue          # the corner over the border is c39's
                mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
                ex, ey = mx - c.x, my - c.y                     # outward
                L = math.hypot(ex, ey) or 1
                bx, by = mx + ex / L * 2.3, my + ey / L * 2.3
                if R.in_lane(bx, by, .5) or any(b.poly().buffer(.5).covers(Point(bx, by)) for b in bs): continue
                got += 1
                yield "furniture/bench_iron", bx, by, ground(bx, by) + .06, math.degrees(math.atan2(c.y - by, c.x - bx)), 1.0
            # bin between the gate side of the fence and the street
            best = None
            for ln, hw in roads:
                for p in a["ring"]:
                    d = ln.project(Point(*p)); qq = ln.interpolate(d)
                    if best is None or math.dist(p, (qq.x, qq.y)) < best[0]: best = (math.dist(p, (qq.x, qq.y)), qq.x, qq.y)
            if best:
                gx, gy = min(a["ring"], key=lambda p: math.dist(p, (best[1], best[2])))
                ex, ey = gx - c.x, gy - c.y                          # outward, towards the street
                Le = math.hypot(ex, ey) or 1
                for t in (1.3, .9, 1.8):
                    tx, ty = gx + ex / Le * t, gy + ey / Le * t
                    if not R.in_lane(tx, ty, .5):
                        yield "furniture/bin_steel", tx, ty, ground(tx, ty) + .13, 0, 1.0
                        break
        if k.endswith("swimming_pool"):
            poly = shapely.Polygon(a["ring"]); p = poly.representative_point()
            d, q, hw, ln = _nearest(roads, p.x, p.y)
            for s in (1, .5, -.5):                              # away from the street, then flanks
                ang = math.atan2(q.y - p.y, q.x - p.x) + math.pi * s
                bx, by = p.x + math.cos(ang) * 7.5, p.y + math.sin(ang) * 7.5
                if not R.in_lane(bx, by, .5) and not any(b.poly().buffer(.5).covers(Point(bx, by)) for b in bs):
                    yield "furniture/bench", bx, by, ground(bx, by) + .06, math.degrees(math.atan2(p.y - by, p.x - bx)), 1.0
                    break
        if k == "natural=wood":
            p = shapely.Polygon(a["ring"]).representative_point()
            bx, by = p.x, p.y
            if not R.in_lane(bx, by, .5):
                yield "furniture/bench", bx, by, ground(bx, by) + .06, rng(cell, "woodbench").uniform(0, 360), 1.0
    # bins by the little shop on the corner street
    for b in bs:
        if b["kind"] == "retail":
            d = _door(b)
            if d:
                (x, y), (nx, ny) = d
                for rad in (2.0, 3.0, 4.0):                          # the shop door opens onto the road: look round it
                    for k in range(8):
                        a = math.radians(k * 45)
                        bx, by = x + math.cos(a) * rad, y + math.sin(a) * rad
                        if not R.in_lane(bx, by, .4) and not any(bb.poly().buffer(.3).covers(Point(bx, by)) for bb in bs):
                            yield "furniture/bin_steel", bx, by, ground(bx, by) + .13, 0, 1.0
                            break
                    else:
                        continue
                    break
    # waste containers at the two ends of the built-up part (verified open ground)
    for (x, y, rot) in ((5816, -6308, 20), (5940, -6308, 65)):
        if not R.in_lane(x, y, .5) and not any(b.poly().buffer(.5).covers(Point(x, y)) for b in bs):
            yield "furniture/container_green", x, y, ground(x, y) + .06, rot, 1.0