"""c27_17 — the National Assembly square: the parliament palace, the university
corner, the memorial steles and the lawns south of the assembly.
The palace's plaza-facing facade gets its classical dress (base course, cornices,
a central portal with three arched doors and the inscription band, urns, steps),
the plaza is paved, clipped hedges and candelabra lamps stand in front, and a row
of flagpoles (Bulgaria / EU) crosses the plaza. Worn gravel paths cross the lawns
east of the square; bins by the plaza and the campus gate.

Standalone file: helpers are copied, nothing is imported from other cell files."""
import math
import shapely
from shapely.geometry import LineString, box as sbox
from ks import D, ground, rng
from ks.mesh import Wall
from ks.kit import hedge
from ks.data import surfaces
from signs import sign_uv

FLAG_W, FLAG_G, FLAG_R = "#e9e5da", "#226b45", "#c22b23"   # Bulgarian tricolour
FLAG_EU = "#24468e"                                        # EU blue (stars too small to read)
WALL, WALL2, TRIM = "#e9e2d0", "#f4eeda", "#d9d1bd"        # parliament plaster, sun-faded
WOOD, WOOD2 = "#6b4a2a", "#4e331b"                         # the entrance doors
INSCRIPTION = "СЪЕДИНЕНИЕТО ПРАВИ СИЛАТА"                  # over the central doors
PARL = "w1457152034"

# ---------------------------------------------------------------- helpers (standalone)
def _paths(m, cell, segs, mat="gravel", dz=.08, w=1.4, lod=0):
    cut = shapely.union_all([b.poly() for b in D.in_cell("buildings", cell)])
    for pts in segs:
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).difference(cut)
        if g.is_empty:
            continue
        m.drape(mat, g, dz=dz, step=2 if lod == 0 else 5)

def _flagpole(m, x, y, h, colours, rot, lod=0):
    """Pole with a concrete base and a flag hanging from the top, waving to one side."""
    z = ground(x, y)
    s = 8 if lod == 0 else 4
    m.box("concrete", (x, y, z + .07), (.45, .45, .30))
    m.tube("metal", [(x, y, z - .2), (x, y, z + h)], .06, s, "#b9bcbe")
    m.revolve("metal", [(.09, 0), (.09, .12), (0, .2)], (x, y, z + h), s, "#b9bcbe")
    a = math.radians(rot)
    dx, dy = math.cos(a), math.sin(a)                    # wind direction
    nx, ny = -dy, dx
    L, H, n = 2.3, 1.5, 4                                # length, height, wave segments
    zt = z + h - .15
    for i, col in enumerate(colours):                    # horizontal stripes, top to bottom
        v0 = zt - H * (i + 1) / 3; v1 = zt - H * i / 3
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            s0 = .10 * math.sin(t0 * 5.0) * (1 - t0); s1 = .10 * math.sin(t1 * 5.0) * (1 - t1)
            d0, d1 = -.14 * t0, -.14 * t1                # the far end sags
            q = [(x + dx * L * t0 + nx * s0, y + dy * L * t0 + ny * s0, v1 + d0),
                 (x + dx * L * t1 + nx * s1, y + dy * L * t1 + ny * s1, v1 + d1),
                 (x + dx * L * t1 + nx * s1, y + dy * L * t1 + ny * s1, v0 + d1),
                 (x + dx * L * t0 + nx * s0, y + dy * L * t0 + ny * s0, v0 + d0)]
            m.quad("fabric", *q, col)

def _urn(m, w, u, v):
    """Stone urn on a cornice."""
    x, y, z = w.at(u, v, .12)
    m.revolve("flat", [(.0, 0), (.15, 0), (.19, .09), (.10, .30), (.16, .36), (.06, .41), (.0, .44)],
              (x, y, z), 10, TRIM)

def _candelabra(m, w, u, n, lod=0):
    """Two-arm lamp post on the plaza, as in front of the entrance."""
    x, y, z = w.at(u, 0, n)
    z = ground(x, y)
    s = 8 if lod == 0 else 4
    m.box("concrete", (x, y, z + .09), (.34, .34, .34))
    m.tube("metal_dark", [(x, y, z), (x, y, z + 3.1)], .06, s)
    t = w.d
    for sg in ((-1, 1) if lod == 0 else (0,)):
        lx, ly = x + t[0] * sg * .55, y + t[1] * sg * .55
        if sg:
            m.tube("metal_dark", [(x, y, z + 2.72), (lx, ly, z + 2.86)], .035, 6)
            m.box("metal_dark", (lx, ly, z + 2.83), (.30, .30, .07))
        m.box("flat", (lx, ly, z + 2.62), (.24, .24, .34), color="#f2e7c8")
    if lod == 0:
        m.tube("metal_dark", [(x, y, z + 3.1), (x, y, z + 3.42)], .035, 6)

def _facade_walls(b):
    """The outline edges that face away from the building centre and are long
    enough for dress: the plaza-facing (south-west) chain and the south-east side."""
    R = b.ring
    area = sum(R[i][0] * R[(i + 1) % len(R)][1] - R[(i + 1) % len(R)][0] * R[i][1] for i in range(len(R))) / 2
    flip = area < 0
    out = []
    for i in range(len(R)):
        p, q = (R[(i + 1) % len(R)], R[i]) if flip else (R[i], R[(i + 1) % len(R)])
        L = math.dist(p, q)
        if L < 3:
            continue
        nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L
        if ny < -0.2:
            out.append((Wall(p, q, b.z0, b.z1), nx, ny, L))
    return out

def _portal(m, w, lod):
    """Central portal: projecting body, pilasters, three arched doors, entablature
    with the inscription, attic and urns — the photo-facade of the assembly."""
    L, H, zg = w.L, w.H, w.z0 + (b_zg(w))
    PW = min(9.6, L - 2.0)
    u0 = (L - PW) / 2
    m.block("flat", w, u0, 0, PW, 6.6, 0, .30, WALL2)               # projecting body
    m.block("flat", w, u0, 0, PW, .9, 0, .34, TRIM)                 # portal base
    m.block("flat", w, u0, .9, .8, 5.7, 0, .45, WALL2)              # pilasters
    m.block("flat", w, u0 + PW - .8, .9, .8, 5.7, 0, .45, WALL2)
    m.block("flat", w, u0 - .1, 4.9, PW + .2, 1.7, 0, .26, WALL2)   # entablature
    hs, ws = 1.15, 4.6                                              # inscription band
    m.quad("sign", w.at((L - ws) / 2, 5.15, .28), w.at((L - ws) / 2 + ws, 5.15, .28),
           w.at((L - ws) / 2 + ws, 5.15 + hs, .28), w.at((L - ws) / 2, 5.15 + hs, .28),
           uv=sign_uv(INSCRIPTION))
    for c in (u0 + 1.85, u0 + 4.8, u0 + 7.75):                      # three arched doors
        m.block("flat", w, c - .85, 0, 1.7, 2.7, .12, .14, WOOD)    # leaf, set back in the portal
        m.block("flat", w, c - 1.03, 0, .18, 3.55, .12, .30, WALL2) # jambs and lintel
        m.block("flat", w, c + .85, 0, .18, 3.55, .12, .30, WALL2)
        m.block("flat", w, c - 1.03, 3.55, 2.06, .25, .12, .30, WALL2)
        ctr = w.at(c, 2.7, .13)                                     # fanlight over the door
        for k in range(6):
            a0, a1 = math.pi * k / 6, math.pi * (k + 1) / 6
            p0 = w.at(c + .85 * math.cos(a0), 2.7 + .85 * math.sin(a0), .13)
            p1 = w.at(c + .85 * math.cos(a1), 2.7 + .85 * math.sin(a1), .13)
            m.quad("flat", ctr, p0, p1, p1, WOOD2)
    m.block("flat", w, u0 + 1.2, 6.6, PW - 2.4, 1.0, 0, .38, WALL2)  # attic above
    if lod < 2:
        if lod == 0:
            _urn(m, w, u0 + 1.6, 7.6); _urn(m, w, u0 + PW - 1.6, 7.6)
            _urn(m, w, .6, H - .05); _urn(m, w, L - .6, H - .05)
        _steps(m, w)
        for u in (u0 - 2.6, u0 + PW + 2.6):
            _candelabra(m, w, u, 5.3, lod)

def b_zg(w):
    """ground-floor level minus wall bottom: the terrain under this wall's ends."""
    return max(ground(*w.p), ground(*w.q)) - w.z0

def _steps(m, w):
    """Two stoop steps at the portal: the mapped driveway runs only 0.6 m from
    the wall, so below that the drop to the pavement is the road itself."""
    uc = w.L / 2
    for i in range(2):
        o0 = .05 + .25 * i
        cx, cy, cz = w.at(uc, 0, o0 + .125)
        m.box("flat", (cx, cy, w.z0 + b_zg(w) - .34 * i - .17), (10.0, .25, .34), rot=w.angle, color=TRIM)

def _paved_plaza(m, lod):
    """The assembly's plaza: paved slabs over the bare dirt, between the mapped
    hard surfaces (roads, pavements, paths, flowerbeds) and the palace."""
    keep = ["carriageway", "parking", "pavement", "path_paved", "path_unpaved",
            "steps", "tram_bed", "water", "flowerbed"]
    cut = [b.poly() for b in D.buildings]
    sf = surfaces("c27_17")
    for k in keep:
        if sf.get(k) is not None:
            cut.append(sf[k])
    g = sbox(3600, 1814, 3678, 1862).difference(shapely.union_all(cut))
    if not g.is_empty:
        m.drape("paving", g, dz=.10, step=2 if lod == 0 else 3.5, color="#b6afa2")

# ---------------------------------------------------------------- geometry
POLES = [                                           # on the plaza south of the parliament
    (3607, 1835), (3612, 1835), (3617, 1835), (3650, 1835), (3656, 1835), (3662, 1835),
]
PATH_A = [(3660, 1830), (3675, 1822), (3695, 1818), (3715, 1824), (3735, 1836), (3750, 1852), (3758, 1870)]
PATH_B = [(3672, 1845), (3674, 1875), (3673, 1900), (3676, 1930), (3690, 1952), (3720, 1960), (3745, 1962)]

def build(cell, m, lod):
    _paths(m, cell, [PATH_A, PATH_B], mat="gravel", dz=.08, w=1.4, lod=lod)
    _paved_plaza(m, lod)
    for i, (x, y) in enumerate(POLES):
        colours = [FLAG_EU] * 3 if i in (2, 4) else [FLAG_W, FLAG_G, FLAG_R]
        _flagpole(m, x, y, 9.0, colours, rot=-35 + 8 * (i % 3), lod=lod)
    b = D.by_id.get(PARL)
    if b is None:
        return
    r = rng(b.id, "facade")
    portal = None
    for w, nx, ny, L in _facade_walls(b):
        if min(w.p[0], w.q[0]) < 3599:                             # west of the cell line: c26_17 dresses it
            continue
        vg = min(ground(*w.p), ground(*w.q)) - w.z0
        m.block("flat", w, 0, vg, w.L, 1.4, 0, .06, TRIM)           # base course
        m.block("flat", w, 0, w.H - .55, w.L, .5, 0, .16, WALL2)    # top cornice
        if ny < -0.8 and L > 10:                                    # the plaza-facing chain
            if lod == 0:
                m.block("flat", w, 0, vg + 4.3, w.L, .22, 0, .10, WALL2)
            if portal is None or L > portal[3]:
                portal = (w, nx, ny, L)
    if portal and lod < 2:
        _portal(m, portal[0], lod)
        w = portal[0]
        for u0, u1 in ((-3.5, 2.6), (7.0, min(w.L + 3.0, 18.4))):   # clipped hedges along the drive
            P = [w.at(u0, 0, 6.1)[:2], w.at(u1, 0, 6.1)[:2]]
            hedge(m, P, [ground(*p) for p in P], .85, lod, r, half=.45)

# ---------------------------------------------------------------- props
BINS = [(3630, 1838, 20), (3668, 1836, 70), (3676, 1926, 110)]

def place(cell):
    for x, y, rot in BINS:
        z = ground(x, y) + (.10 if x < 3678 and y < 1862 else .09)   # the first two stand on the paving
        yield "furniture/bin_steel", x, y, z, rot, 1.0