"""c05_25: the kv. Gevgeliyski estate courts.

What the generic modules leave empty here: worn dirt paths from every staircase
door to the pavement, clothes lines in the courts between the long slabs, small
kitchen gardens by the 1950s two-storey rows (bl. 24/26/27), the mapped
playground beside m192 (sand bed + gear), a few benches and bins by the
entrances and the chitalishte, and shrubs where the old rows meet the street.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from ks import D, ground, rng
from ks.data import surfaces

# ------------------------------------------------------------------ site context
def _ctx(cell):
    sf = surfaces(cell)
    blds = shapely.union_all([b.poly().buffer(.4) for b in D.in_cell("buildings", cell)])
    from ks import roads as RO
    bx = box(*D.cells[cell]["bounds"]).buffer(40)
    lanes = shapely.union_all([RO.line(r).buffer(r["width"] / 2 + 1.2, cap_style=2)
                               for r in RO.drivable()
                               if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(bx)]
                              or [Point(1e9, 1e9)])
    hard = shapely.union_all([sf[k] for k in ("pavement", "path_paved", "parking", "steps", "cycleway", "industrial") if k in sf])
    free = shapely.union_all([sf[k] for k in ("yard", "grass", "bare", "path_unpaved", "wood") if k in sf])
    return dict(sf=sf, blds=blds, lanes=lanes, hard=hard, free=free, box=tuple(D.cells[cell]["bounds"]))

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")

def _cls(ctx, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = ctx["sf"].get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in ctx["sf"].items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
    return None

def _ok(ctx, x, y):
    return _cls(ctx, x, y) not in _BLOCK

def _free(ctx, x, y, clr=1.0):
    """True where a structure may stand: a free surface class, outside every building
    buffer, and clear of the cell box."""
    if not _ok(ctx, x, y): return False
    if ctx["blds"].buffer(clr).covers(Point(x, y)): return False
    b0, b1, b2, b3 = ctx["box"]
    return b0 + .6 < x < b2 - .6 and b1 + .6 < y < b3 - .6

def _find(ctx, x, y, w, d, ang, clr=1.0):
    """Nudge a w x d plot (angle ang) to the nearest place where the whole rectangle is free."""
    import math as _m
    a = _m.radians(ang); ca, sa = _m.cos(a), _m.sin(a)
    def rect_ok(x, y):
        for u in (-w / 2, 0, w / 2):
            for v in (-d / 2, 0, d / 2):
                if not _free(ctx, x + u * ca - v * sa, y + u * sa + v * ca, clr): return False
        return True
    if rect_ok(x, y): return x, y
    for rad in range(2, 16, 2):
        for i in range(8):
            t = i * _m.pi / 4
            px, py = x + rad * _m.cos(t), y + rad * _m.sin(t)
            if rect_ok(px, py): return px, py
    return None

def _z(ctx, x, y, pad=.13):
    return float(ground(x, y)) + (pad if _cls(ctx, x, y) in ("pavement", "path_paved", "cycleway", "steps") else .05)

# ------------------------------------------------------------------ small pieces
def _path(m, ctx, pts, w=1.5, mat="gravel", color=None):
    """A worn path: laid on the dirt at ground level, on the pavement just above it, never in a lane."""
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1)
    b0, b1, b2, b3 = ctx["box"]
    g = g.intersection(Polygon([(b0, b1), (b2, b1), (b2, b3), (b0, b3)]))
    for part, dz in ((g.intersection(ctx["free"]), .13), (g.intersection(ctx["hard"]), .155)):
        part = part.difference(ctx["blds"]).difference(ctx["lanes"])
        if part.is_empty or part.area < 2: continue
        m.drape(mat, part, dz, step=2.0, color=color)

def _entrance_paths(m, ctx, ids):
    """Worn footpaths from every mapped staircase door out to the road edge."""
    for i in ids:
        b = D.by_id[i]
        ring = b.ring
        n = len(ring)
        for e in (b.entrances or []):
            k = e.get("edge")
            if k is None or k >= len(b.edges) or k >= n: continue
            p0, p1 = ring[k], ring[(k + 1) % n]
            L = math.dist(p0, p1)
            if L < .1: continue
            t = min(1.0, max(0.0, float(e.get("at") or L / 2) / L))
            px, py = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            er = b.edges[k]
            nx, ny = er["normal"]
            rd = er.get("road_dist") or 8.0
            ln = math.hypot(nx, ny) or 1.0
            nx, ny = nx / ln, ny / ln
            _path(m, ctx, [(px + nx * .4, py + ny * .4), (px + nx * (rd + 1.0), py + ny * (rd + 1.0))], w=1.6)

def _clothesline(m, cell, ctx, x, y, ang, L=6.5, seed="cl"):
    """Two steel poles and two sagging wires with a few sheets of laundry between them."""
    # find a spot where the whole line (poles + ends) stands on free ground
    a0 = math.radians(ang)
    ca0, sa0 = math.cos(a0), math.sin(a0)
    def line_ok(x, y):
        for t in (0.0, .25, .5, .75, 1.0):
            if not _free(ctx, x + ca0 * L * t, y + sa0 * L * t, .8): return False
        return True
    if not line_ok(x, y):
        found = None
        for rad in range(2, 16, 2):
            for i in range(8):
                t = i * math.pi / 4
                px, py = x + rad * math.cos(t), y + rad * math.sin(t)
                if line_ok(px, py): found = (px, py); break
            if found: break
        if found is None: return
        x, y = found
    r = rng(cell, seed)
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    z0 = float(ground(x, y))
    for t in (0.0, L):
        px, py = x + ca * t, y + sa * t
        gz = float(ground(px, py))
        m.tube("metal_dark", [(px, py, gz), (px, py, gz + 2.15)], .032, 6, "#585c60")
    for h in (2.05, 1.7):
        p0 = (x, y, z0 + h); p1 = (x + ca * L * .5, y + sa * L * .5, z0 + h - .1); p2 = (x + ca * L, y + sa * L, z0 + h)
        m.tube("metal_dark", [p0, p1, p2], .008, 4, "#43474b")
    cols = ["#b9c4c9", "#c8b8a0", "#8f9aa5", "#cfc4b2", "#93a08c", "#b0562e"]
    for i in range(r.randrange(2, 6)):
        t = .12 + .76 * (i + .5) / 5 + r.uniform(-.04, .04)
        px, py = x + ca * L * t, y + sa * L * t
        zt = z0 + 1.7 - .1 * math.sin(math.pi * t)
        wl, dl = r.uniform(.45, .8), r.uniform(.55, .8)
        nx, ny = -sa * .25, ca * .25
        c = cols[r.randrange(len(cols))]
        m.quad("fabric", (px - nx, py - ny, zt), (px + nx, py + ny, zt),
               (px + nx + .05, py + ny, zt - dl), (px - nx, py - ny, zt - dl), c)

def _garden(m, cell, ctx, x, y, ang, w=4.5, d=6.0, seed="gd"):
    """A small kitchen-garden plot: wire fence on posts, dark soil inside."""
    q = _find(ctx, x, y, w + .4, d + .4, ang, .8)
    if q is None: return
    x, y = q
    r = rng(cell, seed)
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    C = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    P = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in C]
    zs = [float(ground(px, py)) for px, py in P]
    poly = Polygon(P)
    m.drape("soil", poly, .13, step=1.5)
    n_side = max(2, round(w / 1.9))
    for side in range(4):
        p0, p1 = P[side], P[(side + 1) % 4]
        z0, z1 = zs[side], zs[(side + 1) % 4]
        n = n_side if side in (0, 2) else max(2, round(d / 2.4))
        for k in range(n + 1):
            t = k / n
            px, py = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            gz = z0 + (z1 - z0) * t
            m.tube("metal_dark", [(px, py, gz), (px, py, gz + 1.02)], .024, 5, "#4c4f52")
        for h in (.35, .68, .98):
            m.tube("metal_dark", [(p0[0], p0[1], z0 + h), (p1[0], p1[1], z1 + h)], .007, 4, "#43474b")

def _sandbed(m, ctx, x, y, r=7.0, seed="sb"):
    """The playground's sand bed with a low wooden rim (clipped away from buildings)."""
    b0, b1, b2, b3 = ctx["box"]
    ring = [(x + r * math.cos(t), y + r * math.sin(t)) for t in [i * math.pi / 10 for i in range(21)]]
    poly = Polygon(ring).intersection(Polygon([(b0, b1), (b2, b1), (b2, b3), (b0, b3)]))
    poly = poly.difference(ctx["blds"].buffer(.3))
    if poly.is_empty: return
    gz = float(ground(x, y))
    m.drape("sand", poly, .12, step=1.2, color="#dfe3df")
    # the wooden rim only if the full circle stands clear of everything
    if all(_free(ctx, px, py, .2) for px, py in ring[:-1]):
        m.sweep("wood", [(-.05, 0), (.05, 0), (.05, .26), (-.05, .26)], ring, z=gz + .1, closed=True, color="#8a7355")

# ------------------------------------------------------------------ the cell
PANELS = ["w167325307", "w167326270", "w167325409", "w167325472", "w167325852", "w167325135",
          "w167324950", "w1157470903", "w278573526"]

def build(cell, m, lod):
    ctx = _ctx(cell)
    if lod > 0:
        return
    # ---- worn paths from the staircase doors of the panels, the chitalishte and the shop
    _entrance_paths(m, ctx, PANELS)
    # ---- a couple of connectors across the courts
    _path(m, ctx, [(-742, 3500), (-735, 3508), (-726, 3514)])          # blk.2 court towards blk.3
    _path(m, ctx, [(-700, 3540), (-692, 3536), (-686, 3530)])          # blk.3 south door towards P24
    _path(m, ctx, [(-752, 3528), (-744, 3522), (-738, 3516)])          # past the playground
    # ---- clothes lines in the courts (never on the paths)
    _clothesline(m, cell, ctx, -745.0, 3505.0, 20, 6.0, "clA")
    _clothesline(m, cell, ctx, -731.0, 3520.0, 110, 5.5, "clB")
    _clothesline(m, cell, ctx, -676.0, 3425.0, 20, 6.0, "clC")              # by the tower foot
    # ---- kitchen gardens along the 1950s rows (bl. 24/26/27, Machukovo side)
    _garden(m, cell, ctx, -757.5, 3402.5, 21, 4.5, 5.5, "gdA")
    _garden(m, cell, ctx, -768.0, 3428.0, 21, 4.5, 5.5, "gdB")
    _garden(m, cell, ctx, -779.5, 3448.0, 21, 4.5, 5.5, "gdC")
    # ---- the mapped playground beside m192: sand bed under the gear
    _sandbed(m, ctx, -757.4, 3533.8, 6.5)

def place(cell):
    ctx = _ctx(cell)
    from ks import roads as RO
    def put(name, x, y, rot, sc=1.0, dz=None):
        """One prop, but only where nothing blocks it and it stands out of a lane."""
        if not _ok(ctx, x, y) or RO.in_lane(x, y, .3): return
        q = RO.push_out(x, y, .5)
        if q is not None and math.dist(q, (x, y)) > 4: return
        if q is not None: x, y = q
        z = _z(ctx, x, y) if dz is None else float(ground(x, y)) + dz
        yield_ = (name, x, y, z, rot, sc)
        return yield_
    out = []
    def add(name, x, y, rot, sc=1.0, dz=None):
        p = put(name, x, y, rot, sc, dz)
        if p: out.append(p)
    # ---- playground gear on the sand (the furniture module finds no playground area here)
    cx, cy = -757.4, 3533.8
    gz = float(ground(cx, cy)) + .07
    for nm, dx, dy, rot in (("furniture/swing", -3.2, 1.5, 200), ("furniture/slide", 2.8, -1.0, 20),
                            ("furniture/climbing_frame", -1.0, -3.4, 110), ("furniture/seesaw", 1.2, 3.2, 65),
                            ("furniture/spring_rider", 3.6, 2.4, 250)):
        x, y = cx + dx, cy + dy
        if _ok(ctx, x, y) and not RO.in_lane(x, y, .3):
            out.append((nm, x, y, float(ground(x, y)) + .07, rot, 1.0))
    # ---- benches: by the chitalishte, at the playground, on the blk.3 court
    add("furniture/bench", -679.5, 3489.0, 115)
    add("furniture/bench", -751.5, 3528.5, 65)
    add("furniture/bench", -737.0, 3511.0, 200)
    add("furniture/bench", -688.0, 3533.5, 20)
    # ---- bins by the entrances and the shop
    add("furniture/bin_steel", -663.5, 3443.0, 0)
    add("furniture/bin_steel", -652.0, 3459.0, 0)
    add("furniture/bin_steel", -700.0, 3545.0, 0)
    add("furniture/bin_steel", -772.0, 3502.0, 0)
    add("furniture/bin_steel", -640.0, 3408.0, 0)
    # ---- shrubs and a fruit tree by the old 1950s rows
    for nm, x, y, sc in (("trees/shrub", -755.0, 3405.5, 1.0), ("trees/shrub", -765.5, 3431.0, .9),
                         ("trees/shrub", -777.0, 3451.0, 1.05), ("trees/fruit", -759.0, 3416.0, .95),
                         ("trees/shrub", -683.0, 3497.5, 1.1), ("trees/shrub", -687.5, 3490.5, .9)):
        if _ok(ctx, x, y):
            out.append((nm, x, y, float(ground(x, y)) + .05, 0, sc))
    return iter(out)