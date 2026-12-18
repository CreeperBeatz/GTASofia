"""School gate, paths and chapel forecourt for c-1_-7 (Boyana Northwest, Sofia).

The shared ground module already fences parts of the school yard (metal bars
along the boulevard side, wood pickets on the notch side), so this file does
NOT rebuild the perimeter.  It adds what the ground module cannot know:
  * the entrance gate at the zebra crossing on bul. Александър Пушкин: two
    concrete posts, bar leaves parked open into the yard, and a short bar
    stub that meets the shared metal run where it ends,
  * the paved path from the gate across the front yard to the school's main
    facade,
  * the flag pole with the Bulgarian tricolour and a street basketball hoop,
  * the chapel forecourt with two benches.
Street furniture (benches, bin, bus sign, bollards) is instanced via place().
"""
import math
from shapely.geometry import LineString, box as sbox
from ks import D, ground

# ------------------------------------------------------------------ layout (m)
GATE = (-1845.2, -2952.0)          # gate centre, in the crossing gap
BOUND = (0.2433, 0.9699)           # unit vector along the school E boundary (NE)
FENCE_END = (-1844.2, -2943.4)     # where the shared metal run stops
PATH = [GATE, (-1860.0, -2954.0), (-1875.0, -2956.0), (-1894.5, -2958.6)]
FLAG = (-1890.0, -2955.0)          # front yard, clear of the building band
HOOP = (-1880.0, -2950.0)
CHAPEL_DOOR = (-1863.6, -2993.5)   # door on the +x face of the chapel
FORECOURT = -1858.2                # ends 20 cm west of the shared boundary wall
GATE_H = 1.65                      # same height as the shared bar runs
POST_HALF = 1.6                    # gate posts +-1.6 m along the boundary

CONCRETE = "#b2aea5"
METAL = "#7d8388"
GATE_COL = "#565c61"


# ------------------------------------------------------------------ helpers
def _ds(m, mat, a, b, c, d, color=None):
    """One flat quad, visible from both sides (two windings)."""
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def _pt(x, y, ux, uy, u, v=0.0):
    """Point offset (u along (ux,uy), v along the left normal) from (x, y)."""
    return (x + u * ux - v * uy, y + u * uy + v * ux)


def _bar_run(m, pts, h):
    """Metal bar fence on a concrete base, matching the shared yard runs."""
    n = len(pts)
    z = [ground(x, y) for x, y in pts]
    base = 0.38
    for i in range(n - 1):
        a, b = pts[i], pts[i + 1]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1.0
        tx, ty = dx / L, dy / L
        nx, ny = -ty, tx
        za, zb = z[i], z[i + 1]
        # concrete base band (double-sided, on the run plane)
        _ds(m, "concrete", (a[0], a[1], za - 0.15), (b[0], b[1], zb - 0.15),
            (b[0], b[1], zb + base), (a[0], a[1], za + base), CONCRETE)
        # bars every 0.34 m
        nb = max(1, int(L / 0.34))
        for k in range(nb + 1):
            t = k / nb
            x = a[0] + dx * t; y = a[1] + dy * t; zz = za + (zb - za) * t
            hw = 0.025
            _ds(m, "metal", (x - tx * hw, y - ty * hw, zz + base),
                (x + tx * hw, y + ty * hw, zz + base),
                (x + tx * hw, y + ty * hw, zz + h - 0.04),
                (x - tx * hw, y - ty * hw, zz + h - 0.04), METAL)
        # top rail
        _ds(m, "metal", (a[0], a[1], za + h - 0.05), (b[0], b[1], zb + h - 0.05),
            (b[0], b[1], zb + h), (a[0], a[1], za + h), METAL)
    # posts
    np_ = max(2, int(round(sum(math.dist(pts[i], pts[i + 1]) for i in range(n - 1)) / 2.5)) + 1)
    for k in range(np_):
        t = k / (np_ - 1)
        s = t * sum(math.dist(pts[i], pts[i + 1]) for i in range(n - 1))
        acc = 0.0
        for i in range(n - 1):
            L = math.dist(pts[i], pts[i + 1])
            if acc + L >= s - 1e-9:
                u = (s - acc) / L
                x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u
                y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u
                m.box("metal", (x, y, z[i] + (z[i + 1] - z[i]) * u + (base + h + 0.06) / 2),
                      (0.08, 0.08, h + 0.06 - base), 0, METAL, bottom=False)
                break
            acc += L


def _leaf(m, hx, hy, ang, w):
    """One metal gate leaf, hinged at (hx, hy), axis along ang radians."""
    c, s = math.cos(ang), math.sin(ang)
    z = ground(hx, hy)
    h = 1.5

    def pt(u, v):
        return (hx + u * c, hy + u * s, z + v)

    _ds(m, "metal", pt(0, 0.10), pt(w, 0.10), pt(w, 0.17), pt(0, 0.17), GATE_COL)
    _ds(m, "metal", pt(0, h - 0.07), pt(w, h - 0.07), pt(w, h), pt(0, h), GATE_COL)
    _ds(m, "metal", pt(0, 0.10), pt(0.05, 0.10), pt(0.05, h), pt(0, h), GATE_COL)
    _ds(m, "metal", pt(w - 0.05, 0.10), pt(w, 0.10), pt(w, h), pt(w - 0.05, h), GATE_COL)
    nb = max(3, int(w / 0.3))
    for k in range(1, nb):
        u = w * k / nb
        _ds(m, "metal", pt(u, 0.17), pt(u + 0.04, 0.17), pt(u + 0.04, h - 0.07), pt(u, h - 0.07), GATE_COL)


def _gate(m):
    """Posts + open leaves + the stub that meets the shared run."""
    gx, gy = GATE
    ux, uy = BOUND
    ang0 = math.atan2(uy, ux)
    rot = math.degrees(ang0)
    for s in (-POST_HALF, POST_HALF):
        px, py = _pt(gx, gy, ux, uy, s)
        m.box("concrete", (px, py, ground(px, py) + 0.95), (0.24, 0.24, 1.9), rot, CONCRETE, bottom=False)
    # leaves parked open into the yard (fanned, no collision)
    _leaf(m, *_pt(gx, gy, ux, uy, POST_HALF), ang0 + math.radians(78), 1.5)
    _leaf(m, *_pt(gx, gy, ux, uy, -POST_HALF), ang0 + math.radians(97), 1.4)
    # stub from the north post to where the shared metal run ends
    sx, sy = _pt(gx, gy, ux, uy, POST_HALF)
    n = 6
    pts = [(sx + (FENCE_END[0] - sx) * k / n, sy + (FENCE_END[1] - sy) * k / n) for k in range(n + 1)]
    _bar_run(m, pts, GATE_H)


def _flag(m, x, y):
    """8 m pole with the Bulgarian tricolour hanging toward the street."""
    z = ground(x, y)
    m.box("concrete", (x, y, z + 0.09), (0.55, 0.55, 0.18), 0, CONCRETE)
    m.tube("metal", [(x, y, z), (x, y, z + 8.0)], 0.055, 6, "#9aa0a4")
    top = z + 7.86
    for col, d0 in (("#e8e6e0", 0.0), ("#38855a", 0.26), ("#b8433a", 0.52)):
        z0 = top - d0
        _ds(m, "flat", (x + 0.06, y, z0), (x + 0.78, y, z0 - 0.03),
            (x + 0.78, y, z0 - 0.29), (x + 0.06, y, z0 - 0.26), col)
        _ds(m, "flat", (x + 0.78, y, z0 - 0.03), (x + 1.5, y + 0.10, z0 - 0.10),
            (x + 1.5, y + 0.10, z0 - 0.36), (x + 0.78, y, z0 - 0.29), col)


def _hoop(m, x, y):
    """Street basketball hoop: pole, arm, board facing east-west, rim."""
    z = ground(x, y)
    m.tube("metal", [(x, y, z), (x, y, z + 3.5)], 0.07, 6, "#666c72")
    m.box("metal", (x + 0.19, y, z + 3.40), (0.44, 0.08, 0.08), 0, "#666c72")
    m.box("flat", (x + 0.42, y, z + 3.15), (0.06, 1.05, 0.72), 0, "#ddd9cf")
    m.box("metal", (x + 0.56, y, z + 2.88), (0.26, 0.45, 0.035), 0, "#b5622d")


def _paving(m, clip):
    """Paved path gate -> main facade, and the chapel forecourt."""
    g = LineString(PATH).buffer(1.05, cap_style=2, join_style=2).intersection(clip)
    if not g.is_empty:
        m.drape("paving", g, 0.14, 2.0)
    x0, y = CHAPEL_DOOR
    f = sbox(x0, y - 1.5, FORECOURT, y + 1.5).intersection(clip)
    if not f.is_empty:
        m.drape("paving", f, 0.13, 2.0)


# ------------------------------------------------------------------ entry points
def build(cell, m, lod):
    if lod:
        return
    bx = D.cells[cell]["bounds"]
    clip = sbox(bx[0], bx[1], bx[2], bx[3])
    _gate(m)
    _flag(m, *FLAG)
    _hoop(m, *HOOP)
    _paving(m, clip)


def place(cell):
    g = ground
    x, y = -1860.6, -2994.3          # both benches on the forecourt paving
    yield "furniture/bench", x, y, g(x, y) + 0.13, 180, 1.0
    x, y = -1860.6, -2992.7
    yield "furniture/bench", x, y, g(x, y) + 0.13, 180, 1.0
    x, y = -1847.2, -2950.6
    yield "furniture/bin_steel", x, y, g(x, y), 30, 1.0
    x, y = -1843.8, -2949.0
    yield "furniture/bus_sign", x, y, g(x, y) + 0.13, 0, 1.0
    x, y = -1846.0, -2950.9
    yield "furniture/bollard", x, y, g(x, y), 0, 1.0
    x, y = -1846.4, -2953.3
    yield "furniture/bollard", x, y, g(x, y), 0, 1.0