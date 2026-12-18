"""c42_-22: the 110 kV edge of the business park - one lattice tower on the
substation's north side, two portal gantries at the yard wall and the catenary
spans between them (all from D.lines power=portal / power=line, D.points tower).

Visible parts (street renders + map data):
  tower   barrel lattice, base 6 x 6 m, waist 2.8 m at z 20, arms E-W at z 20
          (half span 5.8) and z 26 (half span 4.2), peak to z 31, red beacon
  portal  two steel gantries, posts to z 9.4, beam along the mapped 3 points
  wires   3 conductors per span, r 2.5 cm, sag 0.6 m, porcelain insulators
  pad     gravel rectangle under the tower, 4 concrete foundation blocks
"""
import math
from ks import Mesh, Wall, D, ground, rng, surfaces
from shapely.geometry import Point

# ---------------------------------------------------------------- constants
TOW = (6753.2, -5917.8)                       # lattice tower centre
BASE_HW, WAIST_HW, MAST_HW = 3.0, 1.4, 0.9    # half widths
Z_WAIST, Z_MAST, Z_PEAK, Z_TIP = 20.0, 27.0, 31.0, 33.0
ARM1, ARM1_HW = 20.0, 5.8                     # lower cross-arm: z, half span
ARM2, ARM2_HW = 26.0, 4.2                     # upper cross-arm
INSUL = 0.7                                   # insulator string length
SAG = 0.6                                     # conductor sag mid-span
PORTALS = [                                   # mapped power=portal, shifted 0.9 m N off the house wall
    [(6758.5, -5925.0), (6761.4, -5925.0), (6763.4, -5925.1)],
    [(6749.1, -5924.2), (6751.6, -5924.3), (6753.9, -5924.4)],
]
SPANS = [                                     # (portal index, side -1 west / +1 east, arm level)
    (0, +1, ARM1), (1, -1, ARM1),
]
PAD_HW = 5.2                                  # gravel pad half extent
STEEL = "#9aa0a3"                             # galvanised lattice
WIRE = "#43464a"
CONC = "#a8a094"

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "parking": 0.0, "pitch": 0.06, "playground": 0.06, "flowerbed": 0.06,
       "water": -0.6, "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06,
       "yard": 0.06, "bare": 0.0, "industrial": 0.0}
_ORDER = ("pavement", "path_paved", "cycleway", "steps", "parking", "pitch", "playground",
          "flowerbed", "water", "path_unpaved", "grass", "wood", "yard", "bare", "industrial")


def surf_z(sf, x, y, extra=0.0):
    p = Point(x, y)
    for k in _ORDER:
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(p):
            return float(ground(x, y)) + _DZ.get(k, 0.0) + extra
    return float(ground(x, y)) + 0.02 + extra


def _corner(t, i, hw):
    """corner i (0..3) of a square half-width hw around the tower, in world x,y"""
    sx, sy = ((-1, -1), (1, -1), (1, 1), (-1, 1))[i]
    return (t[0] + sx * hw, t[1] + sy * hw)


def _lattice_tower(m, x0, y0, z0, lod):
    """barrel-type 110 kV tower: 4 battered legs, X bracing, two E-W cross-arms"""
    r_leg = 0.09 if lod == 0 else 0.12
    r_mem = 0.05 if lod == 0 else 0.07
    sides = 4
    # legs: base -> waist -> mast top
    for i in range(4):
        a = _corner((x0, y0), i, BASE_HW); b = _corner((x0, y0), i, WAIST_HW); c = _corner((x0, y0), i, MAST_HW)
        m.tube("metal", [(a[0], a[1], z0), (b[0], b[1], z0 + Z_WAIST)], r_leg, sides, STEEL)
        m.tube("metal", [(b[0], b[1], z0 + Z_WAIST), (c[0], c[1], z0 + Z_MAST)], r_leg, sides, STEEL)
    # peak pyramid + tip
    for i in range(4):
        a = _corner((x0, y0), i, MAST_HW)
        m.tube("metal", [(a[0], a[1], z0 + Z_MAST), (x0, y0, z0 + Z_PEAK)], r_mem, sides, STEEL)
    m.tube("metal", [(x0, y0, z0 + Z_PEAK), (x0, y0, z0 + Z_TIP)], 0.035, 4, STEEL)
    m.tri("light_red", [(x0 - 0.09, y0, z0 + Z_TIP), (x0 + 0.09, y0, z0 + Z_TIP), (x0, y0, z0 + Z_TIP + 0.22),
                        (x0, y0 - 0.09, z0 + Z_TIP), (x0, y0 + 0.09, z0 + Z_TIP), (x0, y0, z0 + Z_TIP + 0.22)],
          color="#d43a2e")
    if lod:                                   # lod 1: no bracing, no arms detail
        return
    # horizontal struts + X bracing, two panels on the legs, one on the mast
    levels = [(0.0, BASE_HW), (Z_WAIST * 0.5, (BASE_HW + WAIST_HW) / 2), (Z_WAIST, WAIST_HW), (Z_MAST, MAST_HW)]
    for (zA, hwA), (zB, hwB) in zip(levels[:-1], levels[1:]):
        for i in range(4):
            j = (i + 1) % 4
            a, b = _corner((x0, y0), i, hwA), _corner((x0, y0), j, hwA)
            c, d = _corner((x0, y0), i, hwB), _corner((x0, y0), j, hwB)
            m.tube("metal", [(a[0], a[1], z0 + zA), (b[0], b[1], z0 + zA)], r_mem, sides, STEEL)      # strut
            m.tube("metal", [(a[0], a[1], z0 + zA), (d[0], d[1], z0 + zB)], r_mem * 0.8, 3, STEEL)    # X
            m.tube("metal", [(b[0], b[1], z0 + zA), (c[0], c[1], z0 + zB)], r_mem * 0.8, 3, STEEL)
    # cross-arms (E-W) with bracing up to the legs
    for z, hw in ((ARM1, ARM1_HW), (ARM2, ARM2_HW)):
        for sgn in (-1, 1):
            tip = (x0 + sgn * hw, y0, z0 + z)
            m.tube("metal", [(x0 + sgn * WAIST_HW, y0, z0 + z), tip], 0.07, sides, STEEL)
            m.tube("metal", [(x0 + sgn * MAST_HW, y0, z0 + min(z + 3.5, Z_MAST)), tip], r_mem, 3, STEEL)
            m.tube("metal", [(x0 + sgn * hw * 0.55, y0, z0 + z), (x0 + sgn * WAIST_HW, y0, z0 + z - 2.2)], r_mem, 3, STEEL)
    # peak bracing from the arms' tips up the mast
    for sgn in (-1, 1):
        m.tube("metal", [(x0 + sgn * ARM1_HW, y0, z0 + ARM1), (x0 + sgn * MAST_HW, y0, z0 + Z_MAST)], r_mem, 3, STEEL)


def _insulator(m, x, y, z):
    """porcelain suspension string hanging z metres below the arm tip"""
    m.tube("flat", [(x, y, z), (x, y, z - INSUL)], 0.045, 6, "#b6b1a4")
    for k in range(3):
        zz = z - 0.18 - k * 0.2
        m.revolve("flat", [(0.09, zz), (0.11, zz - 0.04), (0.07, zz - 0.08)], (x, y, 0), 8, "#c2bdb0")


def _span(m, p0, p1, lod):
    """3 sagging conductors from portal beam p0 to tower arm tip p1 (3-tuples)"""
    n = 8 if lod == 0 else 4
    for k in (-1, 0, 1) if lod == 0 else (0,):
        o = 0.85 * k
        a = (p0[0] + o, p0[1], p0[2])
        b = (p1[0] + 0.22 * k, p1[1], p1[2])
        pts = []
        for i in range(n + 1):
            t = i / n
            x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
            z = a[2] + (b[2] - a[2]) * t - SAG * 4 * t * (1 - t)
            pts.append((x, y, z))
        m.tube("metal_dark", pts, 0.025, 3, WIRE, caps=False)


def build(cell, m, lod):
    sf = surfaces(cell)
    r = rng(cell, "power")
    z0 = float(ground(*TOW))

    # ------------------------------------------------ gravel pad + foundations
    pad = []
    for i in range(10):
        a = i * math.pi / 5 + 0.3
        d = PAD_HW * (0.92 + 0.16 * r.random())
        pad.append((TOW[0] + d * math.cos(a), TOW[1] + d * math.sin(a)))
    m.polygon("gravel", pad, z0 + 0.10, color="#b3a892")
    for i in range(4):
        c = _corner(TOW, i, BASE_HW)
        m.box("concrete", (c[0], c[1], z0 + 0.12), (1.15, 1.15, 0.36), 0.0, CONC)

    # ------------------------------------------------ tower
    _lattice_tower(m, TOW[0], TOW[1], z0 + 0.28, lod)

    # ------------------------------------------------ portal gantries + spans
    attach = {}                                # (portal idx) -> beam mid top point
    for pi, pts in enumerate(PORTALS):
        pz = float(ground(pts[1][0], pts[1][1]))
        for p in (pts[0], pts[-1]):
            m.tube("metal", [(p[0], p[1], pz + 0.02), (p[0], p[1], pz + 9.3)], 0.12, 6, STEEL)
            m.box("concrete", (p[0], p[1], pz + 0.08), (0.55, 0.55, 0.3), 0.0, CONC)
        m.tube("metal", [(p[0], p[1], pz + 9.42) for p in pts], 0.09, 6, STEEL)
        m.tube("metal", [(pts[0][0], pts[0][1], pz + 8.4), (pts[1][0], pts[1][1], pz + 9.36)], 0.05, 3, STEEL)
        m.tube("metal", [(pts[-1][0], pts[-1][1], pz + 8.4), (pts[1][0], pts[1][1], pz + 9.36)], 0.05, 3, STEEL)
        attach[pi] = (pts[1][0], pts[1][1], pz + 9.55)

    for pi, sgn, armz in SPANS:
        tip = (TOW[0] + sgn * (ARM1_HW if armz == ARM1 else ARM2_HW), TOW[1], z0 + 0.28 + armz - INSUL)
        _insulator(m, tip[0], tip[1], z0 + 0.28 + armz)
        _span(m, attach[pi], tip, lod)


def place(cell):
    sf = surfaces(cell)
    # a small electric cabinet by the "Бизнес парк София" stop, facing the road
    x, y = 6770.0, -5916.0
    yield "furniture/cabinet", x, y, surf_z(sf, x, y), 250.0, 1.0