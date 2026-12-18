"""Millennium Center (Милениум център, Sofia): the 2012 glass complex at the corner of
bul. Vitosha / Bulgaria / Pencho Slaveykov. Mirror-glass towers on a long low mall podium.

Data gives 9 volumes (parts): podium wings of 4-6 floors and four glass towers:
  w531427470 23 fl  67.2 m  SW tower
  w531427463       112.9 m  the tall shaft - white saucer disc on the roof, zigzag
                            bracing on its SSE face, X-lattice over the bottom 3 floors
  w531427472 32 fl  93.3 m  office tower with the angled white crown fin and the ОББ plate
  w531427467 24 fl  70.1 m  NE tower (Grand Hotel Millennium), white crown band
Look (photos w531427465_1/2/3): near-black blue-green mirror glass, a white spandrel band
at every floor line, thin light mullions, off-white sunshade fins at the facade margins,
white parapet and roof plant. The podium is the same glass with deep white fins and a
white base band.

Params: wall_color (glass tint), roof_color, accent (white elements), height."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall
from arch.utility import _ccw, walls

GLASS = "#26343c"          # near-black blue-green mirror glass (tint of glass_curtain)
GLASS_S = "#33454f"        # SSE face, catches the sky
GLASS_N = "#1f2b32"        # NE face, in shade
BAND = "#d9d7cf"           # white spandrel band at each floor line
WHITE = "#e6e4dc"          # fins, crowns, disc, mullion caps
MULL = "#9aa3a6"           # thin vertical mullions
ROOF = "#54575a"           # dark roof
BASE = "#33383b"           # shadow gap at the ground
SIGN = "#f2f0e8"           # name letters
OBB = "#20508c"            # ОББ plate (real tenant, photo 3)

DISC_R = (8.5, 5.5)        # saucer disc radii on the tall tower
DISC_Z = 2.3               # disc height above the roof
ZIG_N = 10                 # zigzag triangles on the tall tower


# ------------------------------------------------------------------ stroke lettering
GLYPHS = {
    "M": [(0, 0, 0, 1), (0, 1, .5, .3), (.5, .3, 1, 1), (1, 1, 1, 0)],
    "I": [(.5, 0, .5, 1)],
    "L": [(0, 0, 0, 1), (0, 0, .9, 0)],
    "E": [(0, 0, 0, 1), (0, 1, .9, 1), (0, .5, .7, .5), (0, 0, .9, 0)],
    "N": [(0, 0, 0, 1), (0, 1, 1, 0), (1, 0, 1, 1)],
    "U": [(0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 1, 1)],
    "C": [(1, 1, 0, 1), (0, 1, 0, 0), (0, 0, 1, 0)],
    "T": [(0, 1, 1, 1), (.5, 1, .5, 0)],
    "R": [(0, 0, 0, 1), (0, 1, .9, 1), (.9, 1, .9, .5), (0, .5, .9, .5), (.45, .5, 1, 0)],
    "О": [(0, 0, 0, 1), (0, 1, 1, 1), (1, 1, 1, 0), (1, 0, 0, 0)],
    "Б": [(0, 0, 0, 1), (0, 1, .9, 1), (0, .5, .9, .5), (.9, .5, .9, 0), (.9, 0, 0, 0)],
}


def _stroke(m, w, u0, v0, u1, v1, t, mat, col, n=.10):
    d = math.hypot(u1 - u0, v1 - v0)
    if d < 1e-6: return
    du, dv = (u1 - u0) / d, (v1 - v0) / d
    pu, pv = -dv * t / 2, du * t / 2
    m.quad(mat, w.at(u0 - pu, v0 - pv, n), w.at(u1 - pu, v1 - pv, n),
           w.at(u1 + pu, v1 + pv, n), w.at(u0 + pu, v0 + pv, n), col)


def text(m, w, u0, v0, s, h, t, mat, col, n=.10):
    """Stroke lettering along the wall, left to right, cap height h."""
    u = u0
    for c in s:
        g = GLYPHS.get(c)
        if g:
            for a, b, c2, d in g:
                _stroke(m, w, u + a * h * .62, v0 + b * h, u + c2 * h * .62, v0 + d * h, t, mat, col, n)
        u += h * (.42 if c == " " else .78)
    return u - u0


def _text_width(s, h):
    return sum(h * (.42 if c == " " else .78) for c in s) - h * .16


# ------------------------------------------------------------------ curtain wall
def _glass_col(n, r, base=GLASS):
    """Mirror glass tint by facing: NNE lighter, SSW darker, a little per-floor jitter."""
    k = .60 * n[0] + .80 * n[1]
    c = GLASS_S if k > .45 else GLASS_N if k < -.45 else base
    rgb = np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], float) / 255
    return tuple(np.clip(rgb * r.uniform(.985, 1.02), 0, 1))


def curtain(m, ws, v0, fh, nf, r, lod, band_h=.42, stubs=False, glass=GLASS):
    """Dark mirror glass: one glass quad + one white band per floor per wall, thin
    mullions full height, white parapet at the top. v0 = ground floor above the wall
    base, fh = floor height. fins: sunshade louver strips at the wall margins."""
    for w in ws:
        if w.L < 1.2: continue
        H = w.H
        m.panel("flat", w, 0, 0, w.L, v0, .0, BASE)   # below ground down to b.z0
        for f in range(nf):
            v = v0 + f * fh
            if v + fh > H: break
            m.panel("glass_curtain", w, 0, v, w.L, fh, .0, _glass_col(w.n, r, glass))
            m.panel("flat", w, 0, v, w.L, band_h, .06, BAND)
        nu = max(2, round(w.L / 1.7))
        for k in range(nu + 1):
            u = min(max(k * w.L / nu, .05), w.L - .05)
            m.panel("flat", w, u - .045, v0 - .4, .09, H - v0 + .4, .06, MULL)
        m.panel("flat", w, 0, H - .85, w.L, .85, .12, WHITE)          # parapet band
        if stubs and lod == 0 and w.L > 8:      # white louver stubs at the facade margins
            sw = min(2.0, max(1.0, w.L * .11))
            for u0 in (.04 * w.L, .96 * w.L - sw):
                for f in range(nf):
                    v = v0 + f * fh + band_h
                    if v + .4 > H - .85: break
                    m.quad("flat", w.at(u0, v + .38, .48), w.at(u0 + sw, v + .38, .48),
                           w.at(u0 + sw, v + .38, .04), w.at(u0, v + .38, .04), WHITE)
                    m.quad("flat", w.at(u0, v + .04, .48), w.at(u0 + sw, v + .04, .48),
                           w.at(u0 + sw, v + .38, .48), w.at(u0, v + .38, .48), "#e2e0d8")


def podium(m, ws, v0, fh, nf, r, lod, glass=GLASS):
    """Mall podium: same glass, deep white fins every ~3 m, white base band."""
    for w in ws:
        if w.L < 1.2: continue
        H = w.H
        m.panel("flat", w, 0, 0, w.L, v0, .0, BASE)   # below ground down to b.z0
        for f in range(nf):
            v = v0 + f * fh
            if v + fh > H: break
            m.panel("glass_curtain", w, 0, v, w.L, fh, .0, _glass_col(w.n, r, glass))
            m.panel("flat", w, 0, v + fh - .35, w.L, .35, .06, BAND)
        nfin = max(2, round(w.L / 1.7))
        for k in range(nfin + 1):
            u = min(max(k * w.L / nfin, .09), w.L - .09)
            m.quad("flat", w.at(u - .09, v0 - .4, .5), w.at(u + .09, v0 - .4, .5),
                   w.at(u + .09, H, .5), w.at(u - .09, H, .5), WHITE)
            m.quad("flat", w.at(u - .09, H, .5), w.at(u + .09, H, .5),
                   w.at(u + .09, H, .04), w.at(u - .09, H, .04), WHITE)
        m.panel("flat", w, 0, H - .7, w.L, .7, .12, WHITE)
        m.panel("flat", w, 0, v0, w.L, .5, .08, BASE)


# ------------------------------------------------------------------ tower extras
def zigzag(m, w, v0, fh, nf):
    """White outlined downward triangles down the middle of the tall tower's NNE face
    (photo 3), and the X-lattice band over the bottom three floors."""
    H = w.H
    cw = w.L * .40
    u0, u1 = (w.L - cw) / 2, (w.L + cw) / 2
    v_top, v_bot = v0 + nf * fh - 6.0, v0 + 3 * fh + 2.0
    ZN = 9
    pitch = (v_top - v_bot) / ZN
    for k in range(ZN):
        va = v_top - pitch * k                       # base of triangle k
        vb = va - pitch * .62                        # apex, gap to the next base
        _stroke(m, w, u0, va, (u0 + u1) / 2, vb, .38, "flat", WHITE, .12)
        _stroke(m, w, u1, va, (u0 + u1) / 2, vb, .38, "flat", WHITE, .12)
        _stroke(m, w, u0, va, u1, va, .38, "flat", WHITE, .12)
    zb, zt = v0 + .3, v0 + 3 * fh + .3               # X-lattice over the podium link
    cell = 2.8
    for k in range(int(w.L / cell) + 1):
        a0 = k * cell
        if a0 >= w.L: break
        a1 = min(a0 + cell, w.L)
        _stroke(m, w, a0, zb, a1, zt, .26, "flat", WHITE, .12)
        _stroke(m, w, a0, zt, a1, zb, .26, "flat", WHITE, .12)


def disc(m, cx, cy, z, rad=DISC_R, h=DISC_Z, sides=22, ring=None):
    """The white saucer disc (The View restaurant) on the tall tower roof: dark plant
    band, then the thin white disc with a rim (photos 2 and 3)."""
    if ring:                                             # dark mechanical storey below
        R = _ccw(ring)
        a = np.array([p[:2] for p in R], float)
        cxy = a.mean(0)
        R2 = [tuple(cxy + (p - cxy) * .74) for p in R]
        m.prism("flat", R2, z - .05, z + 2.9, [], color="#2e3336", top_mat="flat", top_color="#3a3f42")
    t = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    ex, ey = cx + rad[0] * np.cos(t), cy + rad[1] * np.sin(t)
    zb, zt = z + 2.9, z + 2.9 + .62
    for k in range(sides):
        j = (k + 1) % sides
        m.quad("flat", (ex[k], ey[k], zb), (ex[j], ey[j], zb), (ex[j], ey[j], zt), (ex[k], ey[k], zt), WHITE)
    m.polygon("flat", list(zip(ex, ey)), zt, color=WHITE)
    m.polygon("flat", list(zip(ex, ey)), zb, color="#cfcdc6", up=False)


def crown_fin(m, ring, zt, along=(.60, .80), lo=1.2, hi=6.2):
    """The ОББ tower's big tilted white crown plate (photo 3): a folded plate over the
    top floor, rising along `along` with dark panels on top, white trim and a raised
    fin wall on the high edge."""
    import shapely
    R = _ccw(ring)
    a = np.array([p[:2] for p in R], float)
    pr = (a - a.min(0)) @ np.array(along)
    t = pr / max(1e-6, pr.max() - pr.min())
    z_top = zt + lo + (hi - lo) * t
    (xmin, ymin) = a.min(0); ax, ay = np.array(along)
    zfun = lambda x, y: zt + lo + (hi - lo) * (((np.asarray(x) - xmin) * ax + (np.asarray(y) - ymin) * ay) / max(1e-6, pr.max() - pr.min()))
    m.polygon("flat", R, zfun, color=WHITE)                       # tilted top plate
    inner = shapely.Polygon(R).buffer(-1.1, join_style=2)         # dark panels, white trim
    if inner.geom_type == "MultiPolygon":
        inner = max(inner.geoms, key=lambda g: g.area)
    ip = list(inner.exterior.coords)[:-1]
    m.polygon("flat", ip, lambda x, y: zfun(x, y) + .05, color="#43474b")
    for i in range(len(R)):                                       # fascia down to the parapet
        j = (i + 1) % len(R)
        p, q = a[i], a[j]
        m.quad("flat", (*p, zt + .05), (*q, zt + .05), (*q, z_top[j]), (*p, z_top[i]), WHITE)
    for i in range(len(R)):                                       # fin on the high edge
        j = (i + 1) % len(R)
        p, q = a[i], a[j]
        nrm = np.array([q[1] - p[1], -(q[0] - p[0])]); L = np.linalg.norm(nrm)
        if L < 1e-6 or nrm @ np.array(along) / L <= .5 or L <= 4: continue
        m.quad("flat", (*p, z_top[i]), (*q, z_top[j]), (*q, z_top[j] + 3.4), (*p, z_top[i] + 3.4), WHITE)
        m.quad("flat", (*p, z_top[i] + 3.4), (*q, z_top[j] + 3.4), (*q, z_top[j] + 3.2), (*p, z_top[i] + 3.2), "#cfcdc6")
    return z_top


def obb_sign(m, w, zt):
    """Blue ОББ plate with white letters near the low (SW) end of the ESE face (photo 3)."""
    th = 2.2
    tw = _text_width("ОББ", th)
    u = w.L * .09
    v = w.H - 5.6                                       # just under the crown low edge
    m.panel("flat", w, u - .8, v - .55, tw + 1.8, 3.6, .10, OBB)
    text(m, w, u, v, "ОББ", th, .30, "flat", SIGN, .16)


def ring_centroid(ring):
    c = Polygon(_ccw(ring)).representative_point()
    return c.x, c.y


def main_face(ws, direction=(.60, .80), min_len=8.0):
    """The long wall looking towards `direction` - the showcase facade."""
    return max((w for w in ws if w.L > min_len and direction[0] * w.n[0] + direction[1] * w.n[1] > .45),
               key=lambda w: w.L, default=None)


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    zg, z0 = b.zg, b.z0
    v0 = zg - z0
    gc = P.get("wall_color") or GLASS
    rc = P.get("roof_color") or ROOF
    ac = P.get("accent") or WHITE
    parts = b.get("parts") or [dict(id=b["id"], ring=b["ring"], levels=b["levels"], height=b["height"])]

    if lod == 2:
        for p in parts:
            h = p["height"] or b["height"]
            m.prism("flat", _ccw(p["ring"]), z0, zg + h, [], color=gc, top_mat="flat", top_color=rc)
        return

    for p in parts:
        ring = _ccw(p["ring"])
        h = p["height"] or b["height"]
        lv = p.get("levels")
        nf = int(lv) if lv else (round(h / 3.42) if h >= 20 else max(1, round(h / 3.0)))
        zt = zg + h
        ws = [w for _e, w in walls(ring, [], z0, zt)]
        tower = h >= 20

        if tower:
            fh = h / nf
            curtain(m, ws, v0, fh, nf, r, lod, stubs=True, glass=gc)
            if lod == 0:
                m.polygon("flat", ring, zt, color=rc)
                pid = p["id"]
                if pid == "w531427463":
                    face = main_face(ws, (.60, .80))          # NNE long face, photo 3
                    if face is not None:
                        zigzag(m, face, v0, fh, nf)
                    cx, cy = ring_centroid(ring)
                    disc(m, cx, cy, zt, ring=ring)
                elif pid == "w531427472":
                    crown_fin(m, ring, zt, along=(.60, .80))
                    f = main_face(ws, (.80, -.60), min_len=20)  # ESE long face
                    if f is not None: obb_sign(m, f, zt)
        else:
            fh = h / nf
            podium(m, ws, v0, fh, nf, r, lod, glass=gc)
            if lod == 0:
                m.polygon("flat", ring, zt, color=rc)

    if lod:
        return
    # main entrance vestibule on the WNW long face (data: edge 0, at 59 m)
    R = _ccw(b.ring)
    p0, p1 = np.array(R[0]), np.array(R[1])
    d = (p1 - p0) / np.linalg.norm(p1 - p0)
    at = p0 + d * 59.0
    nrm = np.array([d[1], -d[0]])
    w = Wall(at - d * 3.2 - nrm * .2, at + d * 3.2 - nrm * .2, zg, zg + 3.6)
    m.panel("glass", w, 0, 0, w.L, 3.4, .0, "#41545e")
    m.panel("flat", w, 0, 3.4, w.L, .35, .1, ac)
    m.block("flat", w, -.4, 3.75, w.L + .8, .18, -.3, 2.2, ac)     # canopy