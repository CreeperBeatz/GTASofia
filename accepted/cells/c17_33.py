"""Cell c17_33 (Надежда II / east ж.к. Лев Толстой): the culverted canal gets a gravel
cover slab and a paved dry-channel path along its centreline (open water would otherwise
read as flooding the depot yards), the renovated бл.64 slab gets a worn paving ribbon,
concrete aprons and bins along its north entrance face, clothes lines stand by the old
houses on Христо Огнянов, and a bench overlooks the channel from the north bank."""
import math
import shapely
import numpy as np
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union
from ks import ground, rng, surfaces
from ks import roads as R

COVER_GAP = 0.05       # gravel cover sits this far above the fitted water lid
PATH_GAP = 0.07        # dry-channel path: 2 cm above the cover
RIBBON_Z = 0.13        # courtyard paving, same level as the pavement along the road
APRON_Z = 0.15         # staircase apron: 2 cm above the ribbon

# the canal band inside this cell; the cover and path are draped on the real water
# lid from _lids(), not on this band.  CHANNEL_PATH runs along the covered channel.
CHANNEL_PATH = [(1601.0, 5124.8), (1618.5, 5125.4), (1634.0, 5123.5), (1650.6, 5118.1),
                (1695.0, 5094.5), (1744.0, 5068.5), (1770.0, 5054.5), (1800.0, 5038.5)]

# blk.64 (w166930856) north entrance face, ribbon ~3.5 m off the facades; stops at the
# cell edge because the first mapped staircase lies in the next cell
BL64_PATH = [(1801.0, 5182.6), (1795.9, 5183.4), (1778.1, 5186.1), (1760.3, 5188.8),
             (1742.5, 5191.5), (1724.7, 5194.3)]

# concrete aprons at three of the blk.64 staircases: x, y, half-along, half-across, rot
APRONS = [
    (1795.6, 5181.2, 2.6, 1.8, -9.0),
    (1760.0, 5186.5, 2.6, 1.8, -9.0),
    (1724.4, 5192.0, 2.6, 1.8, -9.0),
]

CLOTHESLINES = [
    ((1601.0, 5033.5), (1607.0, 5035.5)),   # south yard of the old house m2160425024
    ((1608.5, 5043.0), (1609.0, 5052.0)),   # west side of the house at m2161525050
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
DIRT = ("#b0a48e", "#a89c86", "#cfc4ac", "#b8b2a4")


# ---------------------------------------------------------------- pieces
def _drape_z(m, mat, g, zfun, step, color):
    """Mesh.drape, but the height comes from zfun(x, y) instead of the terrain
    (same approach as gen/ground/areas.drape_z).  Cut on a fine grid, so the lid's
    kinks (ground+11 cm floor, bridge-deck cap) never sag between far-apart rim
    vertices the way one big m.polygon triangle would."""
    g = shapely.make_valid(g)
    if g.is_empty: return m
    x0, y0, x1, y1 = g.bounds
    f = lambda a, b: np.arange(math.floor(a / step) * step, b + step, step)
    xs, ys = f(x0, x1), f(y0, y1)
    if len(xs) < 2 or len(ys) < 2: return m
    X, Y = np.meshgrid(xs[:-1], ys[:-1]); X, Y = X.ravel(), Y.ravel()
    T = np.concatenate([np.stack([np.stack([X, Y], 1), np.stack([X + step, Y], 1), np.stack([X + step, Y + step], 1), np.stack([X, Y], 1)], 1),
                        np.stack([np.stack([X, Y], 1), np.stack([X + step, Y + step], 1), np.stack([X, Y + step], 1), np.stack([X, Y], 1)], 1)])
    tr = shapely.polygons(T); shapely.prepare(g)
    hit = shapely.intersects(g, tr); tr, T = tr[hit], T[hit]
    full = shapely.contains_properly(g, tr)
    v = T[full][:, :3].reshape(-1, 2)
    if len(v):
        m.tri(mat, np.column_stack([v, np.asarray(zfun(v[:, 0], v[:, 1]), float)]), None, color)
    for q in shapely.get_parts(shapely.intersection(tr[~full], g)):
        if q.geom_type != "Polygon" or q.area < 1e-4: continue
        m.polygon(mat, list(q.exterior.coords)[:-1], z=zfun, holes=[list(h.coords)[:-1] for h in q.interiors], color=color)
    return m


def _lids(cell):
    """Replicates the water-surface lid of gen/ground/areas.build_water, per water
    part of this cell: a plane fitted along the part's longest axis, RIVER_DROP =
    0.35 below the bank level, never below ground + 0.11, and capped below any
    bridge deck where the channel passes under it.  The cover and the path are
    draped on this plane, because in the depressed stretches the lid sits above
    ground and a scalar dz would show the water through it."""
    w = surfaces(cell).get("water")
    if w is None:
        return []
    parts = list(w.geoms) if w.geom_type == "MultiPolygon" else [w]
    bridges = R.bridges()
    decks = (unary_union([R.line(b["r"]).buffer(b["w"] / 2 + max(b["left"], b["right"]) + 0.5, cap_style=1)
                          for b in bridges]) if bridges else None)
    out = []
    for p in parts:
        U = unary_union(list(p.geoms) if p.geom_type == "MultiPolygon" else [p])
        mr = U.minimum_rotated_rectangle
        cc = list(mr.exterior.coords)
        k = max(range(4), key=lambda i: math.dist(cc[i], cc[i + 1]))
        ax = np.array(cc[k + 1]) - np.array(cc[k])
        ax = ax / (np.linalg.norm(ax) or 1.0)
        ex = LineString(list(U.exterior.coords))
        nn = max(8, int(ex.length / 5.0))
        B = np.array([[ex.interpolate(i * ex.length / nn).x, ex.interpolate(i * ex.length / nn).y]
                      for i in range(nn + 1)])
        zs = ground(B[:, 0], B[:, 1])
        try:
            slope, off = np.polyfit(B @ ax, zs, 1)
            if not (math.isfinite(slope) and math.isfinite(off)):
                raise ValueError
        except (np.linalg.LinAlgError, ValueError):
            slope, off = 0.0, float(np.median(zs))

        def lid(X, Y, slope=slope, off=off, ax=ax):
            wl = slope * (np.asarray(X, float) * ax[0] + np.asarray(Y, float) * ax[1]) + off - 0.35
            return np.maximum(wl, ground(X, Y) + 0.11)
        if decks is not None and decks.intersects(U):
            ln, sec = [], []
            for b in bridges:
                w2 = b["w"] / 2 + max(b["left"], b["right"])
                if R.line(b["r"]).buffer(w2 + 1.5, cap_style=2).intersects(U):
                    ln.append(LineString(b["p"][:, :2]))
                    sec.append((w2 + 0.5, b["p"][:, 2], b["p"][:, 5]))
            if ln:
                def deckz(X, Y, ln=ln, sec=sec):
                    X, Y = np.asarray(X, float), np.asarray(Y, float)
                    Z = np.full(X.shape, np.inf)
                    pts = shapely.points(X.ravel(), Y.ravel())
                    for l, (w2, zs_, ss) in zip(ln, sec):
                        ins = shapely.distance(pts, l) <= w2
                        if ins.any():
                            Z.ravel()[ins] = np.interp(shapely.line_locate_point(l, pts[ins]), ss, zs_) - 0.25
                    return Z.reshape(X.shape)
                lid0 = lid
                lid = lambda X, Y: np.minimum(lid0(X, Y), deckz(X, Y))
        out.append((U, lid))
    return out


def _ribbon(m, pts, w, mat, tint, dz, r):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, 4, tint)
    n = max(2, int(line.length / 14))
    for _ in range(n):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(DIRT))


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L          # line normal, for the cloth
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        z = g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    for t in sorted(r.uniform(0.28, 0.72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):                  # two faces 3 cm apart, no flicker
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod:
        return                              # the lid-following cover is too heavy for lod1
    r = rng(cell, "culvert")
    fine = True
    line = LineString(CHANNEL_PATH)
    ribbon = line.buffer(1.2, cap_style=1, join_style=1)
    # the culvert: for every water part, a gravel cover on its lid and the paved
    # path along the channel centreline clipped to that part
    for U, lid in _lids(cell):
        _drape_z(m, "gravel", U, lambda x, y: lid(x, y) + COVER_GAP, 2, "#bdb6a6")
        if fine:
            # a few darker gravel pours near the channel edges (2 cm above cover + path)
            for _ in range(3):
                t0 = r.uniform(0.15, 0.85)
                p = line.interpolate(t0 * line.length)
                q = line.interpolate(min(line.length, t0 * line.length + 2.0))
                t = np.array([q.x - p.x, q.y - p.y])
                nrm = np.array([-t[1], t[0]])
                nrm = nrm / (np.linalg.norm(nrm) or 1.0)
                off = r.choice((-1.0, 1.0)) * r.uniform(2.2, 3.2)
                cx, cy = p.x + nrm[0] * off, p.y + nrm[1] * off
                s = r.uniform(0.9, 1.8)
                a = r.uniform(0, math.pi)
                ca, sa = math.cos(a), math.sin(a)
                ring = shapely.Polygon([(cx + s * (dx * ca - dy * sa), cy + s * (dx * sa + dy * ca))
                                        for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))])
                ring = ring.intersection(U)
                if ring.is_empty or ring.area < 0.4:
                    continue
                if ring.geom_type == "MultiPolygon":
                    ring = max(ring.geoms, key=lambda g: g.area)
                _drape_z(m, "gravel", ring, lambda x, y: lid(x, y) + PATH_GAP + 0.02, 2,
                         r.choice(("#a9a294", "#c9c1b1")))
        piece = ribbon.intersection(U)
        if not piece.is_empty:
            for q in (piece.geoms if piece.geom_type == "MultiPolygon" else [piece]):
                _drape_z(m, "paving_slab", q, lambda x, y: lid(x, y) + PATH_GAP, 2, "#c6c2b8")
    # blk.64 entrance face
    _ribbon(m, BL64_PATH, 2.0, "paving_slab", "#c8c4ba", RIBBON_Z, r)
    if fine:
        for (x, y, ha, hb, rot) in APRONS:
            m.box("concrete", (x, y, ground(x, y) + APRON_Z / 2), (ha * 2, hb * 2, APRON_Z),
                  rot, "#a9a59d")
            for _ in range(2):                        # oil / weather stains
                cx = x + r.uniform(-ha * 0.6, ha * 0.6)
                cy = y + r.uniform(-hb * 0.6, hb * 0.6)
                s = r.uniform(0.25, 0.6)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", 1652.0, 5126.0, 190),   # north bank, looking at the channel
        ("furniture/bin_steel", 1654.0, 5126.5, 0),
        ("furniture/picnic_table", 1748.0, 5040.0, 15),  # open ground south of the canal
        ("furniture/bin_steel", 1795.8, 5182.4, 0),      # blk.64 staircases
        ("furniture/bin_steel", 1760.2, 5187.7, 0),
        ("furniture/bin_steel", 1724.5, 5193.3, 0),
        ("furniture/bench", 1745.5, 5189.5, 170),
        ("furniture/bench_iron", 1735.0, 5196.0, 170),
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()