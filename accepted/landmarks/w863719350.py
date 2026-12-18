"""Kitchen 59 (бул. Цар Борис III 59): a renovated 1980s office block turned boutique hotel
+ restaurant + rooftop bar. No survey photos exist, so the look follows the map data
(hotel, restaurant "Таланти", rooftop bar POI, three entrances on the boulevard side) +
the renovated-office type: a dark anthracite podium with full-height restaurant glazing
and a glass entrance vestibule on the boulevard facade, eight floors of light warm-grey
plaster with dark-framed punched windows, a dark parapet band carrying the "KITCHEN 59"
name, and a roof terrace with wood deck, pergola and stair bulkhead.

Params: wall_color, roof_color, height."""
import math
import numpy as np
from shapely.geometry import Polygon, LineString
from ks import Wall, Opening
from arch.utility import _ccw, _tint
from parts.windows import window
from parts.clutter import ac_unit

PLASTER = "#b7b3a8"        # light warm-grey plaster, upper 8 floors
PODIUM = "#3b3e43"         # dark anthracite podium
PIER = "#46494e"           # podium corner piers / seams
BAND = "#34373c"           # parapet band
COPING = "#4a4d52"
LETTER = "#eae3cf"         # sign letters
FRAME = "#33373b"          # dark window frames
GLASS = "#5f7280"
INTER = "#3a352e"          # restaurant interior seen through the glazing
ROOF = "#595752"
DECK = "#54432c"           # roof-terrace wood deck
DECK2 = "#3f321f"          # plank seam
PLANT = "#665138"
SOIL = "#3a2f22"

NAME = "KITCHEN 59"
PODIUM_H = 4.30            # podium height above the ground floor
N_UP = 8                   # hotel floors above the podium
GL = .15                   # ground glazing above the floor
GLH = 3.40                 # ground glazing height
VST_D = 1.35               # vestibule projection
BAR_AT = 10.63             # rooftop bar POI along edge 0
REST_AT = 8.85             # restaurant POI along edge 3
ENT_MAIN, ENT_SIDE, ENT_SERV = 28.33, 18.28, 11.75


# ------------------------------------------------------------------ stroke lettering
GLYPHS = {
    "K": [(0, .02, 0, .98), (0, .52, .58, 1), (0, .52, .58, 0)],
    "I": [(.31, .02, .31, .98)],
    "T": [(0, .98, .62, .98), (.31, .02, .31, .98)],
    "C": [(0, .98, .56, .98), (0, .02, 0, .98), (0, .02, .56, .02)],
    "H": [(0, .02, 0, .98), (.62, .02, .62, .98), (0, .5, .62, .5)],
    "E": [(0, .02, 0, .98), (0, .98, .56, .98), (0, .5, .44, .5), (0, .02, .56, .02)],
    "Е": [(0, .02, 0, .98), (0, .98, .56, .98), (0, .5, .44, .5), (0, .02, .56, .02)],
    "Т": [(0, .98, .62, .98), (.31, .02, .31, .98)],
    "Н": [(0, .02, 0, .98), (.62, .02, .62, .98), (0, .5, .62, .5)],
    "Р": [(0, .02, 0, .98), (0, .98, .5, .98), (.5, .98, .5, .52), (0, .52, .5, .52)],
    "О": [(0, .98, .56, .98), (0, .98, 0, .02), (.56, .98, .56, .02), (0, .02, .56, .02)],
    "А": [(0, 0, .31, 1), (.31, 1, .62, 0), (.12, .36, .50, .36)],
    "С": [(0, .98, .56, .98), (0, .02, 0, .98), (0, .02, .56, .02)],
    "N": [(0, .02, 0, .98), (.62, .02, .62, .98), (0, .98, .62, .02)],
    "5": [(0, .98, .56, .98), (0, .98, 0, .52), (0, .52, .56, .52), (.56, .52, .56, .02), (0, .02, .56, .02)],
    "9": [(0, .98, .56, .98), (0, .98, 0, .52), (.56, .98, .56, .02), (0, .52, .56, .52), (0, .02, .56, .02)],
}


def _solid(m, mat, P, color):
    """Box through 8 points (4 bottom, 4 top, same order); faces wound outwards."""
    c = np.mean(np.asarray(P), axis=0)
    for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        q = [P[i] for i in f]
        n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))
        if np.dot(n, np.subtract(np.mean(q, axis=0), c)) < 0: q = q[::-1]
        m.quad(mat, q[0], q[1], q[2], q[3], color)


def _seg(m, mat, w, x0, y0, x1, y1, t, n0, n1, color):
    dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy)
    if L < 1e-6: return
    px, py = -dy / L * t / 2, dx / L * t / 2
    A, B, C, D = (x0 + px, y0 + py), (x1 + px, y1 + py), (x1 - px, y1 - py), (x0 - px, y0 - py)
    lo = [w.at(A[0], A[1], n0), w.at(B[0], B[1], n0), w.at(C[0], C[1], n0), w.at(D[0], D[1], n0)]
    hi = [w.at(A[0], A[1], n1), w.at(B[0], B[1], n1), w.at(C[0], C[1], n1), w.at(D[0], D[1], n1)]
    _solid(m, mat, lo + hi, color)


def _text(m, w, u, v, h, s, color, n0, n1, mat="plastic"):
    t = .15 * h; x = 0.0
    for ch in s:
        if ch == " ": x += .42 * h; continue
        for x0, y0, x1, y1 in GLYPHS[ch]:
            _seg(m, mat, w, u + x + x0 * h, v + y0 * h, u + x + x1 * h, v + y1 * h, t, n0, n1, color)
        x += .78 * h
    return x - u


def _text_width(h, s):
    return sum(.42 * h if ch == " " else .78 * h for ch in s) - .16 * h


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring); holes = b.holes or []
    zg, z0 = b.zg, b.z0
    z1 = zg + (P.get("height") or b.height)
    wc = P.get("wall_color") or PLASTER
    rc = P.get("roof_color") or ROOF
    if lod == 2:
        m.prism("flat", ring, z0, z1 + 1.0, [], color=wc, top_mat="flat", top_color="#3f4247")
        return

    gv = zg - z0                       # ground floor above the wall base
    pv = gv + PODIUM_H                 # top of the podium (lower-wall local)
    HU = z1 - z0 - pv                  # upper facade height
    st = HU / N_UP                     # one hotel floor
    R = _ccw(ring)
    E = {e["i"]: e for e in b.get("edges") or []}
    # boulevard facade = the edge with the hotel POI / named road; fallback: longest
    bl = [i for i, e in E.items() if (e.get("road") or "").startswith("бул.")]
    main_i = bl[0] if bl else max(E, key=lambda i: E[i]["len"])

    for i in range(len(R)):
        p, q = R[i], R[(i + 1) % len(R)]
        wl = Wall(p, q, z0, z0 + pv)                 # podium
        wu = Wall(p, q, z0 + pv, z1)                 # hotel floors
        wb = Wall(p, q, z1, z1 + 1.0)                # parapet band
        is_main = (i == main_i)

        # ---------------- openings
        op_lo, op_up = [], []
        if is_main:
            op_lo.append(Opening(ENT_MAIN - 1.7, gv, 3.4, 3.0, .16))          # vestibule
            op_lo.append(Opening(ENT_SIDE - 1.0, gv, 2.0, 2.6, .16))          # side door
            op_lo.append(Opening(ENT_SERV - .65, gv, 1.3, 2.4, .16))          # service door
            nb = max(1, round(wl.L / 2.6)); sb = wl.L / nb
            for k in range(nb):
                u0 = k * sb + .12; u1 = u0 + sb - .24
                if any(u0 < z1_ + .1 and u1 > z0_ - .1 for z0_, z1_ in
                       ((ENT_MAIN - 1.8, ENT_MAIN + 1.8), (ENT_SIDE - 1.1, ENT_SIDE + 1.1), (ENT_SERV - .75, ENT_SERV + .75))):
                    continue
                op_lo.append(Opening(u0, gv + GL, sb - .24, GLH, .16))
        elif i == 1:
            op_lo.append(Opening(wl.L * .25, gv, 1.1, 2.3, .16))              # yard door
        nu = max(1, round(wl.L / 3.2)); su = wl.L / nu
        ww = min(1.9, su - 1.3)
        if ww > .6:
            for f in range(N_UP):
                vv = f * st + .85
                for k in range(nu):
                    uu = k * su + (su - ww) / 2
                    op_up.append(Opening(uu, vv, ww, 1.55, .16))

        m.wall("concrete_panel" if lod == 0 else "flat", wl, op_lo if lod == 0 else (), PODIUM)
        m.wall("plaster" if lod == 0 else "flat", wu, op_up if lod == 0 else (), wc)
        m.wall("concrete_panel" if lod == 0 else "flat", wb, (), BAND)
        m.block("concrete", wl, 0, pv - .12, wl.L, .12, -.02, .10, COPING)    # podium shadow line
        m.block("concrete", wb, 0, wb.H, wl.L, .08, -.32, .06, COPING)        # parapet coping

        if lod == 1:
            # opaque dark panels, same hex as the lod-0 glass (see Kambera note)
            if is_main:
                m.panel("flat", wl, .3, gv + GL, wl.L - .6, GLH, .03, GLASS)
                m.panel("flat", wl, ENT_MAIN - 1.6, gv + .05, 3.2, 2.9, VST_D + .02, GLASS)
            for f in range(N_UP):
                m.panel("flat", wu, .8, f * st + .85, wu.L - 1.6, 1.55, .03, GLASS)
            if is_main:
                _text(m, wb, (wb.L - _text_width(.60, NAME)) / 2, .20, .60, NAME, LETTER, .04, .16)
            continue

        # ---------------- lod 0 fill
        # podium articulation: corner piers (thin on the glazed facade) and, on the
        # plain side walls, vertical panel seams so the dark base is not a void
        if is_main:
            for u0_ in (0., wl.L - .12):
                m.block("concrete", wl, u0_, gv, .12, pv - gv - .12, -.01, .05, PIER)
        else:
            for u0_ in (0., wl.L - .45):
                m.block("concrete", wl, u0_, gv, .45, pv - gv - .12, -.01, .06, PIER)
            k = 1
            while k * 1.3 < wl.L - .4:
                uu = k * 1.3
                if not (i == 1 and abs(uu - (wl.L * .25 + .55)) < .9):
                    m.block("concrete", wl, uu - .015, gv + .05, .03, pv - gv - .3, -.01, .025, "#33363a")
                k += 1
        # ground floor
        if is_main:
            nb = max(1, round(wl.L / 2.6)); sb = wl.L / nb
            for k in range(nb):
                u0 = k * sb + .12
                if any(u0 < z1_ + .1 and u0 + sb - .24 > z0_ - .1 for z0_, z1_ in
                       ((ENT_MAIN - 1.8, ENT_MAIN + 1.8), (ENT_SIDE - 1.1, ENT_SIDE + 1.1), (ENT_SERV - .75, ENT_SERV + .75))):
                    continue
                # glass_shop is a metal .45 mirror: vary the tint per bay and add a
                # sky-reflection band at the head, or the ribbon stays one sticker
                m.panel("glass_shop", wl, u0, gv + GL, sb - .24, GLH, -.07, _tint(GLASS, r.uniform(.72, 1.12)))
                m.panel("flat", wl, u0 + .02, gv + GL + GLH - .5, sb - .28, .48, -.05, "#93a0a6")
                m.block("metal_dark", wl, (k + 1) * sb - .05, gv + GL - .05, .10, GLH + .10, -.05, .05, FRAME)
                # interior behind the restaurant glazing: dark backing + menu boards,
                # so the glass reads as depth instead of a flat sticker
                m.panel("plaster", wl, u0 + .02, gv + GL + .02, sb - .28, GLH - .04, -.85, _tint(INTER, r.uniform(.85, 1.2)))
                if r.random() < .35:
                    m.panel("plaster", wl, u0 + .3, gv + GL + .5, .8, 1.1, -.81,
                            r.choice(("#2e4034", "#cfc6b0", "#7a4a3a")))
            m.block("metal_dark", wl, 0, gv + GL - .06, wl.L, .10, -.05, .06, FRAME)
            m.block("metal_dark", wl, 0, gv + GL + GLH - .04, wl.L, .10, -.05, .06, FRAME)
            vestibule(m, wl, ENT_MAIN, gv)
            m.panel("plaster", wl, ENT_MAIN - 1.6, gv + .05, 3.2, 2.9, -.55, "#2f2b26")   # hall behind the vestibule
            door_glass(m, wl, ENT_SIDE - 1.0, gv, 2.0, 2.6)
            m.panel("metal", wl, ENT_SERV - .62, gv + .02, 1.24, 2.36, -.10, "#565a5e")
            # restaurant name in stroke letters on the dark band above the glazing
            # (the atlas sign quad rendered blank in this pipeline; letters are ours)
            _text(m, wl, REST_AT - _text_width(.50, "РЕСТОРАНТ") / 2, gv + 3.66, .50, "РЕСТОРАНТ", LETTER, .05, .17)
        elif i == 1:
            m.panel("metal", wl, wl.L * .25 + .03, gv + .02, 1.04, 2.26, -.10, "#565a5e")
        # hotel floors
        for (uu, vv) in [(o.u, o.v) for o in op_up]:
            p_ = r.random()
            stl = "white" if p_ < .09 else ("brown" if p_ < .15 else "dark")
            window(m, wu, uu, vv, ww, 1.55, 0, stl, r, sill=r.random() < .6,
                   blind=r.random() < .28 and r.uniform(.15, .55))
            if not is_main and r.random() < .22 and vv > 1.0:
                ac_unit(m, wu, uu + ww / 2 - .38, vv - .62, r)
        # faint plaster patches so the render is not factory-clean
        for _ in range(r.randint(1, 2)):
            pu = r.uniform(.3, max(.4, wu.L - 2.0)); pv_ = r.uniform(.2, HU - 1.4)
            m.panel("plaster", wu, pu, pv_, r.uniform(.8, 1.8), r.uniform(.4, .9), .025, _tint(wc, r.uniform(.9, .97)))
        # parapet name
        if is_main:
            _text(m, wb, (wb.L - _text_width(.60, NAME)) / 2, .20, .60, NAME, LETTER, .04, .16)

    # ---------------- roof terrace
    m.polygon("roof_bitumen", ring, z1, holes, rc)
    if lod == 0:
        deck = Polygon(ring).buffer(-1.3)
        if deck.geom_type == "Polygon":
            m.polygon("wood", list(deck.exterior.coords)[:-1], z1 + .07, [], DECK)
            # plank seams running with edge 0, so the deck is not one flat tan plane
            u = np.array(R[1], float) - np.array(R[0], float); u /= np.linalg.norm(u)
            nv = np.array([-u[1], u[0]])
            x0, y0, x1, y1 = deck.bounds
            rad = math.hypot(x1 - x0, y1 - y0)
            cx, cy = deck.centroid.x, deck.centroid.y
            for k in range(int(-rad / .42), int(rad / .42) + 1):
                c = np.array([cx, cy]) + nv * (k * .42)
                seg = deck.intersection(LineString([c - u * rad * 1.5, c + u * rad * 1.5]))
                if seg.is_empty or seg.geom_type not in ("LineString", "MultiLineString"):
                    continue
                for part in (seg.geoms if seg.geom_type == "MultiLineString" else [seg]):
                    cs = np.asarray(part.coords)
                    if len(cs) < 2 or math.dist(cs[0], cs[-1]) < 1.0:
                        continue
                    a, bq = cs[0], cs[-1]; w = nv * .035
                    m.quad("wood", (*(a - w), z1 + .075), (*(bq - w), z1 + .075),
                           (*(bq + w), z1 + .075), (*(a + w), z1 + .075), DECK2)
        a0 = math.degrees(math.atan2(*(np.array(R[1]) - np.array(R[0]))[::-1]))
        pergola(m, R[0], R[1], BAR_AT, z1 + .07, a0)
        bulkhead(m, R, z1 + .07, a0)
        # planters along the parapet, cafe tables by the pergola
        for ei, t in ((0, .22), (0, .62), (2, .35), (2, .72)):
            a, bq = np.array(R[ei], float), np.array(R[(ei + 1) % len(R)], float)
            d = bq - a; dl = np.linalg.norm(d); d /= dl
            nin = np.array([-d[1], d[0]])
            c = a + d * (dl * t) + nin * 1.0
            ang = math.degrees(math.atan2(d[1], d[0]))
            m.box("wood", (c[0], c[1], z1 + .32), (.9, .9, .5), ang, PLANT)
            m.box("soil", (c[0], c[1], z1 + .56), (.78, .78, .06), ang, SOIL)
        d0 = np.array(R[1], float) - np.array(R[0], float); d0 /= np.linalg.norm(d0)
        nin0 = np.array([-d0[1], d0[0]])
        base = np.array(R[0], float) + d0 * BAR_AT + nin0 * 3.4
        ang0 = math.degrees(math.atan2(d0[1], d0[0]))
        for f in ((-1.6, .4), (1.5, .9), (.2, 2.3)):
            c = base + d0 * f[0] + nin0 * f[1]
            m.tube("metal_dark", [(c[0], c[1], z1 + .07), (c[0], c[1], z1 + .75)], .035, 6, "#4c4f53")
            m.box("wood", (c[0], c[1], z1 + .78), (.7, .7, .05), ang0, "#7a6244")
    else:
        m.polygon("flat", ring, z1 + .02, holes, "#7c7a74")


def door_glass(m, w, u, v, wd, h):
    """A recessed glass door pair with a dark frame and pull handles."""
    m.panel("glass", w, u + .06, v + .04, wd - .12, h - .08, -.06, "#4a5a64")
    m.block("metal_dark", w, u + wd / 2 - .04, v, .08, h - .05, -.05, .05, FRAME)
    m.block("metal_dark", w, u, v, .07, h, -.05, .05, FRAME)
    m.block("metal_dark", w, u + wd - .07, v, .07, h, -.05, .05, FRAME)
    m.block("metal_dark", w, u, v + h - .07, wd, .07, -.05, .05, FRAME)
    for hs in (-.14, .14):
        a = w.at(u + wd / 2 + hs, v + .95, .05); b2 = w.at(u + wd / 2 + hs, v + 1.6, .05)
        m.tube("metal", [a, b2], .022, 6, "#8f9296")


def vestibule(m, w, uc, gv):
    """Glass entrance box projecting VST_D m from the facade, dark frame, flat top."""
    u0, u1 = uc - 1.7, uc + 1.7
    top = gv + 3.0
    # side glass (both windings: seen from both directions)
    for uu in (u0, u1):
        a, b2 = w.at(uu, gv, 0), w.at(uu, top, 0)
        c, d = w.at(uu, top, VST_D), w.at(uu, gv, VST_D)
        for q in ((a, b2, c, d), (d, c, b2, a)):
            m.quad("glass", *q, GLASS)
    # front glass + top + posts
    m.panel("glass", w, u0 + .1, gv + .05, u1 - u0 - .2, top - gv - .12, VST_D, GLASS)
    m.quad("metal_dark", w.at(u0, top, VST_D), w.at(u1, top, VST_D), w.at(u1, top, 0), w.at(u0, top, 0), FRAME)
    m.block("metal_dark", w, u0 + .06, top - .18, u1 - u0 - .12, .18, VST_D - .10, VST_D + .02, FRAME)   # fascia beam, reads from street
    for uu in (u0, u1):
        for nn in (0, VST_D):
            c = w.at(uu, 0, nn)
            m.box("metal_dark", (c[0], c[1], w.z0 + gv + 1.5), (.12, .12, 3.0), w.angle, FRAME)
    # door leaves inside the front glass
    m.block("metal_dark", w, uc - .04, gv + .05, .08, 2.45, VST_D - .02, VST_D + .08, FRAME)
    m.block("metal_dark", w, u0 + .1, gv + 2.5, u1 - u0 - .2, .08, VST_D - .02, VST_D + .08, FRAME)
    for hs in (-.15, .15):
        a = w.at(uc + hs, gv + 1.0, VST_D + .06); b2 = w.at(uc + hs, gv + 1.65, VST_D + .06)
        m.tube("metal", [a, b2], .022, 6, "#8f9296")
    # floor slab + a small step in front (ground floor level = w.z0 + gv)
    zfg = w.z0 + gv
    c = w.at(uc, 0, VST_D / 2)
    m.box("concrete", (c[0], c[1], zfg - .05), (3.6, VST_D, .10), w.angle, "#a8a49a")
    c2 = w.at(uc, 0, VST_D + .45)
    m.box("concrete", (c2[0], c2[1], zfg - .09), (4.0, .8, .10), w.angle, "#9d9990")


def pergola(m, p0, p1, at, z, ang):
    """Wood pergola over the rooftop-bar corner: 4 posts, 2 beams, slats."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = (p1 - p0) / np.linalg.norm(p1 - p0)
    n_in = np.array([-d[1], d[0]])          # left of travel = inward for a CCW ring
    base = p0 + d * at + n_in * 3.4
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    W = lambda u, v: (base[0] + u * ca - v * sa, base[1] + u * sa + v * ca)
    for uu in (-2.1, 2.1):
        for vv in (-1.3, 1.3):
            x, y = W(uu, vv)
            m.box("wood", (x, y, z + 1.25), (.14, .14, 2.5), ang, "#7a6244")
    for vv in (-1.3, 1.3):
        x, y = W(0, vv)
        m.box("wood", (x, y, z + 2.61), (4.6, .16, .22), ang, "#6d5739")
    for k in range(7):
        uu = -2.1 + k * .7
        x, y = W(uu, 0)
        m.box("wood", (x, y, z + 2.75), (.09, 3.1, .07), ang, "#8a6f4d")


def bulkhead(m, R, z, ang):
    """Stair/lift bulkhead on the roof with a door toward the boulevard."""
    poly = Polygon(R)
    p = poly.representative_point()
    d3 = np.array(R[0], float) - np.array(R[3], float); d3 /= np.linalg.norm(d3)   # along edge 3
    n3 = np.array([d3[1], -d3[0]])                                                  # outward
    c = np.array([p.x, p.y]) + d3 * 3.0 + n3 * 2.0
    m.box("plaster", (c[0], c[1], z + 1.45), (3.2, 2.5, 2.9), math.degrees(math.atan2(d3[1], d3[0])), "#b0aca2")
    a = c - d3 * 1.6 + n3 * 1.27; bq = c + d3 * 1.6 + n3 * 1.27
    wd = Wall(a, bq, z, z + 2.9)
    m.panel("metal_dark", wd, 1.1, .02, 1.0, 2.1, .03, "#42464a")
    m.block("concrete", wd, .9, 2.18, 1.4, .10, .02, .50, "#a5a199")
    for f in (-2.6, 2.4):
        x, y = c[0] + d3[0] * f - d3[1] * 2.2, c[1] + d3[1] * f + d3[0] * 2.2
        m.tube("metal_dark", [(x, y, z - .05), (x, y, z + .7)], .09, 6, "#5d6165")