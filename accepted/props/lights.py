"""Street lamps, traffic signals and road signs for Krasno Selo.

Props
-----
lamp_steel    grey-green octagonal steel pole, curved arm, LED head
lamp_steel2   ... with two opposite arms
lamp_conc     tapered concrete pole with a side-mounted sodium head (side streets)
lamp_park     short green park lantern
signal        corner signal: 3-light car head + 2-light pedestrian head + backplate
signal_arm    mast with an overhead arm and two hung heads facing the traffic (wide roads)
sign_giveway  give-way triangle on a pole
sign_priority priority-road diamond
sign_crossing blue zebra-crossing square
sign_nopark   no-parking circle
sign_speed30/40/50  speed-limit circles
street_NNN    street-name plate (white on blue) per named street

Data: D.points['light_pole'] (h, arms, arm_dir, material), D.points['traffic_signals'],
D.points['crossing'], D.points['give_way']; roads give widths, directions and names.
Nothing is placed on a carriageway or inside a building (checked with surfaces()).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, surfaces, cell_box, Mesh
from signs import sign_uv

# ---- colours (muted, sun-faded) ----
POLE = '#79837c'      # grey-green painted steel
POLE2 = '#6a736d'
CONC = '#b4b1a8'      # concrete pole
PARKC = '#49544d'     # park lantern green
DARK = '#26292c'      # signal housings
PLATE = '#a9adaf'     # galvanised back plates
BLUE = '#2b57a5'      # street-name plate blue
WHITE = '#e8ecef'

def _clamp(v, a, b): return max(a, min(b, v))

# ------------------------------------------------------------------ geometry
def _pole(m, mat, h, r0, r1, color, sides=8, z0=-.25):
    """Tapered pole from below ground up to h."""
    m.tube(mat, [[0, 0, z0], [0, 0, h * .55], [0, 0, h]], [r0 * 1.3, r0, r1], sides=sides, color=color)

def _pole1(m, mat, h, r, color, sides=6, z0=-.25):
    m.tube(mat, [[0, 0, z0], [0, 0, h]], r, sides=sides, color=color)

def _arm(m, mat, h, reach, color, sgn=1, rise=.5):
    """Curved arm from the pole top towards +x (sgn=-1: towards -x); returns the tip."""
    pts = [[sgn * reach * f, 0, h + rise * g] for f, g in
           ((0, -.10), (.30, .50), (.62, .95), (.88, .90), (1, .72))]
    m.tube(mat, pts, .042, sides=4, color=color)
    return pts[-1]

def _head(m, led, x, z, hcolor='#4e5457'):
    """Luminaire at (x, z): led = wide flat bar, else a small sodium box; glowing lens below."""
    L, W, H = (.66, .26, .10) if led else (.46, .21, .15)
    m.box('metal', (x, 0, z), (L, W, H), color=hcolor, bottom=False)
    a = (x - (L - .10) / 2, -(W - .06) / 2, z - H / 2 - .004)
    b = (x + (L - .10) / 2, -(W - .06) / 2, z - H / 2 - .004)
    c = (x + (L - .10) / 2, (W - .06) / 2, z - H / 2 - .004)
    d = (x - (L - .10) / 2, (W - .06) / 2, z - H / 2 - .004)
    m.quad('lamp', a, d, c, b)                      # faces down

def _fx(m, mat, y, z, w, h, x, color=None):
    """Quad facing +x: lower-left (y, z), w along y, h up, in the plane x."""
    m.quad(mat, (x, y, z), (x, y + w, z), (x, y + w, z + h), (x, y, z + h), color)

def _fy(m, mat, x, z, w, h, y, color=None):
    """Quad facing +y."""
    m.quad(mat, (x + w, y, z), (x, y, z), (x, y, z + h), (x + w, y, z + h), color)

def _visor(m, x0, zc, hw=.15, d=.13, drop=.06):
    """Hood over a signal lens, facing +x."""
    m.quad('metal_dark', (x0, -hw, zc + .17), (x0 + d, -hw, zc + .17 - drop),
           (x0 + d, hw, zc + .17 - drop), (x0, hw, zc + .17), color=DARK)

def _circle(r, n=10):
    return [(r * math.cos(2 * math.pi * i / n + math.pi / n),
             r * math.sin(2 * math.pi * i / n + math.pi / n)) for i in range(n)]

def _sign_panel(m, poly, zc, key, t=.025):
    """Sign panel: closed polygon CCW in (y, z), centre height zc, facing +x.
    The front gets the sign-atlas uv (bilinear over the polygon bbox), rim and back plain."""
    n = len(poly)
    ys = [p[0] for p in poly]; zs = [p[1] for p in poly]
    y0, y1 = min(ys), max(ys); z0, z1 = min(zs), max(zs)
    uv = sign_uv(key)
    def U(y, z):
        a = (y - y0) / (y1 - y0) if y1 > y0 else .5
        b = (z - z0) / (z1 - z0) if z1 > z0 else .5
        u = uv[0][0] + (uv[1][0] - uv[0][0]) * a + (uv[3][0] - uv[0][0]) * b \
            + (uv[0][0] - uv[1][0] + uv[2][0] - uv[3][0]) * a * b
        v = uv[0][1] + (uv[1][1] - uv[0][1]) * a + (uv[3][1] - uv[0][1]) * b \
            + (uv[0][1] - uv[1][1] + uv[2][1] - uv[3][1]) * a * b
        return (u, v)
    cy = sum(p[0] for p in poly) / n; cz = sum(p[1] for p in poly) / n + zc
    F = [(t / 2, p[0], p[1] + zc) for p in poly]
    B = [(-t / 2, p[0], p[1] + zc) for p in poly]
    for i in range(n):
        j = (i + 1) % n
        m.tri('sign', [(t / 2, cy, cz), F[i], F[j]], [U(cy, cz), U(*poly[i]), U(*poly[j])])
        m.tri('sign', [(-t / 2, cy, cz), B[j], B[i]])
    for i in range(n):
        j = (i + 1) % n
        m.quad('metal', B[i], F[i], F[j], B[j], color=PLATE)

# ------------------------------------------------------------------ lamps
def lamp_steel(m, lod):
    h = 7.2
    if lod >= 2:
        m.quad('flat', (-.06, 0, 0), (.06, 0, 0), (.06, 0, h), (-.06, 0, h), color=POLE)
        m.quad('flat', (0, -.06, 0), (0, .06, 0), (0, .06, h), (0, -.06, h), color=POLE)
        m.quad('lamp', (-.35, 0, h + .30), (.35, 0, h + .30), (.35, 0, h + .46), (-.35, 0, h + .46))
        return
    if lod == 1:
        m.tube('metal', [[0, 0, -.25], [0, 0, h]], .07, sides=6, color=POLE, caps=False)
        m.tube('metal', [[0, 0, h - .1], [.5, 0, h + .3], [1.0, 0, h + .42], [1.35, 0, h + .36]],
               .038, sides=3, color=POLE, caps=False)
        _head(m, True, 1.25, h + .24)
        return
    _pole(m, 'metal', h, .085, .055, POLE)
    tip = _arm(m, 'metal', h, 1.35, POLE)
    _head(m, True, tip[0] - .10, tip[2] - .12)

def lamp_steel2(m, lod):
    h = 7.2
    if lod >= 2:
        m.quad('flat', (-.06, 0, 0), (.06, 0, 0), (.06, 0, h), (-.06, 0, h), color=POLE)
        m.quad('flat', (0, -.35, h + .30), (0, .35, h + .30), (0, .35, h + .46), (0, -.35, h + .46))
        return
    if lod == 1:
        m.tube('metal', [[0, 0, -.25], [0, 0, h]], .075, sides=6, color=POLE, caps=False)
        for s in (1, -1):
            m.tube('metal', [[0, 0, h - .1], [s * .7, 0, h + .32], [s * 1.3, 0, h + .36]],
                   .038, sides=3, color=POLE, caps=False)
            _head(m, True, s * 1.2, h + .24)
        return
    _pole(m, 'metal', h, .09, .06, POLE)
    for s in (1, -1):
        tip = _arm(m, 'metal', h, 1.3, POLE, sgn=s)
        _head(m, True, tip[0] - .10 * s, tip[2] - .12)

def lamp_conc(m, lod):
    h = 7.4
    if lod >= 2:
        m.quad('flat', (-.08, 0, 0), (.08, 0, 0), (.08, 0, h), (-.08, 0, h), color=CONC)
        return
    if lod == 1:
        m.tube('concrete', [[0, 0, -.25], [0, 0, h]], .12, sides=6, color=CONC, caps=False)
        m.tube('concrete', [[0, 0, h - .35], [.6, 0, h - .14]], .034, sides=3, color=CONC, caps=False)
        _head(m, False, .68, h - .20, hcolor='#8b877e')
        return
    _pole(m, 'concrete', h, .15, .085, CONC)
    m.tube('concrete', [[0, 0, h - .35], [.55, 0, h - .12], [.72, 0, h - .10]], [.035, .03, .03], sides=4, color=CONC)
    _head(m, False, .78, h - .18, hcolor='#8b877e')

def lamp_park(m, lod):
    h = 3.1
    if lod >= 2:
        m.quad('flat', (-.05, 0, 0), (.05, 0, 0), (.05, 0, h + .5), (-.05, 0, h + .5), color=PARKC)
        return
    m.tube('metal', [[0, 0, -.25], [0, 0, h]], .045, sides=6, color=PARKC, caps=False)
    m.box('metal_dark', (0, 0, h + .03), (.20, .20, .06), color=DARK)
    m.prism('lamp', [(-.13, -.13), (.13, -.13), (.13, .13), (-.13, .13)], h + .06, h + .38, color='#ffe9b8')
    if lod >= 1: return
    m.prism('metal_dark', [(-.10, -.10), (.10, -.10), (.10, .10), (-.10, .10)], h + .38, h + .40, color=DARK)
    m.revolve('metal_dark', [(.015, 0), (.17, 0), (.02, .14)], (0, 0, h + .40), sides=4, color=DARK)

# ------------------------------------------------------------------ signals
def _car_head(m, zc, x=0.0, sc=1.0, lite=False):
    """3-light head facing +x at height zc."""
    w, hgt = .36 * sc, 1.02 * sc
    m.box('metal_dark', (x + .02 * sc, 0, zc), (.26 * sc, w, hgt), bottom=False, color=DARK)
    if not lite:
        # one back plate, 5 cm behind the housing (no twin surfaces -> no flicker)
        xb = x - .16 * sc
        m.quad('metal', (xb, .27 * sc, zc - .60 * sc), (xb, -.27 * sc, zc - .60 * sc),
               (xb, -.27 * sc, zc + .60 * sc), (xb, .27 * sc, zc + .60 * sc), color=PLATE)
    xf = x + .17 * sc                               # 2 cm in front of the housing face
    for dz, mat, col in ((.335 * sc, 'light_red', None), (0, 'lamp', '#ff9a2e'), (-.335 * sc, 'light_green', None)):
        _fx(m, mat, -.13 * sc, zc + dz - .13 * sc, .26 * sc, .26 * sc, xf, col)
        if not lite: _visor(m, xf, zc + dz, hw=.15 * sc)

def _ped_head(m, zc):
    """2-light pedestrian head facing +y at height zc, mounted on the pole side."""
    m.box('metal_dark', (0, .18, zc), (.24, .18, .46), bottom=False, color=DARK)
    _fy(m, 'light_red', -.08, zc + .05, .16, .16, .29)
    _fy(m, 'light_green', -.08, zc - .19, .16, .16, .29)
    m.quad('metal_dark', (-.13, .28, zc + .25), (-.13, .40, zc + .21), (.13, .40, zc + .21), (.13, .28, zc + .25), color=DARK)

def signal(m, lod):
    h = 4.35
    if lod >= 2:
        m.quad('flat', (-.07, 0, 0), (.07, 0, 0), (.07, 0, h), (-.07, 0, h), color=DARK)
        m.quad('flat', (0, -.07, 0), (0, .07, 0), (0, .07, h), (0, -.07, h), color=DARK)
        m.quad('lamp', (0, -.14, 3.2), (0, .14, 3.2), (0, .14, 3.9), (0, -.14, 3.9))
        return
    if lod == 1:
        _pole1(m, 'metal', h, .07, POLE, sides=6)
        _car_head(m, 3.55, sc=.95)
        return
    _pole(m, 'metal', h, .08, .062, POLE)
    _car_head(m, 3.55)
    _ped_head(m, 2.30)

def _hung_head(m, x, z, side, lite=False, sc=.92):
    """Car head under the arm, turned 90 deg * side so it faces along the road."""
    t = Mesh()
    _car_head(t, 0, x=0, sc=sc, lite=lite)
    m.add(t, pos=(x, 0, z), rot=90 * side)

def _mk_arm(side):
    def f(m, lod):
        mast = 9.3
        if lod >= 2:
            m.quad('flat', (-.09, 0, 0), (.09, 0, 0), (.09, 0, mast), (-.09, 0, mast), color=POLE)
            m.quad('flat', (0, -.09, 0), (0, .09, 0), (0, .09, mast), (0, -.09, mast), color=POLE)
            m.quad('flat', (0, -5.5, 8.75), (0, 5.5, 8.75), (0, 5.5, 9.0), (0, -5.5, 9.0), color=POLE)
            return
        if lod == 1:
            m.tube('metal', [[0, 0, -.25], [0, 0, mast]], .10, sides=6, color=POLE, caps=False)
            m.tube('metal', [[0, 0, 8.6], [5.5, 0, 8.95], [10.5, 0, 8.8]], .06, sides=3, color=POLE, caps=False)
            m.tube('metal_dark', [(4.8, 0, 8.9), (4.8, 0, 8.4)], .028, sides=3, color=DARK, caps=False)
            _hung_head(m, 4.8, 7.95, side, lite=True, sc=.9)
            return
        _pole(m, 'metal', mast, .125, .085, POLE)
        m.tube('metal', [[0, 0, 8.55], [3, 0, 8.95], [6, 0, 9.0], [9, 0, 8.9], [11, 0, 8.7]], .06, sides=4, color=POLE)
        m.tube('metal', [[0, 0, 6.6], [4.2, 0, 8.93]], .035, sides=3, color=POLE)
        for x in (4.6, 8.6):
            m.tube('metal_dark', [(x, 0, 8.93), (x, 0, 8.38)], .028, sides=3, color=DARK)
            _hung_head(m, x, 7.95, side, sc=.92)
    return f

signal_arm = _mk_arm(1)     # hung heads face local +y
signal_arm2 = _mk_arm(-1)   # hung heads face local -y

# ------------------------------------------------------------------ signs
def _mk_sign(key, panel, zc, h):
    def f(m, lod):
        if lod >= 2:
            m.quad('flat', (-.04, 0, 0), (.04, 0, 0), (.04, 0, h), (-.04, 0, h), color=POLE2)
            m.quad('sign', (0, -.3, zc - .3), (0, .3, zc - .3), (0, .3, zc + .3), (0, -.3, zc + .3))
            return
        _pole1(m, 'metal', h, .04, POLE2, sides=6)
        _sign_panel(m, panel, zc, key)
    return f

def _mk_street(name):
    def f(m, lod):
        if lod >= 2:
            m.quad('flat', (-.04, 0, 0), (.04, 0, 0), (.04, 0, 2.6), (-.04, 0, 2.6), color=POLE2)
            m.quad('flat', (0, -.51, 2.25), (0, .51, 2.25), (0, .51, 2.59), (0, -.51, 2.59), color=BLUE)
            return
        _pole1(m, 'metal', 2.6, .035, POLE2, sides=6)
        m.box('sign', (0, 0, 2.42), (.05, 1.02, .34), color=BLUE)
        # one white text line standing 2 cm clear of the plate until the atlas renders the name
        m.quad('flat', (.045, -.46, 2.395), (.045, .46, 2.395), (.045, .46, 2.445), (.045, -.46, 2.445), color=WHITE)
    return f

def _street_list():
    return sorted({r['tags']['name'] for r in D.roads
                   if r['tags'].get('name') and r['kind'] in
                   ('primary', 'secondary', 'tertiary', 'residential', 'unclassified')
                   and (r.get('width') or 0) >= 3})

_STREETS = _street_list()
_STREET_IDX = {nm: i for i, nm in enumerate(_STREETS)}

_GW = [(0, -.34), (.36, .30), (-.36, .30)]
_PR = [(0, -.33), (.33, 0), (0, .33), (-.33, 0)]
_SQ = [(-.29, -.29), (.29, -.29), (.29, .29), (-.29, .29)]
_CI = _circle(.30)

PROPS = {
    'lamp_steel': lamp_steel,
    'lamp_steel2': lamp_steel2,
    'lamp_conc': lamp_conc,
    'lamp_park': lamp_park,
    'signal': signal,
    'signal_arm': signal_arm,
    'signal_arm2': signal_arm2,
    'sign_giveway': _mk_sign('giveway', _GW, 2.26, 2.55),
    'sign_priority': _mk_sign('priority', _PR, 2.24, 2.5),
    'sign_crossing': _mk_sign('crossing', _SQ, 2.24, 2.5),
    'sign_nopark': _mk_sign('noparking', _CI, 2.24, 2.5),
    'sign_speed30': _mk_sign('speed30', _CI, 2.24, 2.5),
    'sign_speed40': _mk_sign('speed40', _CI, 2.24, 2.5),
    'sign_speed50': _mk_sign('speed50', _CI, 2.24, 2.5),
}
BUDGET = {n: (350, 60, 12) for n in PROPS}
for _i, _n in enumerate(_STREETS):
    PROPS['street_%03d' % _i] = _mk_street(_n)
    BUDGET['street_%03d' % _i] = (150, 60, 12)

# ------------------------------------------------------------------ placement
_DZ = {'pavement': .13, 'path_paved': .13, 'cycleway': .13, 'grass': .06, 'yard': .06,
       'wood': .06, 'flowerbed': .06, 'path_unpaved': .02}
_OKS = ('pavement', 'path_paved', 'cycleway', 'grass', 'yard', 'path_unpaved', 'parking', 'bare')
_SIDES = ('pavement', 'path_paved', 'grass', 'yard')     # where signs and signals may stand

def _sur(cell):
    c = _sur.__dict__.setdefault('c', {})
    if cell not in c:
        try: sf = surfaces(cell)
        except Exception: sf = {}
        for g in sf.values(): shapely.prepare(g)
        c[cell] = sf
    return c[cell]

def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g.contains(pt): return k
    return None

def _roads(cell):
    """Vehicle roads (id, LineString, width, kind, tags) of this cell and its neighbours."""
    r = _roads.__dict__.setdefault('c', {})
    if cell in r: return r[cell]
    x0, y0, x1, y1 = D.cells[cell]['bounds']
    sx, sy = x1 - x0, y1 - y0
    idx = {}
    for c, v in D.cells.items(): idx.setdefault(tuple(v['bounds']), c)
    near = [cell] + [idx[b] for b in ((x0 - sx, y0, x0, y1), (x1, y0, x1 + sx, y1),
                                      (x0, y0 - sy, x1, y0), (x0, y1, x1, y1 + sy)) if b in idx]
    out = []
    for c in near:
        for rd in D.in_cell('roads', c):
            if rd['kind'] in ('footway', 'steps', 'path', 'cycleway', 'pedestrian', 'rail_tram',
                              'rail_subway', 'corridor', 'track', 'bridleway', 'construction') or len(rd['pts']) < 2:
                continue
            out.append((rd['id'], LineString(rd['pts']), rd.get('width') or 6.0, rd['kind'], rd['tags']))
    r[cell] = out
    return out

def _road_near(cell, x, y):
    """Nearest vehicle road: (line, width, kind, tags, direction deg)."""
    pt = Point(x, y)
    best = None
    for rid, ln, w, kind, tags in _roads(cell):
        d = ln.distance(pt)
        if best is None or d < best[0]: best = (d, ln, w, kind, tags)
    if best is None: return None
    d, ln, w, kind, tags = best
    s = ln.project(pt)
    a = ln.interpolate(max(0, s - .6)); b = ln.interpolate(min(ln.length, s + .6))
    dirdeg = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
    return ln, w, kind, tags, dirdeg

def _roadside(sf, x, y, ddeg, maxoff=16.0, step=.4):
    """First standing spot off the carriageway, perpendicular to direction ddeg."""
    a = math.radians(ddeg + 90)
    px, py = math.cos(a), math.sin(a)
    for s in (1, -1):
        for off in np.arange(step, maxoff, step):
            x2, y2 = x + px * off * s, y + py * off * s
            c = _cls(sf, x2, y2)
            if c in _OKS: return x2, y2, c
    return None

def place(cell):
    sf = _sur(cell)
    box = cell_box(cell)
    seen = set()

    # ---------------- street lamps ----------------
    lps = [p for p in D.points['light_pole'] if p.get('cell') == cell]
    if lps:
        pts = shapely.points([[p['x'], p['y']] for p in lps])
        cls = [None] * len(lps)
        for k, g in sf.items():
            for i in np.nonzero(shapely.contains(g, pts))[0]:
                if cls[i] is None: cls[i] = k
        for p, c in zip(lps, cls):
            x, y = p['x'], p['y']
            h = p.get('h') or 6.5
            mat = p.get('material') or ''
            nudged = False
            if c not in _OKS:
                if c not in ('carriageway', None, 'tram_bed'): continue
                rn = _road_near(cell, x, y)
                if rn is None: continue
                ln, w, kind, tags, dirdeg = rn
                s = ln.project(Point(x, y))
                q = ln.interpolate(s)
                vx, vy = x - q.x, y - q.y
                vl = math.hypot(vx, vy)
                pa = math.radians(dirdeg + 90)
                dirs = ([(vx / vl, vy / vl)] if vl > .3 else []) + \
                       [(math.cos(pa), math.sin(pa)), (-math.cos(pa), -math.sin(pa))]
                spot = None
                for dx, dy in dirs:
                    for off in np.arange(.3, 9, .3):
                        x2, y2 = x + dx * off, y + dy * off
                        c2 = _cls(sf, x2, y2)
                        if c2 in _OKS: spot = (x2, y2, c2); break
                        if c2 in ('building', 'water'): break
                    if spot: break
                if spot is None: continue
                x, y, c = spot
                nudged = True
            z = ground(x, y) + _DZ.get(c, 0.0)
            rot = p.get('arm_dir') or 0.0
            if nudged:
                # re-aim the arm over the road from the new spot, like every real pole
                q2 = ln.interpolate(ln.project(Point(x, y)))
                if math.hypot(q2.x - x, q2.y - y) > .3:
                    rot = math.degrees(math.atan2(q2.y - y, q2.x - x))
            if h < 3.5:
                yield 'lamp_park', x, y, z, rot, _clamp(h / 3.1, .5, 1.3)
            elif 'Железобетонен' in mat or 'етонен' in mat:
                yield 'lamp_conc', x, y, z, rot, _clamp(h / 7.4, .62, 1.3)
            else:
                yield ('lamp_steel2' if (p.get('arms') or 1) >= 2 else 'lamp_steel'), \
                      x, y, z, rot, _clamp(h / 7.2, .62, 1.45)

    # ---------------- traffic signals ----------------
    for p in D.points['traffic_signals']:
        if p.get('cell') != cell: continue
        key = (round(p['x'] / 5), round(p['y'] / 5))
        if key in seen: continue
        rn = _road_near(cell, p['x'], p['y'])
        if rn is None: continue
        ln, w, kind, tags, dirdeg = rn
        spot = _roadside(sf, p['x'], p['y'], dirdeg)
        if spot is None: continue
        x2, y2, c = spot
        seen.add(key)
        z = ground(x2, y2) + _DZ.get(c, 0.0)
        if w >= 10.5 or kind in ('primary', 'secondary', 'tertiary'):
            rot = math.degrees(math.atan2(p['y'] - y2, p['x'] - x2))
            # the hung heads must face the approaching drivers (along the road, road_dir+180)
            wh = (dirdeg + 180) % 360
            rel = (wh - rot + 180) % 360 - 180
            yield 'signal_arm' if rel > 0 else 'signal_arm2', x2, y2, z, rot, _clamp(w / 11.5, .85, 1.3)
        else:
            yield 'signal', x2, y2, z, (dirdeg + 180) % 360, 1.0

    # ---------------- zebra crossings: crossing squares ----------------
    for p in D.points['crossing']:
        if p.get('cell') != cell: continue
        tg = p.get('tags') or {}
        if tg.get('crossing:markings', 'zebra') != 'zebra': continue
        rn = _road_near(cell, p['x'], p['y'])
        if rn is None: continue
        ln, w, kind, tags, dirdeg = rn
        if w < 5: continue
        rd = p.get('road_dir')
        if rd is None: rd = dirdeg
        a = math.radians(rd + 90)
        px, py = math.cos(a), math.sin(a)
        for s, rot in ((1, rd % 360), (-1, (rd + 180) % 360)):
            x2 = p['x'] + px * s * (w / 2 + .9); y2 = p['y'] + py * s * (w / 2 + .9)
            c = _cls(sf, x2, y2)
            if c in _SIDES:
                yield 'sign_crossing', x2, y2, ground(x2, y2) + _DZ.get(c, 0), rot, 1.0

    # ---------------- give-way junctions ----------------
    for p in D.points['give_way']:
        if p.get('cell') != cell: continue
        rn = _road_near(cell, p['x'], p['y'])
        if rn is None: continue
        ln, w, kind, tags, dirdeg = rn
        tg = p.get('tags') or {}
        travel = dirdeg + (0 if tg.get('direction') == 'backward' else 180)
        spot = _roadside(sf, p['x'], p['y'], dirdeg)
        if spot and spot[2] in _SIDES:
            x2, y2, c = spot
            yield 'sign_giveway', x2, y2, ground(x2, y2) + _DZ.get(c, 0), (travel + 180) % 360, 1.0
        # the road this one gives way to
        pt = Point(p['x'], p['y'])
        cands = []
        for rid2, ln2, w2, kind2, tags2 in _roads(cell):
            if ln2 is ln or ln2.distance(pt) > 30: continue
            s2 = ln2.project(pt)
            p2a = ln2.interpolate(max(0, s2 - .6)); p2b = ln2.interpolate(min(ln2.length, s2 + .6))
            d2 = math.degrees(math.atan2(p2b.y - p2a.y, p2b.x - p2a.x))
            if abs((d2 - dirdeg + 180) % 360 - 180) < 35: continue
            inter = ln.intersection(ln2)
            gp = [g for g in getattr(inter, 'geoms', [inter]) if g.geom_type == 'Point']
            if not gp: continue
            rank = w2 + (4 if kind2 in ('primary', 'secondary', 'tertiary') else 0)
            cands.append((rank, ln2, w2, tags2, gp[0]))
        if not cands: continue
        cands.sort(key=lambda t: -t[0])
        _, ln2, w2, tags2, J = cands[0]
        jk = (round(J.x / 8), round(J.y / 8))
        if jk in seen or not box.contains(J): continue
        seen.add(jk)
        sJ = ln2.project(J)
        u0 = ln2.interpolate(max(0, sJ - 1)).coords[0]; u1 = ln2.interpolate(min(ln2.length, sJ + 1)).coords[0]
        ux, uy = u1[0] - u0[0], u1[1] - u0[1]
        ul = math.hypot(ux, uy) or 1
        ux, uy = ux / ul, uy / ul
        rx, ry = uy, -ux                                    # right of travel +u
        # priority diamond on the main road, 12 m before the junction
        qx, qy = J.x - ux * 12 + rx * (w2 / 2 + .8), J.y - uy * 12 + ry * (w2 / 2 + .8)
        c = _cls(sf, qx, qy)
        if c in _SIDES:
            yield 'sign_priority', qx, qy, ground(qx, qy) + _DZ.get(c, 0), \
                  math.degrees(math.atan2(-uy, -ux)) % 360, 1.0
        # no parking 14 m past the junction, same side
        nx, ny = J.x + ux * 14 + rx * (w2 / 2 + .8), J.y + uy * 14 + ry * (w2 / 2 + .8)
        c = _cls(sf, nx, ny)
        if c in _SIDES:
            yield 'sign_nopark', nx, ny, ground(nx, ny) + _DZ.get(c, 0), \
                  math.degrees(math.atan2(uy, ux)) % 360, 1.0
        # speed limit on the side road, 18 m before the junction
        sJ1 = ln.project(J)
        best = None
        for s in (sJ1 - 18, sJ1 + 18):
            q = ln.interpolate(_clamp(s, 0, ln.length))
            if ln2.distance(q) < 6: continue
            if best is None or ln2.distance(q) > ln2.distance(best): best = q
        if best is not None:
            q = best
            tx, ty = J.x - q.x, J.y - q.y
            tl = math.hypot(tx, ty) or 1
            tx, ty = tx / tl, ty / tl
            sx2, sy2 = q.x + ty * (w / 2 + .8), q.y - tx * (w / 2 + .8)
            c = _cls(sf, sx2, sy2)
            if c in _SIDES:
                v = str(tags.get('maxspeed') or tags2.get('maxspeed') or 40)
                nm = 'sign_speed' + (v if v in ('30', '40', '50') else '40')
                yield nm, sx2, sy2, ground(sx2, sy2) + _DZ.get(c, 0), \
                      math.degrees(math.atan2(-ty, -tx)) % 360, 1.0

    # ---------------- street-name plates at junctions ----------------
    rs, tree = _named_tree()
    for rid, nm, kind, w, ln, cell_of in rs:
        if cell_of != cell: continue
        for i in tree.query(ln.buffer(4)):
            b = rs[i]
            if b[0] <= rid or not ln.intersects(b[4]): continue
            inter = ln.intersection(b[4])
            gp = [g for g in getattr(inter, 'geoms', [inter]) if g.geom_type == 'Point']
            if not gp: continue
            J = gp[0]
            if not box.contains(J): continue
            jk = (rid, b[0], round(J.x / 6), round(J.y / 6))
            if jk in seen: continue
            seen.add(jk)
            sa, sb = ln.project(J), b[4].project(J)
            ends = []
            for da, db in ((4, 4), (4, -4), (-4, 4), (-4, -4)):
                pa = ln.interpolate(_clamp(sa + da, 0, ln.length)).coords[0]
                pb = b[4].interpolate(_clamp(sb + db, 0, b[4].length)).coords[0]
                ends.append((pa, pb))
            for (ax, ay), (bx, by) in ends:
                dx, dy = ax - J.x + bx - J.x, ay - J.y + by - J.y
                dl = math.hypot(dx, dy) or 1
                cx, cy = J.x + dx / dl * 3.5, J.y + dy / dl * 3.5
                c = _cls(sf, cx, cy)
                if c in _SIDES:
                    t = (bx - J.x, by - J.y) if w < b[3] else (ax - J.x, ay - J.y)
                    tl = math.hypot(*t) or 1
                    rot = math.degrees(math.atan2(-t[1] / tl, -t[0] / tl)) % 360
                    yield 'street_%03d' % _STREET_IDX[nm], cx, cy, \
                          ground(cx, cy) + _DZ.get(c, 0), rot, 1.0
                    break

_NAMED = None
def _named_tree():
    global _NAMED
    if _NAMED is None:
        rs = []
        for r in D.roads:
            nm = r['tags'].get('name')
            if nm and r['kind'] in ('primary', 'secondary', 'tertiary', 'residential', 'unclassified') \
                    and (r.get('width') or 0) >= 3:
                rs.append((r['id'], nm, r['kind'], r.get('width') or 6.0, LineString(r['pts']), r['cell']))
        _NAMED = (rs, shapely.STRtree([t[4] for t in rs]))
    return _NAMED