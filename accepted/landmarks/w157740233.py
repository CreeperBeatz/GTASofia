"""ЦУМ (TZUM), Sofia, bul. Княгиня Мария Луиза / Serdika.

A 1950s monumental department store on a whole city block:
- ground floor: rusticated pink-buff granite, an arcade of round-arched openings
  between heavy piers (shop glazing inside, dome awnings at the entrances)
- three upper floors: cream stone facing, two tall windows per bay separated by
  pilasters, thin string courses, white sills and surrounds
- attic floor: arched blind niches with keystones
- big stepped cornice, flat roof, red ЦУМ letters standing on the cornice.
Photos: cityphotos/w157740233_1..5.jpg.

Params: wall_color (upper stone), wall_color2 (granite base), roof_color, accent (sign)."""
import math
import numpy as np
import os, sys                                                  # so the file also runs standalone: python gen/landmarks/ID.py
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(_HERE))
for _p in (_ROOT, os.path.join(_ROOT, "gen")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from ks import Wall, Opening
from arch.utility import _tint


def wallmap(b, z0, z1):
    """[(edge record, Wall)] for the outline, walls facing outwards."""
    ring = [tuple(p[:2]) for p in b.ring]
    edges = list(b.get("edges") or [])
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
            for i in range(len(ring)))
    if a < 0:                                            # clockwise stored: flip ring and edge order
        ring = ring[::-1]
        edges = [edges[(len(ring) - 1 - j) % len(ring)] for j in range(len(ring))] if edges else edges
    return ring, [(edges[i] if i < len(edges) else None,
                   Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1)) for i in range(len(ring))]

UPPER = "#e7dfca"          # cream stone facing, sun-faded
STONE = "#c4ab90"          # rusticated pink-buff granite
TRIM = "#f3eedd"           # white trim
GLASS = "#4e6272"          # sky glass, dusty
SHOPGL = "#333f47"         # dark shop glass
ROOF = "#6b675f"
RED = "#b8342c"            # the ЦУМ letters
AWNING = "#e9dfc6"
FRM = "#efe9d6"            # window frames

GF = 4.0                   # arcade storey height
FL = 2.85                  # typical floor
BAY = 4.65                 # bay spacing
AWW, AWH, AR = 2.9, 1.75, 1.45       # arcade opening: rect w/h + arch radius
WW, WH = 1.7, 2.05                  # floor windows
ARW, ARH = 1.7, 1.05                  # attic arched window: width, rect part

GLYPHS = {
    "Ц": (.85, [(0, 0, 0, .82), (0, .82, .68, .82), (.68, .82, .68, 0), (.72, -.18, .95, -.38)]),
    "У": (.8, [(0, 1, .42, .05), (.84, 1, .42, .42), (.42, .42, .42, -.3)]),
    "М": (.95, [(0, 0, 0, 1), (0, 1, .475, .4), (.475, .4, .95, 1), (.95, 1, .95, 0)]),
}


def _seg(m, w, x0, y0, x1, y1, t, n0, n1, color):
    """One stroke bar on a wall frame (x0,y0 -> x1,y1, thickness t, from n0 to n1 out)."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return
    px, py = -dy / L * t / 2, dx / L * t / 2
    A, B, C, D = (x0 + px, y0 + py), (x1 + px, y1 + py), (x1 - px, y1 - py), (x0 - px, y0 - py)
    P = [w.at(a[0], a[1], n0) for a in (A, B, C, D)] + [w.at(a[0], a[1], n1) for a in (A, B, C, D)]
    c = np.mean(np.asarray(P), axis=0)
    for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        q = [P[i] for i in f]
        n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))
        if np.dot(n, np.subtract(np.mean(q, axis=0), c)) < 0:
            q = q[::-1]
        m.quad("plastic", q[0], q[1], q[2], q[3], color)


def _text(m, w, u, v, h, s, color, n0=.03, n1=.12, gap=.14):
    """Text of stroke letters, centred on u, baseline at v, letter height h."""
    total = (sum(GLYPHS[ch][0] for ch in s) + gap * (len(s) - 1)) * h
    x = u - total / 2
    t = .16 * h
    for ch in s:
        if ch != " ":
            for x0, y0, x1, y1 in GLYPHS[ch][1]:
                _seg(m, w, x + x0 * h, v + y0 * h, x + x1 * h, v + y1 * h, t, n0, n1, color)
        x += (GLYPHS[ch][0] + gap) * h
    return total


def _arch_ops(uc, v0, wd, hrect, r_head, depth=.3):
    """Rectangular opening + stepped semicircular head (arch)."""
    ops = [Opening(uc - wd / 2, v0, wd, hrect, depth)]
    n = 5
    for k in range(n):
        yb = r_head * k / n
        hw = math.sqrt(max(r_head ** 2 - yb ** 2, .02))
        ops.append(Opening(uc - hw, v0 + hrect + yb, 2 * hw, r_head / n, depth))
    return ops


def _fan_glass(m, w, uc, v_s, R, g=-.09, col=None):
    """Semicircular fan glazing over an arch springing line (matte dark, no bars)."""
    nrm = [w.n[0], w.n[1], 0.0]
    pts = [(uc + R * math.cos(a), v_s + R * math.sin(a)) for a in np.linspace(math.pi, 0, 9)]
    for a, b in zip(pts, pts[1:]):
        m.tri("plastic", [w.at(uc, v_s, g), w.at(b[0], b[1], g), w.at(a[0], a[1], g)],
              color=col, normals=[nrm] * 3)


def _awning(m, w, uc, v, R=1.8, H=1.7):
    """Cream rounded quarter-dome awning over an entrance, centred on the wall."""
    prof = [(.03, H), (.3, .96 * H), (.62, .85 * H), (1.0, .68 * H), (1.35, .45 * H), (1.6, .22 * H), (R, 0)]
    x, y, z = w.at(uc, v)
    m.revolve("fabric", prof, (x, y, z), sides=10, color=AWNING)


def build(b, m, lod, r, P):
    ring, ws = wallmap(b, b.z0, b.z1)
    z0, zg, z1 = b.z0, b.zg, b.z1
    gv = zg - z0
    wc = P.get("wall_color") or UPPER
    sc = P.get("wall_color2") or STONE
    rc = P.get("roof_color") or ROOF
    ac = P.get("accent") or RED
    n = len(ring)
    s1, s2, s3, s4 = gv + GF, gv + GF + FL, gv + GF + 2 * FL, gv + GF + 3 * FL   # floor levels (from z0)
    ent = [(p["edge"], p["at"]) for p in b.get("entrances") or []]
    deck = [tuple(p) for p in ring] + [tuple(ring[0])]
    prof = [(0, 0), (.07, .02), (.07, .34), (.2, .5), (.34, .72), (.34, .9), (.06, .9), (.06, 1.02)]

    # ==================================================== lod 2
    if lod == 2:
        m.prism("flat", ring, z0, z1, [], top_mat="flat", color=wc, top_color=rc)
        return

    # ==================================================== lod 1
    if lod == 1:
        m.prism("plaster", ring, z0, z0 + s1, [], top=False, color=_tint(sc, .99))
        m.prism("plaster", ring, z0 + s1, z1, [], top_mat="roof_bitumen", color=wc, top_color=rc)
        m.sweep("plaster", prof, deck, z1 - 1.02, closed=True, color=TRIM)
        for i in range(n):
            e, w = ws[i]
            if e and e.get("party", 0) > .5 or w.L < 1.2:
                continue
            L = w.L
            nb = max(2, round(L / BAY))
            for sv in (s2, s3, s4):
                vl = sv - s1
                for k in range(nb):
                    u = (k + .5) * L / nb
                    if sv < s4:
                        m.panel("glass", w, u - 1.45, vl + .72, 2.9, WH, .02, GLASS)
                    else:
                        m.panel("glass", w, u - .85, vl + .55, 1.7, 1.85, .02, GLASS)
            m.panel("glass_shop", w, 0, gv + .6 - z0, L, 3.1, .02, SHOPGL)
        return

    # ==================================================== lod 0
    def facade(w, i, back=False):
        L = w.L
        nb = max(2, round(L / BAY))
        bu = [(k + .5) * L / nb for k in range(nb)]
        col = _tint(_tint(wc, 1.16) if back else wc, r.uniform(.97, 1.03))
        scol = _tint(_tint(wc, .97) if back else sc, r.uniform(.97, 1.03))
        # ---- ground floor: rusticated wall with the arcade / cart passages
        gw = Wall(w.p, w.q, z0, z0 + s1)
        if back:
            # courtyard side: three arched cart passages on plain stone (photo _4)
            archs = [(bu[round(f * (nb - 1))], 3.0, 2.2, 1.5) for f in (.25, .5, .75)]
        else:
            archs = [(u, AWW, AWH, AR) for u in bu]
        ops = []
        for u, aw, ah, ar in archs:
            ops += _arch_ops(u, gv + .5, aw, ah, ar, .3)
        m.wall("plaster", gw, ops, scol)
        for u, aw, ah, ar in archs:              # arch ring + keystone
            for k in range(7):
                a0, a1 = math.pi - k * math.pi / 7, math.pi - (k + 1) * math.pi / 7
                am = (a0 + a1) / 2
                cu, cv = u + (ar + .1) * math.cos(am), gv + .5 + ah + (ar + .1) * math.sin(am)
                m.block("plaster", gw, cu - .09, cv - .075, .18, .15, .005, .06, _tint(scol, 1.08))
            m.block("plaster", gw, u - .12, gv + .5 + ah + ar + .02, .24, .22, .005, .08, _tint(scol, 1.1))
            if back:
                # dark backdrop so the passages read as openings, not see-through holes
                m.panel("plastic", gw, u - aw / 2 - .1, gv + .4, aw + .2, ah + ar + .2, -.45, "#26221e")
                continue
            m.panel("glass_shop", gw, u - aw / 2 + .06, gv + .55, aw - .12, ah - .05, -.08,
                    _tint(SHOPGL, r.uniform(.9, 1.12)))
            _fan_glass(m, gw, u, gv + .5 + ah, ar - .06, -.08, _tint(scol, .5))
            m.block("metal_dark", gw, u - aw / 2, gv + .5 + ah - .03, aw, .07, -.09, -.04, "#2c343a")
            for ei, at in ent:
                if ei == i and abs(at - u) < 2.4:    # entrance bay: glazed doors + awning
                    m.panel("glass_shop", gw, u - .8, gv + .55, 1.6, 2.5, -.06, _tint(GLASS, .7))
                    m.block("metal", gw, u - .85, gv + .55, 1.7, 2.6, -.07, -.03, "#3a4046")
                    m.block("metal", gw, u - .03, gv + .55, .06, 2.6, -.08, -.02, "#3a4046")
                    _awning(m, gw, u, gv + 3.0)
        # rustication joints on the piers between the arches
        edges_u = sorted(set([0.0, L] + [u + s * AWW / 2 for u in bu for s in (-1, 1)]))
        for a, c in zip(edges_u, edges_u[1:]):
            if c - a < .5:
                continue
            mid = (a + c) / 2
            if any(abs(mid - u) < aw / 2 + .15 for u, aw, _, _ in archs):
                continue
            v = gv + .52
            while v < s1 - .15:
                m.panel("plaster", gw, a + .04, v, c - a - .08, .035, .012, _tint(scol, .78))
                v += .46
        # ---- upper floors: cream wall with windows and pilasters
        uw = Wall(w.p, w.q, z0 + s1, z1)
        uops = []
        for sv in (s2, s3):
            for u in bu:
                uops.append(Opening(u - WW / 2, sv - s1 + .72, WW, WH, .18))
        for u in bu:
            if back:
                uops.append(Opening(u - WW / 2, s4 - s1 + .72, WW, WH, .18))
            else:
                uops += _arch_ops(u, s4 - s1 + .5, ARW, ARH, ARW / 2, .18)
        m.wall("plaster", uw, uops, col)
        for sv in (s2, s3) + ((s4,) if back else ()):
            vl = sv - s1
            for u in bu:
                for du in (0,):
                    uu, vv = u - WW / 2, vl + .72
                    m.panel("glass", uw, uu + .03, vv + .03, WW - .06, WH - .06, -.09,
                            _tint(GLASS, r.uniform(.9, 1.12)))
                    f = .05
                    m.panel("pvc", uw, uu, vv, WW, f, -.04, FRM)
                    m.panel("pvc", uw, uu, vv + WH - f, WW, f, -.04, FRM)
                    m.panel("pvc", uw, uu, vv, f, WH, -.04, FRM)
                    m.panel("pvc", uw, uu + WW - f, vv, f, WH, -.04, FRM)
                    m.panel("pvc", uw, uu + WW / 2 - .02, vv, .04, WH, -.05, FRM)
                    m.block("plaster", uw, uu - .07, vv + WH, WW + .14, .09, .005, .035, TRIM)
                    m.block("concrete", uw, uu - .08, vv - .06, WW + .16, .06, .005, .05, TRIM)
        for k in range(nb + 1):                       # pilasters between the bays
            u = k * L / nb
            m.block("plaster", uw, u - .21, 0, .42, (z1 - z0 - s1) - .1, .005, .055, _tint(col, 1.05))
        for sv in (s2, s3):                           # string courses
            m.block("plaster", uw, 0, sv - s1 - .16, L, .16, .005, .045, TRIM)
        for u in bu:                                  # attic arch furniture
            if back:
                continue
            v_s = s4 - s1 + .5 + ARH
            m.panel("plaster", uw, u - ARW / 2 + .06, s4 - s1 + .56, ARW - .12, ARH - .06, -.16,
                    _tint(col, .62))
            _fan_glass(m, uw, u, v_s, ARW / 2 - .08, -.16, _tint(col, .62))
            for k in range(5):
                a0, a1 = math.pi - k * math.pi / 5, math.pi - (k + 1) * math.pi / 5
                am = (a0 + a1) / 2
                cu, cv = u + (ARW / 2 + .08) * math.cos(am), v_s + (ARW / 2 + .08) * math.sin(am)
                m.block("plaster", uw, cu - .06, cv - .05, .12, .1, .005, .035, TRIM)
            m.block("plaster", uw, u - .08, v_s + ARW / 2 + .01, .16, .14, .005, .045, TRIM)

    for i in range(n):
        e, w = ws[i]
        if w.L < 1.2:
            m.wall("plaster", w, color=_tint(wc, .98))
            continue
        court = bool(e) and e.get("road_dist") is None and w.L > 70
        facade(w, i, back=court or (e.get("party", 0) if e else 0) > .5)

    m.sweep("plaster", prof, deck, z1 - 1.02, closed=True, color=TRIM)
    m.polygon("roof_bitumen", ring, z1 - .05, color=rc)
    # ---- parapet, coping and roof furniture: the roof must not read as a bare sheet
    for i in range(n):
        e, w = ws[i]
        if w.L < 1.2:
            continue
        wr = Wall(w.p, w.q, z1, z1 + .62)
        m.block("plaster", wr, 0, 0, w.L, .5, -.45, -.05, _tint(wc, .99))       # parapet upstand
        m.block("plaster", wr, 0, .5, w.L, .12, -.52, .03, TRIM)                # coping band
        if w.L > 12:
            nb = max(1, int(w.L // 18))
            for k in range(nb):                                                  # stair/mech bulkheads
                bw = 3.0 + r.uniform(0, 1.6)
                u = min(max((k + .5) * w.L / nb + r.uniform(-2, 2), bw / 2 + .3), w.L - bw / 2 - .3)
                bh = 1.0 + r.uniform(0, .8)
                m.block("plaster", wr, u - bw / 2, -.02, bw, bh, -7.2, -3.6, _tint(wc, .97))
                m.block("concrete", wr, u - bw / 2 - .06, bh - .04, bw + .12, .1, -7.3, -3.5, TRIM)
            for k in range(2):                                                   # vents / extract units
                u = w.L * r.uniform(.12, .88)
                m.block("metal", wr, u - .35, -.02, .7, .55 + r.uniform(0, .45), -2.7, -1.7, "#6a7076")
    # ---- ЦУМ letters standing on the cornice, over the longest boulevard facade
    cand = [i for i in range(n) if ws[i][0] and ws[i][0].get("road_dist") is not None
            and ws[i][0].get("party", 0) <= .5]
    E2 = max(cand or range(n), key=lambda i: ws[i][1].L)
    e, w = ws[E2]
    _text(m, w, w.L / 2, (z1 - z0) + .18, 2.6, "ЦУМ", ac, .05, .2, gap=.2)

def main():
    """Self-test: read the real building from the dataset, build it at all three LODs, check triangle counts."""
    from ks import D, Mesh, rng
    from ks.data import locate
    region, _cell = locate("w157740233", sample=False)
    if region:
        D.use(region)
    b = D.by_id["w157740233"]
    print(f"w157740233 ЦУМ: ring {len(b.ring)} pts, {b.z1 - b.zg:.1f} m, {b['levels']} levels")
    for lod in (0, 1, 2):
        m = Mesh()
        build(b, m, lod, rng(b.id), {})
        print(f"  lod{lod}: {m.tris} triangles")


if __name__ == "__main__":
    main()
