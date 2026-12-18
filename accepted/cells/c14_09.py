"""c14_09 - the ж.к. Хиподрума metro end: 2004-2011 modern blocks, the 1970 brick
seven-storey, the old village houses by Церова гора and the fenced construction
site that swallowed four of them (the houses stay, the hoarding goes around them).

Hand details:
 - corrugated-metal hoarding (2.2 m) around landuse=construction w911217016,
   clipped so it never crosses a house, a road or the lane;
 - the ticket vending machines of the Кюстендил metro exit and two food machines
   by the lift;
 - a billboard by the traffic island at (1138,249);
 - benches at the Хиподрума and Парк Здраве exits, shrubs in the two small gardens.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString
from ks.data import D, ground, rng
from ks import roads as R
from ground import barriers as BR

HS = None
def _free(cell, x, y):
    global HS
    if R.in_lane(x, y): return False
    if HS is None:
        near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
        HS = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)])
    return not HS.contains(Point(x, y))

def _poly(aid):
    for a in D.areas:
        if a["id"] == aid: return shapely.Polygon(a["ring"], a.get("holes") or ())
    return None

def _ribs(m, P, z, step=2.5):
    """Corrugation seams: thin vertical strips standing 1.5 cm off the wall, every step."""
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    for k in np.arange(step, s[-1], step):
        i = int(np.searchsorted(s, k, "right")) - 1; i = min(max(i, 0), len(P) - 2)
        t = (k - s[i]) / max(1e-9, s[i + 1] - s[i])
        x = P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t
        y = P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t
        zz = z[i] + (z[i + 1] - z[i]) * t
        dx, dy = P[i + 1, 0] - P[i, 0], P[i + 1, 1] - P[i, 1]
        L2 = math.hypot(dx, dy) or 1; hw = 0.015
        nx, ny = -dy / L2 * hw, dx / L2 * hw
        BR._ds(m, "metal", (x - nx, y - ny, zz - 0.1), (x + nx, y + ny, zz - 0.1),
               (x + nx, y + ny, zz + 2.2), (x - nx, y - ny, zz + 2.2), "#666d73")

def _hoard_faces(m, P, z, r):
    """The sheet wall panel by panel: real site hoardings are mismatched sheets,
    not one flat colour (and this avoids BR._faces' single flat tone)."""
    for i in range(len(P) - 1):
        v = r.uniform(-.05, .04)
        c = "#{:02x}{:02x}{:02x}".format(*(max(0, min(255, int(255 * (b / 255 + v)))) for b in (0x6a, 0x72, 0x78)))
        a = (P[i, 0], P[i, 1], z[i] - 0.15); b2 = (P[i + 1, 0], P[i + 1, 1], z[i + 1] - 0.15)
        BR._ds(m, "metal", a, b2, (b2[0], b2[1], b2[2] + 2.2), (a[0], a[1], a[2] + 2.2), c)

def _hoard(m, cell):
    """Corrugated site fence around the construction plot, cut around houses and roads.
    Stands 0.35 m OUTSIDE the plot line: the construction archetype builds its
    scaffolding right on the line and the tubes would poke through the sheets."""
    ring = _poly("w911217016")
    if ring is None or ring.is_empty: return
    ccw = shapely.geometry.polygon.orient(ring, 1.0)
    co = list(ccw.exterior.coords)[:-1]
    off = []
    for i in range(len(co)):
        x0, y0 = co[i]; x1, y1 = co[(i + 1) % len(co)]
        dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy) or 1
        off.append((x0 + dy / L * .35, y0 - dx / L * .35))    # outward normal (CCW)
    line = LineString(off + [off[0]])
    parts = R.clear([(x, y, 0.0) for x, y in line.coords])       # out of the lanes
    cut = shapely.union_all([b.poly().buffer(.6) for b in D.buildings if b.poly().intersects(ring.buffer(2))])
    for g in parts:
        ln = LineString(g)
        for piece in getattr(ln.difference(cut), "geoms", [ln.difference(cut)]):
            if piece.geom_type != "LineString" or piece.length < 1.5: continue
            P = BR._resample([tuple(p[:2]) for p in piece.coords], 2.5)
            z = BR._gz(P)
            _hoard_faces(m, P, z, rng(cell, "hoardcol"))
            _ribs(m, P, z)                                       # NOT BR._sheet_fence: its
            s = shapely.LineString(P).length                     # rib y-interpolation has a
                                                                  # bug (starts at P[i+1,1])
            for k in range(1, max(2, int(s / 5.0))):                       # posts every ~5 m
                p = shapely.LineString(P).interpolate(s * k / max(2, int(s / 5.0)))
                BR._post(m, "metal", p.x, p.y, float(ground(p.x, p.y)) - .1, 2.4, .07, "#5f666c")

def _vending(m, x, y, rot, body):
    """One floor-standing machine: metal body, recessed-look glass door, colour band."""
    z = float(ground(x, y))
    a = math.radians(rot); C, S = math.cos(a), math.sin(a)
    P = lambda u, v, zz: (x + u * C - v * S, y + u * S + v * C, zz)
    m.box("metal", P(0, 0, z + .95), (.95, .75, 1.9), rot, color=body)
    m.quad("glass_shop", P(-.36, -.42, z + .55), P(.36, -.42, z + .55), P(.36, -.42, z + 1.7), P(-.36, -.42, z + 1.7))
    m.quad("flat", P(-.44, -.40, z + 1.72), P(.44, -.40, z + 1.72), P(.44, -.40, z + 1.88), P(-.44, -.40, z + 1.88), "#c8c2b4")

def _poster(m, P, u0, u1, zz0, zz1, v, col):
    """One flat rectangle on a billboard face (offset 1.5 cm off the paper)."""
    m.quad("flat", P(u0, v, zz0), P(u1, v, zz0), P(u1, v, zz1), P(u0, v, zz1), col)

POSTER = ("#8a7f6a", "#6e7d84", "#7d6a68", "#68755f")   # muted clay/slate/rust/sage

def _billboard(m, x, y, rot, w=4.0, ph=2.4, leg=1.1):
    z = float(ground(x, y))
    a = math.radians(rot); C, S = math.cos(a), math.sin(a)
    P = lambda u, v, zz: (x + u * C - v * S, y + u * S + v * C, zz)
    for u in (-w / 2 + .5, w / 2 - .5):
        m.tube("metal_dark", [P(u, 0, z - .1), P(u, 0, z + leg + ph)], .08, 6)
    m.box("metal_dark", P(0, 0, z + leg + ph / 2), (w + .12, .14, ph + .12), rot)
    # weathered paper, not bright white; one old faded poster on each side
    m.quad("flat", P(-w / 2, -.09, z + leg), P(w / 2, -.09, z + leg), P(w / 2, -.09, z + leg + ph), P(-w / 2, -.09, z + leg + ph), "#c9c3b2")
    m.quad("flat", P(w / 2, .09, z + leg), P(-w / 2, .09, z + leg), P(-w / 2, .09, z + leg + ph), P(w / 2, .09, z + leg + ph), "#bab5a5")
    r = rng(x, y, "poster")
    col = r.choice(POSTER)
    u0 = -w / 2 + r.uniform(.15, .5)                      # poster off-centre, some margin
    u1 = min(w / 2 - r.uniform(.1, .4), u0 + r.uniform(1.4, 2.2))
    zz0, zz1 = z + leg + r.uniform(.05, .2), z + leg + ph - r.uniform(.05, .25)
    _poster(m, P, u0, u1, zz0, zz1, -.105, col)          # front
    _poster(m, P, -u1, -u0, zz0, zz1, .105, col)         # back (mirrored)

VEND = ((1049.0, 208.0, 180, "#8a4f43"), (1053.4, 208.3, 180, "#5f6468"), (1057.5, 217.0, 270, "#7a6a4f"))

def build(cell, m, lod):
    if lod: return
    _hoard(m, cell)
    for x, y, rot, col in VEND:
        if _free(cell, x, y): _vending(m, x, y, rot, col)
    if _free(cell, 1138.0, 249.0): _billboard(m, 1138.0, 249.0, 0)        # faces the crossing

def place(cell):
    # ---- ж.к. Хиподрума exit (1109,256): benches looking at the stairs
    for x, y, rot in ((1112, 251, 120), (1106, 252, 60), (1109, 250, 90)):
        if _free(cell, x, y):
            yield "furniture/bench_iron", x, y, float(ground(x, y)) + .13, rot, 1.0
    if _free(cell, 1106.5, 253.5):
        yield "furniture/bin_steel", 1106.5, 253.5, float(ground(1106.5, 253.5)) + .13, 0, 1.0
    # ---- Парк Здраве exit (1159,265)
    for x, y, rot in ((1156, 262, 200), (1162, 262, 340), (1157, 268, 160)):
        if _free(cell, x, y):
            yield "furniture/bench", x, y, float(ground(x, y)) + .13, rot, 1.0
    # ---- the two small leisure=garden plots: shrub groups
    for x, y in ((1071.8, 228.5), (1070.0, 230.0), (1108.5, 230.5), (1110.0, 232.0), (1107.0, 232.0)):
        if _free(cell, x, y):
            yield "trees/shrub", x, y, float(ground(x, y)) + .06, rng(x, y, "shrub").uniform(0, 360), .5 + .2 * rng(x, y, "shrub2").random()
    # ---- bin by the ticket machines
    if _free(cell, 1051.0, 206.0):
        yield "furniture/bin_steel", 1051.0, 206.0, float(ground(1051.0, 206.0)) + .13, 0, 1.0