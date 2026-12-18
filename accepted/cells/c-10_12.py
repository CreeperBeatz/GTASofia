"""c-10_12 (zh-k Ovcha kupel 2, towers bl. 40-42 + bl. 13A + DG #33 „Сребърни звънчета“):
the kindergarten gets its fence along the real plot boundary, the gate with its name
board, the walk from the gate to the door and on to the two mapped artworks (a relief
mounted on the east wall, a bronze on its plinth) and the sand box; the towers' court gets
a bench, bins and a walk from the pavement to the parking."""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R
from signs import sign_uv

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "playground": .06, "flowerbed": .06, "parking": 0.0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
FENCE = "#b6b0a2"          # faded precast panel of a kindergarten yard
RAIL = "#7e8286"


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    sf = surfaces(cell)

    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    free = U(("yard", "grass", "bare")).difference(U(_BLOCK + ("pavement", "path_paved", "path_unpaved", "parking", "industrial"))).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _path(m, sf, pts, width, mat="paving", lift=.04):
    g = LineString(pts).buffer(width / 2, cap_style=2, join_style=2)
    for k in ("pavement", "path_paved", "playground", "yard", "grass", "bare", "path_unpaved"):
        gg = sf.get(k)
        if gg is None or gg.is_empty: continue
        piece = g.intersection(gg)
        if piece.is_empty or piece.area < 3: continue
        m.drape(mat, piece, _DZ.get(k, 0.0) + lift, 2.0)


def _fence_run(m, x0, y0, x1, y1, gate=None):
    """Precast-panel kindergarten fence: 1.5 m panels on posts, concrete strip foot.
    gate = (u0, u1) metres along the run left open."""
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    n = max(1, round(L / 2.4))
    for i in range(n + 1):
        s = L * i / n
        if gate and gate[0] - .1 < s < gate[1] + .1: continue
        px, py = x0 + ux * s, y0 + uy * s
        m.box("concrete", (px, py, float(ground(px, py)) + .8), (.14, .14, 1.6), color="#9d968a")
    s = 0.0
    while s < L - .01:
        e = min(s + L / n, L)
        mid = (s + e) / 2
        if not (gate and gate[0] < mid < gate[1]):
            px, py = x0 + ux * mid, y0 + uy * mid
            m.box("concrete", (px, py, float(ground(px, py)) + .78), (e - s, .07, 1.44),
                  rot=math.degrees(math.atan2(uy, ux)), color=FENCE)
            m.box("concrete", (px, py, float(ground(px, py)) + .07), (e - s, .16, .14),
                   rot=math.degrees(math.atan2(uy, ux)), color="#a29b8d")
        s = e


def _plaque(m, x, y, w, h, z0, text, facing=0.0):
    """A sign board facing `facing` degrees, text from the sign atlas."""
    a = math.radians(facing)
    ux, uy = math.cos(a), math.sin(a)          # board runs along this
    nx, ny = -uy, ux                            # normal it faces
    zc = z0 + h / 2
    uv = sign_uv(text)
    cx, cy = x + nx * .05, y + ny * .05         # lettering 2 cm in front of the backing
    p1 = (cx - ux * w / 2, cy - uy * w / 2, z0)
    p2 = (cx + ux * w / 2, cy + uy * w / 2, z0)
    p3 = (cx + ux * w / 2, cy + uy * w / 2, z0 + h)
    p4 = (cx - ux * w / 2, cy - uy * w / 2, z0 + h)
    m.quad("sign", p1, p2, p3, p4, uv=uv)
    # thin backing so it is not a naked sheet: width along the board run, thickness along its normal
    m.box("metal_dark", (x, y, zc), (w, .06, h), rot=facing, color="#4a4d50")


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    r = rng(cell, "dg33")

    # ---- DG #33 yard fence along the real grounds boundary (w241947370): the south
    #      edge follows the tilted plot line - the service road runs parallel just to
    #      its south - with the gate where the walk comes in from the pavement; the
    #      east edge runs to the towers. West/north edges belong to the neighbouring cells.
    _fence_run(m, -3797.75, 892.43, -3792.68, 888.94)
    _fence_run(m, -3792.68, 888.94, -3722.70, 903.31, gate=(14.35, 19.01))
    _fence_run(m, -3722.70, 903.31, -3738.60, 1000.0)
    # gate posts stand on the fence grid (s = 14.296 and 19.061 along the south run), so
    # the panels meet them exactly; the name board hangs from a rail between them,
    # facing the street
    gx0, gy0 = -3778.68, 891.81
    gx1, gy1 = -3774.01, 892.77
    for gx, gy in [(gx0, gy0), (gx1, gy1)]:
        m.box("concrete", (gx, gy, float(ground(gx, gy)) + 1.05), (.4, .4, 2.1), color="#a89f8d")
    zg = (float(ground(gx0, gy0)) + float(ground(gx1, gy1))) / 2
    m.tube("metal_dark", [(gx0, gy0, zg + 1.80), (gx1, gy1, zg + 1.80)], .025, 6, "#5a5d60")
    _plaque(m, -3776.35, 892.29, 3.0, .55, zg + 1.25, "ДГ №33 „Сребърни звънчета“", facing=191.6)

    # ---- walks: gate -> kindergarten door -> the artworks as one strip, and the spur
    #      to the sand box 2 cm above the main walk where the two meet, so no two
    #      draped surfaces share a plane
    _path(m, sf, [(-3776, 892.4), (-3773, 910), (-3770, 942.5), (-3760, 943), (-3752.5, 947), (-3748, 950), (-3742, 951)], 2.0)
    _path(m, sf, [(-3773, 911), (-3758, 913.5), (-3745.6, 916)], 1.6, lift=.06)

    # ---- sand box in the sunny corner of the yard + benches round it
    sx, sy = -3743.0, 916.0
    if free.contains(sbox(sx - 2.6, sy - 2.1, sx + 2.6, sy + 2.1)):
        z = float(ground(sx, sy)) + .06
        for (u0, v0, u1, v1) in [(-2.2, -1.7, 2.2, -1.55), (-2.2, 1.55, 2.2, 1.7), (-2.2, -1.7, -2.05, 1.7), (2.05, -1.7, 2.2, 1.7)]:
            m.box("wood", (sx + (u0 + u1) / 2, sy + (v0 + v1) / 2, z + .17), (u1 - u0, v1 - v0, .34), color="#8a6a48")
        m.box("sand", (sx, sy, z + .1), (4.1, 3.1, .2), color="#d8cdb4")

    # ---- the two mapped artworks: a relief mounted on the kindergarten's east wall
    #      (the mapped point lies on wall v13->v14, running ~101.4 deg) - every part
    #      stands entirely outside the wall, clear of it by at least 2 cm; and a small
    #      bronze on its plinth in the yard
    wx, wy = -3754.66, 950.53
    wall_a = math.degrees(math.atan2(956.42 - 947.0, -3755.83 + 3753.95))
    nx, ny = math.sin(math.radians(wall_a)), -math.cos(math.radians(wall_a))   # outward normal
    zr = float(ground(wx, wy))
    m.box("stone", (wx + nx * .09, wy + ny * .09, zr + 1.05), (1.9, .12, 1.5), rot=wall_a, color="#b5ac9c")   # relief slab
    m.box("stone", (wx + nx * .17, wy + ny * .17, zr + 1.05), (1.5, .06, 1.1), rot=wall_a, color="#9d937f")   # raised panel
    m.box("stone", (wx + nx * .22, wy + ny * .22, zr + .14), (1.9, .4, .28), rot=wall_a, color="#a9a294")     # low base at its foot
    bx, by = -3741.11, 951.22
    zb = float(ground(bx, by))
    m.box("concrete", (bx, by, zb + .3), (.9, .9, .6), color="#a29b8d")
    m.tube("metal_dark", [(bx, by, zb + .6), (bx + .12, by - .1, zb + 1.5)], .09, 6, "#5d4c3c")
    m.box("metal_dark", (bx - .05, by + .1, zb + 1.62), (.5, .12, .34), rot=35, color="#5d4c3c")
    m.box("metal_dark", (bx + .18, by - .16, zb + 1.15), (.16, .4, .5), rot=-20, color="#66523f")

    # ---- tower court: a walk from the pavement to the big parking, bins by the entrances
    _path(m, sf, [(-3637, 872), (-3633, 886), (-3628, 900), (-3622, 912)], 1.8, "paving")
    _path(m, sf, [(-3660, 845), (-3662, 856), (-3666, 866)], 1.6, "soil", lift=.035)


def place(cell):
    sf, free = _site(cell)

    def ok(x, y, wants=("yard", "grass", "pavement", "path_paved", "path_unpaved", "parking")):
        return _cls(sf, x, y) in wants and not R.in_lane(x, y, .3)

    def z(x, y):
        return float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "", .06)

    out = []
    # benches: two by the sand box, one under the trees at the towers, one at the parking
    for (bx, by, rot) in [(-3743.0, 912.6, 90), (-3739.8, 916.5, 180), (-3633.5, 908, 250), (-3676, 934, 20)]:
        if ok(bx, by):
            out.append(("furniture/bench", bx, by, z(bx, by), rot + rng(bx, by, "br").uniform(-5, 5), 1.0))
    for (bx, by) in [(-3752, 946), (-3745, 934), (-3626, 906), (-3663, 862)]:
        if ok(bx, by):
            out.append(("furniture/bin_steel", bx, by, z(bx, by), rng(bx, by, "bn").uniform(0, 360), 1.0))
    # containers where the tower court meets the drive
    cx, cy = -3648, 902
    if ok(cx, cy, ("yard", "grass", "bare")) and not R.prop_blocks_lane("furniture/container", cx, cy, 115, 1):
        out.append(("furniture/container", cx, cy, z(cx, cy), 115, 1.0))
    return out