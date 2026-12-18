"""Central Bus Station Sofia (Tsentralna avtogara), bul. Kninya Maria Louiza 100.

The 2020s rebuild on the diagonal site, from the two reference photos:
- an 18.4 m concourse block (w583453596) whose whole street face is a blue-gray
  glass curtain wall - mullion grid, spandrel bands, patchwork reflections,
  dark entrance bays in the middle - with the street canopy on slender steel
  columns in front of it and the blue "ЦЕНТРАЛНА АВТОГАРА СОФИЯ" on the glass;
- white channel letters "ЦЕНТРАЛНА АВТОГАРА / CENTRAL BUS STATION" standing on
  the parapet fascia over the glass, cell masts behind them on the 20 m hall;
- the 20 m curved hall (w587911572) behind: sun-faded white panel cladding with
  vertical glass strips on the platform side, its two end facets reading as the
  pale end blocks in the photo;
- low 6-8 m link blocks (w587911575/74, w588462867/68) to the north-east and
  the elevated glazed link bridge (w623806083);
- the 134 m bus-platform canopy (w587911573, 6 m) on one row of steel columns,
  running off to the east-north-east.

Params: wall_color, wall_color2, accent, roof_color."""
import math
import numpy as np
from ks import Wall, Opening
from arch.utility import _ccw, walls, _tint, _deck

# ------------------------------------------------------------------ palette (from the photos)
GLASS = "#3d5266"          # blue-gray curtain glass, sun reflection
GLASS_D = "#26333f"        # darker glass rows / spandrels
PATCH = ("#364b5f", "#394f63", "#3e5468", "#304355", "#415769", "#384d61")   # sky-catch variations
MULL = "#68707a"           # mullion gray
FASCIA = "#4b5054"         # canopy + sign fascia, dark gray
DECK = "#c9cbca"           # light metal canopy deck (street canopy edge)
PLAT_DECK = "#6a6e72"      # platform canopy deck: dark grey, reads as roof from above
STEEL = "#3e4346"          # dark steel columns
CLAD = "#d9d6cd"           # sun-faded white panel cladding
CLAD_D = "#b8b5ab"
CONC = "#a5a199"
ROOF = "#6e6f6a"
BLUE = "#2450b4"           # the blue lettering on the glass
SIGN_TX = "#ecebe3"        # white channel letters
PLAT_OFF = np.array([.42, .907]) * .15   # platform canopy ring, 15 cm off the link wall

# ------------------------------------------------------------------ stroke lettering
GLYPHS = {
    "А": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "B": [((0, 0), (0, .93)), ((0, .93), (.46, .93)), ((.46, .93), (.46, .5)), ((0, .5), (.46, .5)), ((.46, .5), (.46, 0)), ((0, 0), (.46, 0))],
    "В": [((0, 0), (0, .93)), ((0, .93), (.46, .93)), ((.46, .93), (.46, .5)), ((0, .5), (.46, .5)), ((.46, .5), (.46, 0)), ((0, 0), (.46, 0))],
    "С": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, 0), (.55, 0))],
    "Ц": [((0, 0), (0, .93)), ((0, .93), (.50, .93)), ((.50, .93), (.50, .08)), ((.50, .08), (.63, -.08))],
    "Д": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((.55, .93), (.55, 0)), ((0, 0), (.55, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, .45), (.50, .45)), ((0, 0), (.55, 0))],
    "И": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .93), (.59, 0))],
    "Л": [((0, 0), (0, .93)), ((0, .93), (.52, .93)), ((.52, .93), (.62, 0))],
    "Н": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .45), (.59, .45))],
    "М": [((0, 0), (0, .93)), ((0, .93), (.3, .3)), ((.3, .3), (.6, .93)), ((.6, .93), (.6, 0))],
    "О": [((0, 0), (.59, 0)), ((0, .93), (.59, .93)), ((0, 0), (0, .93)), ((.59, 0), (.59, .93))],
    "П": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((.55, .93), (.55, 0)), ((0, 0), (.55, 0))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((.59, .46), (.59, .93)), ((0, .46), (.59, .46))],
    "С2": [],
    "Т": [((0, .93), (.59, .93)), ((.295, .93), (.295, 0))],
    "Ф": [((.295, -.06), (.295, .99)), ((0, .24), (.59, .24)), ((0, .72), (.59, .72)), ((0, .24), (0, .72)), ((.59, .24), (.59, .72))],
    "У": [((0, .93), (.30, .30)), ((.59, .93), (.25, -.14))],
    "Я": [((.56, 0), (.56, .93)), ((.56, .93), (.06, .93)), ((.06, .93), (.06, .56)), ((.06, .56), (.56, .56)), ((.34, .56), (.02, 0))],
    "Г": [((0, 0), (0, .93)), ((0, .93), (.5, .93))],
    "A": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "C": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, 0), (.55, 0))],
    "E": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, .45), (.50, .45)), ((0, 0), (.55, 0))],
    "D": [((0, 0), (0, .93)), ((0, .93), (.4, .93)), ((.4, .93), (.55, .7)), ((.55, .7), (.55, .23)), ((.55, .23), (.4, 0)), ((0, 0), (.4, 0))],
    "I": [((0, 0), (0, .93))],
    "L": [((0, .93), (0, 0)), ((0, 0), (.52, 0))],
    "N": [((0, 0), (0, .93)), ((.56, 0), (.56, .93)), ((0, .93), (.56, 0))],
    "O": [((0, 0), (.59, 0)), ((0, .93), (.59, .93)), ((0, 0), (0, .93)), ((.59, 0), (.59, .93))],
    "R": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.5, .5)), ((0, .5), (.5, .5)), ((.28, .5), (.58, 0))],
    "S": [((.55, .93), (0, .93)), ((0, .93), (0, .5)), ((0, .5), (.55, .5)), ((.55, .5), (.55, 0)), ((.55, 0), (0, 0))],
    "T": [((0, .93), (.59, .93)), ((.295, .93), (.295, 0))],
    "U": [((0, .93), (0, 0)), ((0, 0), (.55, 0)), ((.55, 0), (.55, .93))],
}


def _text_width(s, h):
    adv = sum((.38 if c == " " else .72) * h for c in s[:-1])
    return adv + .62 * h


def _stroke(m, w, a, b, t, n, color):
    """One letter stroke as a flat quad on the wall from a to b (wall uv, metres)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def sign_text(m, w, u, v, h, s, color, n):
    x = u
    for ch in s:
        if ch == " ":
            x += .38 * h
            continue
        for a, b in GLYPHS[ch]:
            _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), .13 * h, n, color)
        x += .72 * h


# ------------------------------------------------------------------ facade helpers
def _clad(m, w, lod, r, color, joints=True):
    """Sun-faded panel cladding: panel joints, a darker base band, the odd repair patch."""
    if w.L < .4:
        return
    if lod == 2:
        return
    mat = "concrete_panel" if lod == 0 else "flat"
    m.wall(mat, w, color=color)
    if lod == 0 and w.L > 1.2:
        nv = max(1, round(w.L / 2.7))
        for k in range(1, nv):                                    # vertical joints
            m.panel("concrete", w, k * w.L / nv - .02, .15, .04, w.H - .3, .025, _tint(color, .88))
        for k in range(1, max(2, int(w.H / 1.35))):               # horizontal joints
            m.panel("concrete", w, .05, k * 1.35, w.L - .1, .035, .025, _tint(color, .9))
        if r.random() < .5 and w.L > 3:                           # a patched panel tone
            pw, ph = r.uniform(1.2, 2.6), r.uniform(.9, 1.3)
            m.panel("concrete_panel", w, r.uniform(.3, max(.4, w.L - pw - .3)), r.uniform(1.5, max(1.6, w.H - ph - .5)), pw, ph, .02, _tint(color, r.choice([.9, .95, 1.04])))


def _strips(m, w, lod, v0, v1, color="#3c4c58"):
    """Vertical glass strips between the cladding panel columns (platform side of the hall)."""
    if w.L < 2.0:
        return
    n = max(1, round(w.L / 3.1))
    s = w.L / n
    for k in range(n):
        u = (k + .5) * s - .45
        if u < .5 or u + .9 > w.L - .5:
            continue
        m.panel("glass", w, u, v0, .9, v1 - v0, .03, color)
        if lod == 0:
            m.panel("metal", w, u - .06, v0 - .06, .06, v1 - v0 + .12, .04, "#8b8d88")
            m.panel("metal", w, u + .9, v0 - .06, .06, v1 - v0 + .12, .04, "#8b8d88")


def _ribbon(m, w, lod, zg, z0, color="#3c4c58"):
    """Two shop/office glass bands on a low link block."""
    if w.L < 1.6:
        return
    vg = zg - z0
    for v0, h in ((vg + .8, 2.0), (vg + 4.6, 1.7)):
        if v0 + h > z0 + w.H - .4:
            continue
        m.panel("glass", w, .5, v0, w.L - 1.0, h, .03, color)
        if lod == 0:
            n = max(1, round(w.L / 2.8))
            for k in range(1, n):
                m.panel("metal", w, k * w.L / n - .04, v0, .08, h, .05, "#7c7e79")


def _curtain(m, w, lod, r, zg, z0, P):
    """The street face: blue-gray curtain wall, mullion grid, entrance bays, blue name."""
    L, H = w.L, w.H
    vg = zg - z0
    col = P.get("accent") or GLASS
    m.wall("glass_curtain", w, color=col)
    if lod >= 2:
        return
    nf = 5
    fh = 18.4 / nf
    lines = [vg + k * fh for k in range(nf + 1)]
    nb = max(6, round(L / 1.55))
    s = L / nb
    if lod == 0:
        for k in range(1, nb):                                    # vertical mullions
            m.panel("metal_dark", w, k * s - .05, vg - .1, .1, H - vg - .5, .05, MULL)
        for v in lines[1:-1]:                                     # floor transoms
            m.panel("metal_dark", w, .05, v - .07, L - .1, .14, .05, MULL)
        for v in (vg + (k + .5) * fh for k in range(nf)):         # mid transoms: the photo's ~1.8 m rows
            m.panel("metal_dark", w, .05, v - .04, L - .1, .08, .05, MULL)
        m.panel("metal_dark", w, .05, lines[-1] - .5, L - .1, .5, .05, _tint(FASCIA, 1.0))   # top fascia
        # patchwork: a few panels catch a different sky (same material as the wall, so only the tint differs)
        for k in range(int(nb * .3)):
            i, f = r.randint(0, nb - 1), r.randint(0, nf - 1)
            m.panel("glass_curtain", w, i * s + .06, lines[f] + .1, s - .12, fh - .22, .03, r.choice(PATCH))
        for v in lines[1:-1]:                                     # spandrel shadow band
            m.panel("glass", w, .05, v - .38, L - .1, .3, .025, _tint(GLASS_D, .9))
    else:
        for k in range(0, nb, 2):
            m.panel("metal_dark", w, k * s - .05, vg - .1, .1, H - vg - .5, .03, MULL)
        for v in lines[1:-1]:
            m.panel("metal_dark", w, .05, v - .07, L - .1, .14, .03, MULL)
        m.panel("glass", w, .05, vg, L - .1, 2.6, .02, GLASS_D)   # dark street level
    # street level: one dark storefront band the full width with doors in the
    # middle, as in the photo - reflective glass at grazing angle under the
    # canopy mirrored the plaza as a white wedge
    eu0, eu1 = L / 2 - 4.6, L / 2 + 4.6
    m.panel("pvc", w, .05, vg - .05, L - .1, 3.6, .04, "#202b33")
    if lod == 0:
        for k in range(1, nb):                                    # storefront posts on the bay grid
            m.panel("metal", w, k * s - .05, vg, .1, 3.5, .06, "#4a5054")
        m.panel("metal", w, .05, vg + 3.42, L - .1, .1, .06, "#4a5054")
        nd = max(2, round((eu1 - eu0) / 1.55))
        for k in range(nd + 1):
            m.panel("metal", w, eu0 + k * (eu1 - eu0) / nd - .04, vg, .08, 3.5, .08, "#565c60")
        m.panel("metal", w, eu0, vg + 2.5, eu1 - eu0, .1, .08, "#565c60")
        for k in range(nd):                                       # door leaves hint
            u = eu0 + (k + .5) * (eu1 - eu0) / nd
            m.panel("pvc", w, u - .55, vg + .1, 1.1, 2.4, .09, "#31404a")
    # the blue station name on the glass, above the canopy
    tx = "ЦЕНТРАЛНА АВТОГАРА СОФИЯ"
    tw = _text_width(tx, .95)
    sign_text(m, w, (L - tw) / 2, vg + 7.3, .95, tx, BLUE, .14)


def _roofsign(m, w, lod, r):
    """White channel letters on the parapet fascia over the curtain wall."""
    sw = Wall(w.p + w.n * .07, w.q + w.n * .07, w.z1 - .25, w.z1 + 2.6)
    if lod < 2:
        m.block("concrete_panel", sw, .05, 0, sw.L - .1, .95, -.03, .05, FASCIA)
        m.panel("metal_dark", sw, .05, .95, sw.L - .1, .06, .06, "#5c6165")
    l, rr = "ЦЕНТРАЛНА АВТОГАРА", "CENTRAL BUS STATION"
    hl = 1.5
    wl, wr = _text_width(l, hl), _text_width(rr, hl)
    gap = max(2.5, sw.L - wl - wr - 10.0)
    x0 = (sw.L - wl - gap - wr) / 2
    if lod < 2:
        sign_text(m, sw, x0, 1.0, hl, l, SIGN_TX, .08)
        sign_text(m, sw, x0 + wl + gap, 1.0, hl, rr, SIGN_TX, .08)
    if lod == 2:
        # far away: one light band stands for the letters
        m.quad("flat", sw.at(x0, 1.2, .02), sw.at(x0 + wl + gap + wr, 1.2, .02),
               sw.at(x0 + wl + gap + wr, 2.4, .02), sw.at(x0, 2.4, .02), SIGN_TX)


def _street_canopy(m, w, lod, r, zg, z0):
    """The long thin canopy on steel columns in front of the glass face."""
    d, zt = 6.0, zg + 5.75
    zb = zt - .3
    o = w.n * d
    quad = _ccw([w.p, w.q, w.q + o, w.p + o])
    if lod == 2:
        m.prism("flat", quad, zb, zt, [], color=FASCIA, top_mat="flat", top_color=DECK)
        return
    m.polygon("metal", quad, zt, [], DECK)
    m.polygon("flat", quad, zb, [], _tint(FASCIA, .8), up=False)
    R = _ccw(quad)
    for i in range(len(R)):                                       # fascia band round the outer 3 edges
        p, q = R[i], R[(i + 1) % len(R)]
        w2 = Wall(p, q, zt - 1.7, zt)
        if w2.L < .5:
            continue
        if abs(float(np.dot(p - w.p, w.n))) < .01 and abs(float(np.dot(q - w.p, w.n))) < .01:
            continue                                              # the facade-side edge: no fascia
        m.wall("metal", w2, color="#97896f")                      # weathered tan fascia, as in the photo
        if lod == 0:
            nseg = max(2, int(w2.L / 1.4))                        # lattice chords + diagonals on the band
            m.tube("metal", [w2.at(0, .18, .03), w2.at(w2.L, .18, .03)], .045, 4, "#7d7258")
            m.tube("metal", [w2.at(0, 1.62, .03), w2.at(w2.L, 1.62, .03)], .045, 4, "#7d7258")
            pts = [w2.at(k * w2.L / nseg, .18 if k % 2 else 1.62, .03) for k in range(nseg + 1)]
            m.tube("metal", pts, .05, 4, "#857a60")
    p, q = w.p + o, w.q + o                                       # columns, set in from the edge
    n = max(2, round(w.L / 5.6))
    for k in range(n + 1):
        c = p + (q - p) * (k / n) - w.n * .8
        m.tube("metal_dark", [(c[0], c[1], z0), (c[0], c[1], zb)], .11, 6 if lod == 0 else 4, STEEL)


def _platform(m, ring, lod, r, zg, z0):
    """The 134 m bus-platform canopy: slab on one row of steel columns."""
    ring = [np.add(p, PLAT_OFF) for p in ring]                    # 15 cm off the link block wall
    z1 = zg + 6.0
    if lod == 2:
        m.prism("flat", _ccw(ring), z1 - .45, z1, [], color=FASCIA, top_mat="flat", top_color=PLAT_DECK, bottom=True)
        R = _ccw(ring)
        for i in (1, 2):
            m.box("flat", (R[i][0], R[i][1], (z0 + z1) / 2), (.5, .5, z1 - z0), 0, STEEL, bottom=False)
        return
    m.prism("metal_dark", ring, z1 - .45, z1, [], color=FASCIA, top_mat="metal", top_color=PLAT_DECK, bottom=True)
    R = _ccw(ring)
    cols = []
    for i in (0, 1, 2):                                           # columns along the two long front edges
        p, q = np.array(R[i]), np.array(R[(i + 1) % len(R)])
        if np.hypot(*(q - p)) < 20:
            continue
        nseg = max(2, int(np.hypot(*(q - p)) / 8.0))
        nrm = np.array([-(q - p)[1], (q - p)[0]]) / np.hypot(*(q - p))
        for k in range(nseg + 1):
            c = p + (q - p) * (k / nseg) - nrm * 1.6
            cols.append((c[0], c[1]))
    for x, y in cols:
        m.tube("metal_dark", [(x, y, z0), (x, y, z1 - .45)], .22, 6 if lod == 0 else 4, STEEL)


def _bridge(m, ring, lod, zg, z0):
    """Elevated glazed link between hall and platform wing: 5 m up, enclosed."""
    zf, zt = zg + 5.0, zg + 13.0
    R = _ccw(ring)
    if lod == 2:
        m.prism("flat", R, zf - .4, zt, [], color=CLAD_D, top_mat="flat", top_color=ROOF)
        return
    for i in range(len(R)):
        w = Wall(R[i], R[(i + 1) % len(R)], zf - .4, zt)
        if w.L < .5:
            continue
        m.wall("concrete_panel" if lod == 0 else "flat", w, color=CLAD)
        if lod == 0:
            m.panel("glass", w, .3, 1.4, w.L - .6, 2.4, .04, "#3c4c58")     # upper glazing
            m.panel("glass", w, .3, 5.2, w.L - .6, 2.2, .04, "#3c4c58")
            n = max(1, round(w.L / 2.6))
            for k in range(1, n):
                m.panel("metal", w, k * w.L / n - .05, 1.4, .1, 6.0, .05, "#7c7e79")
    m.polygon("concrete", R, zf - .4, [], color=CONC, up=False)   # soffit under the walkway
    m.polygon("concrete_panel", R, zt, [], _tint(CLAD_D, .95))    # roof over the walkway
    for i in range(len(R)):                                       # pier columns at the corners
        p = np.array(R[i])
        m.box("concrete", (p[0], p[1], (z0 + zf) / 2), (.55, .55, zf - z0), 0, CONC)


def _masts(m, zg, r):
    """Cell masts on the hall roof, as in the 2013 photo."""
    for x, y, h in ((2826.5, 3644.5, 6.5), (2830.0, 3642.0, 8.0), (2834.5, 3637.5, 5.5)):
        zb = zg + 20.0
        m.tube("metal", [(x, y, zb), (x, y, zb + h)], .09, 5, "#8d9094")
        m.box("metal", (x, y + .3, zb + h - .5), (.16, 1.6, .5), 0, "#9a9c9e")
        m.box("metal", (x + .3, y, zb + h - 1.4), (1.2, .16, .45), 0, "#9a9c9e")
        m.box("plastic", (x, y, zb + .4), (.5, .5, .8), 0, "#b9bbb6")


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    from shapely.geometry import Polygon, Point
    zg, z0 = b.zg, b.z0
    CLADc = P.get("wall_color") or CLAD
    parts = {p["id"]: p for p in b["parts"]}
    polys = {pid: Polygon(_ccw(p["ring"])) for pid, p in parts.items()}

    def interface(w, skip_self):
        """True when this wall stands against another part (never draw two faces in one plane)."""
        mid = (np.array(w.p) + np.array(w.q)) / 2 + w.n * .6
        for pid, poly in polys.items():
            if pid == skip_self:
                continue
            if poly.contains(Point(float(mid[0]), float(mid[1]))):
                return True
        return False

    def part(pid, build_fn):
        p = parts[pid]
        z0p = z0 + (p.get("min_height") or 0)
        z1p = zg + (p.get("min_height") or 0) + p["height"]
        build_fn(_ccw(p["ring"]), p.get("holes") or [], z0p, z1p, pid)

    if lod >= 2:
        # distance silhouette: flat prisms only, no detail
        for pid, p in parts.items():
            if pid == "w587911573":
                continue                                          # the platform is a thin canopy, not a block
            z0p = z0 + (p.get("min_height") or 0)
            z1p = zg + (p.get("min_height") or 0) + p["height"]
            col = _tint(GLASS, .92) if pid == "w583453596" else CLADc
            m.prism("flat", _ccw(p["ring"]), z0p, z1p, [], color=col, top_mat="flat", top_color=ROOF,
                    bottom=pid == "w623806083")
        pr = _ccw([np.add(p, PLAT_OFF) for p in parts["w587911573"]["ring"]])
        m.prism("flat", pr, zg + 5.55, zg + 6.0, [], color=FASCIA, top_mat="flat", top_color=PLAT_DECK, bottom=True)
        for i in range(len(pr)):                                  # a few coarse columns so it reads as a canopy
            p2, q2 = np.array(pr[i]), np.array(pr[(i + 1) % len(pr)])
            if np.hypot(*(q2 - p2)) < 20:
                continue
            for k in range(max(2, int(np.hypot(*(q2 - p2)) / 20)) + 1):
                c = p2 + (q2 - p2) * (k / max(2, int(np.hypot(*(q2 - p2)) / 20)))
                m.box("flat", (c[0], c[1], (z0 + zg + 5.55) / 2), (.4, .4, zg + 5.55 - z0), 0, STEEL)
        ring = _ccw(parts["w583453596"]["ring"])
        gw = max(walls(ring, [], z0, zg + 18.4), key=lambda t: t[1].L if float(np.dot(t[1].n, (.68, .733))) < -.9 else -1)[1]
        o = gw.n * 6.0
        m.prism("flat", _ccw([gw.p, gw.q, gw.q + o, gw.p + o]), zg + 5.45, zg + 5.75, [], color=FASCIA, top_mat="flat", top_color=DECK, bottom=True)
        m.cover(b["id"])
        return

    # ---- the glass concourse block -------------------------------------------------
    def concourse(ring, holes, z0p, z1p, pid):
        ws = walls(ring, holes, z0p, z1p)
        glass_wall = None
        for e, w in ws:
            if float(np.dot(w.n, (.68, .733))) < -.9 and w.L > 20:
                glass_wall = w
        for e, w in ws:
            if interface(w, pid):
                continue
            if w is glass_wall:
                _curtain(m, w, lod, r, zg, z0p, P)
                _roofsign(m, w, lod, r)
            elif w.L > .4:
                # clean panel cladding on the end walls: the old vertical glass
                # strips here caught the env probe and read as mismatched slots.
                # The gate is .4, not 1.2: the 1 m corner facet must not stay open
                # or you see through the culled backfaces to the street beyond.
                _clad(m, w, lod, r, CLADc)
                if w.L > 10 and abs(float(np.dot(w.n, (.68, .733)))) < .3:
                    # solid backing slab 1 cm behind the end-wall cladding: the
                    # wall cutter left a hole mid-panel at the SE end, and the
                    # slab seals it from every side without sharing a plane
                    n = w.n
                    r2 = _ccw([tuple(w.p - n * .01), tuple(w.q - n * .01),
                               tuple(w.q - n * .13), tuple(w.p - n * .13)])
                    m.prism("concrete_panel", r2, z0p, z1p, [], color=CLADc)
        _deck(m, ring, holes, z1p, lod, r, ROOF, wall=CLADc, parapet=.55)
        if lod == 0:
            R = _ccw(ring)
            c = np.mean(np.array(R), axis=0)
            for i in (2, 4):                                      # a couple of roof vents
                v = np.array(R[i])
                dv = (c - v) / (np.hypot(*(c - v)) or 1.0)
                p = v + dv * 3.0
                m.box("metal", (p[0], p[1], z1p + .35), (.8, .8, .7), 0, "#8d9094")

    # ---- the 20 m hall behind ------------------------------------------------------
    def hall(ring, holes, z0p, z1p, pid):
        ws = walls(ring, holes, z0p, z1p)
        for e, w in ws:
            if interface(w, pid) or w.L < .4:
                continue
            _clad(m, w, lod, r, _tint(CLADc, .985))
            nsw = float(np.dot(w.n, (.68, .733)))
            if lod == 0 and w.L > 3 and nsw < -.4:      # platform-side (NE) face: vertical glass strips
                _strips(m, w, lod, (zg - z0p) + 1.0, z1p - z0p - 1.4)
        _deck(m, ring, holes, z1p, lod, r, ROOF, wall=CLADc, parapet=.6)
        if lod <= 1:
            _masts(m, zg, r)
        if lod == 0:
            # roof plant along the crescent, so the 20 m roof is not a blank slab
            R = _ccw(ring)
            c = np.mean(np.array(R), axis=0)
            for i, bw, bl, bh in ((8, 4.2, 3.0, 1.8), (14, 3.0, 2.4, 1.5), (20, 2.2, 2.0, 1.3)):
                v = np.array(R[i])
                dv = (c - v) / (np.hypot(*(c - v)) or 1.0)
                p = v + dv * 5.0
                m.box("plaster", (p[0], p[1], z1p + bh / 2), (bw, bl, bh), 0, "#9a9791")
            for k in range(3):                                    # vent row
                v = np.array(R[11 + k])
                dv = (c - v) / (np.hypot(*(c - v)) or 1.0)
                p = v + dv * 9.0
                m.box("metal", (p[0], p[1], z1p + .3), (.7, .7, .6), 0, "#8d9094")

    # ---- low link blocks -----------------------------------------------------------
    def low(ring, holes, z0p, z1p, pid):
        ws = walls(ring, holes, z0p, z1p)
        for e, w in ws:
            if interface(w, pid) or w.L < .4:
                continue
            _clad(m, w, lod, r, CLADc)
            if w.L > 2.5 and float(np.dot(w.n, (.68, .733))) > -.4:
                _ribbon(m, w, lod, zg, z0p)
        _deck(m, ring, holes, z1p, lod, r, ROOF, wall=CLADc, parapet=.4)

    part("w583453596", concourse)
    part("w587911572", hall)
    for pid in ("w587911575", "w587911574", "w588462867", "w588462868"):
        part(pid, low)
    part("w623806083", lambda ring, holes, z0p, z1p, pid: _bridge(m, ring, lod, zg, z0))
    part("w587911573", lambda ring, holes, z0p, z1p, pid: _platform(m, ring, lod, r, zg, z0))

    # ---- street canopy in front of the glass face ----------------------------------
    ring = _ccw(parts["w583453596"]["ring"])
    gw = max(walls(ring, [], z0, zg + 18.4), key=lambda t: t[1].L if float(np.dot(t[1].n, (.68, .733))) < -.9 else -1)
    _street_canopy(m, gw[1], lod, r, zg, z0)

    m.cover(b["id"])