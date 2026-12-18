"""Българска национална телевизия (BNT), Сан Стефано 29, Sofia.

A socialist-era TV house (1970s): three data parts

  - the 12-storey TOWER (w508173984, 35.3 m), a rotated rectangle ~20x18.4 m:
    sun-faded beige-grey concrete, full-height pilasters dividing the facade
    into ~3 m bays, recessed blue-grey glass with concrete spandrels below,
    scattered AC units, and a grey metal PARAPET band around the roof;
  - the 4-storey WING (w698771932, 12.1 m) wrapping the SE side: ribbon
    windows per floor, flat roof with a low parapet;
  - the 2-storey ANNEX (w698771933, 6.3 m) strip on the SW face;
  - the red БНТ name board on the parapet of the tower's NW (street) corner,
    white block letters;
  - the main entrance on the NW face: canopy, glass doors, flag poles with
    the Bulgarian tricolour and the EU flag (photo).

Params: wall_color, accent, roof_color.
"""
import math
import numpy as np
from ks import Wall, Opening
from parts.clutter import ac_unit, vent

CONC = "#b3ac9f"          # sun-faded beige-grey concrete
PIL = "#c2bbad"           # pilasters, a touch lighter
SPAN = "#aba497"          # spandrel panels under the windows
GLASS = "#5a6a76"         # blue-grey office glass
PARA = "#8f959a"          # grey metal parapet
FASC = "#cdd0d2"          # light parapet cap
RED = "#b5122e"           # the BNT sign
WHITE = "#e8e6e0"
DARK = "#2a2d31"
ROOF = "#878c90"          # flat roof gravel-grey, a touch darker than the parapet

TOWER_ID, WING_ID, ANNEX_ID = "w508173984", "w698771932", "w698771933"
PARA_H = 1.7              # parapet band height on the tower
FLOOR_H = 2.81            # (35.3 - 1.7) / 12

# ---------------------------------------------------------------- block letters
GLYPHS = {
    "Б": [(0, 0, 1, 7), (1, 6, 4, 7), (1, 3, 4, 4), (4, 0, 5, 4), (1, 0, 4, 1)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 6)],
}
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def _prism(m, mat, w, q, n0, n1, color):
    """Closed solid prism of a CCW (u,v) polygon extruded n0..n1 out of the wall."""
    out = [w.at(a, b, n1) for a, b in q]
    inn = [w.at(a, b, n0) for a, b in q]
    n = len(q)
    for i in range(1, n - 1):
        m.tri(mat, np.array([out[0], out[i], out[i + 1]]), None, color)
    for i in range(1, n - 1):
        m.tri(mat, np.array([inn[0], inn[i + 1], inn[i]]), None, color)
    for i in range(n):
        j = (i + 1) % n
        ao, bo, ai, bi = np.array(out[i]), np.array(out[j]), np.array(inn[i]), np.array(inn[j])
        du, dv = q[j][0] - q[i][0], q[j][1] - q[i][1]
        L = math.hypot(du, dv) or 1.0
        du, dv = dv / L, -du / L
        des = np.array([w.d[0] * du, w.d[1] * du, dv])
        nrm = np.cross(bo - ao, bi - ao)
        m.quad(mat, *(ao, bo, bi, ai) if nrm @ des > 0 else (ai, bi, bo, ao), color)


def block_text(m, w, u, v, text, h, color, n=0.0, mat="flat", depth=.10):
    """Block Cyrillic letters as SOLID prisms standing out of a wall."""
    s = h / 7.0
    for ch in text:
        g = GLYPHS.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple) and len(st) == 4:
                    u0, v0, u1, v1 = st
                    q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                else:
                    q = st
                q = _quad_ccw([(u + a * s, v + b * s) for a, b in q])
                _prism(m, mat, w, q, n, n + depth, color)
        u += ADV * s


def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    z0, zg, z1 = b.z0, b.zg, b.z1
    wc = P.get("wall_color") or CONC
    rc = P.get("roof_color") or ROOF
    m.cover(b.id)

    parts = {p["id"]: p for p in (b.parts or [])}
    tw = parts.get(TOWER_ID)
    wg = parts.get(WING_ID)
    an = parts.get(ANNEX_ID)
    tr = [tuple(q[:2]) for q in tw["ring"]] if tw else ring[:4]
    wr = [tuple(q[:2]) for q in wg["ring"]] if wg else []
    ar = [tuple(q[:2]) for q in an["ring"]] if an else []
    h_t = tw["height"] if tw else 35.3
    h_w = wg["height"] if wg else 12.1
    h_a = an["height"] if an else 6.3

    # pull parts that share a wall with the tower 10 cm off it (no flicker)
    def shrink(rg, shared):
        ccx = sum(p[0] for p in rg) / len(rg)
        ccy = sum(p[1] for p in rg) / len(rg)
        out = []
        for p in rg:
            if any(abs(p[0] - s[0]) < .3 and abs(p[1] - s[1]) < .3 for s in shared):
                dx, dy = ccx - p[0], ccy - p[1]
                dl = math.hypot(dx, dy) or 1.0
                p = (p[0] + dx / dl * .10, p[1] + dy / dl * .10)
            out.append(p)
        return out

    wr = shrink(wr, tr) if wr else []
    ar = shrink(ar, tr[:2]) if ar else []

    # entrance point on the main ring (edge 6, at 40.23) -> nearest tower wall
    ent = None
    for e in (b.entrances or []):
        if e.get("kind") == "main":
            p0, p1 = np.asarray(ring[e["edge"]], float), np.asarray(ring[(e["edge"] + 1) % len(ring)], float)
            ent = p0 + (p1 - p0) * (e.get("at", 0) / (np.linalg.norm(p1 - p0) or 1))
    if ent is None:
        ent = np.mean(tr, axis=0)

    # ---------------------------------------------------- lod 2: massing only
    if lod == 2:
        for rg, h in ((tr, h_t), (wr, h_w), (ar, h_a)):
            if len(rg) >= 3:
                m.prism("flat", rg, z0, zg + h, color=wc, top_mat="flat", top_color=rc)
        for i in range(4):                              # parapet band reads even far away
            w = Wall(tr[i], tr[(i + 1) % 4], z0, zg + h_t)
            m.block("flat", w, 0, w.H - PARA_H, w.L, PARA_H, 0, .20, PARA)
        return

    # ---------------------------------------------------- tower
    zt = zg + h_t                                      # tower roof level
    zpar = zt - PARA_H
    nw = len(tr)
    for i in range(nw):
        w = Wall(tr[i], tr[(i + 1) % nw], z0, zt)
        L, H = w.L, w.H
        v_g = zg - z0                                  # v of street level
        n_bay = max(1, round(L / 3.05))
        bw = L / n_bay
        ops = []
        if lod == 0:
            for f in range(12):
                vb = v_g + f * FLOOR_H
                for k in range(n_bay):
                    ops.append(Opening((k + .5) * bw - .82, vb + .8, 1.64, 1.75, .3))
        m.wall("plaster", w, ops, wc)
        if lod == 0:
            for k in range(n_bay + 1):                 # full-height pilasters, deep relief
                m.block("plaster", w, min(max(k * bw - .28, 0), L - .56), v_g, .56, zpar - v_g, 0, .20, PIL)
            for f in range(12):                        # window + spandrel per bay per floor
                vb = v_g + f * FLOOR_H
                for k in range(n_bay):
                    cu = (k + .5) * bw
                    m.block("plaster", w, cu - bw / 2 + .28, vb, bw - .56, .8, 0, .05, SPAN)
                    m.panel("glass", w, cu - .82, vb + .8, 1.64, 1.75, -.07, GLASS)
                    m.block("plaster", w, cu - .05, vb + .8, .10, 1.75, 0, .10, PIL)   # centre mullion
                    m.block("plaster", w, cu - .90, vb + .72, 1.8, .10, 0, .14, PIL)   # sill band
                    m.block("plaster", w, cu - .90, vb + 2.55, 1.8, .12, 0, .14, PIL)  # lintel band
                    if r.random() < .22:               # scattered AC units
                        ac_unit(m, w, cu + .55, vb + .05, r)
        else:                                          # lod 1: cheap window strips
            for f in range(12):
                vb = v_g + f * FLOOR_H
                m.panel("flat", w, .6, vb + .8, L - 1.2, 1.75, .02, GLASS)
        # grey metal parapet band + light cap
        m.block("metal", w, 0, H - PARA_H, L, PARA_H, 0, .22, PARA)
        m.block("metal", w, 0, H - .10, L, .10, 0, .30, FASC)
    m.polygon("ballast", tr, zt - .02, color=rc)       # tower roof, gravel ballast
    if lod == 0:                                       # roof plant so the big roof reads
        tcx = sum(p[0] for p in tr) / 4
        tcy = sum(p[1] for p in tr) / 4
        for dx, dy in ((-3.5, -3.0), (3.0, 2.5), (-3.0, 3.5)):
            vent(m, tcx + dx, tcy + dy, zt, r)

    # ---------------------------------------------------- БНТ sign on the NW face
    # the entrance sits on one tower wall: pick the wall the entrance point is on
    bi, bd = 0, 1e9
    for i in range(nw):
        w = Wall(tr[i], tr[(i + 1) % nw], z0, zt)
        dperp = abs(float(w.n @ (ent - np.asarray(tr[i], float))))
        if dperp < bd:
            bi, bd = i, dperp
    w = Wall(tr[bi], tr[(bi + 1) % nw], z0, zt)
    u_s = max(1.0, w.L * .12)
    v_s = w.H - 2.2                                   # board mounted on the parapet band
    m.block("flat", w, u_s, v_s, 3.6, 1.7, 0, .30, RED)
    if lod == 0:
        block_text(m, w, u_s + .55, v_s + .35, "БНТ", 1.0, WHITE, n=.30, depth=.08)

    # ---------------------------------------------------- wing (4 floors, ribbon windows)
    for i in range(len(wr)):
        w = Wall(wr[i], wr[(i + 1) % len(wr)], z0, zg + h_w)
        L, H = w.L, w.H
        v_g = zg - z0
        ops = []
        for f in range(4):
            vb = v_g + .6 + f * (h_w - 1.4) / 4
            if L > 2.4:
                ops.append(Opening(.7, vb, L - 1.4, 1.55, .3))
            if lod == 0 and L > 2.4:
                m.panel("glass", w, .7, vb, L - 1.4, 1.55, -.07, GLASS)
                n_m = max(1, round(L / 1.6))
                for k in range(n_m + 1):               # mullions
                    m.block("plaster", w, min(max(.7 + (L - 1.4) * k / n_m - .06, 0), L - .12), vb, .12, 1.55, 0, .10, PIL)
        m.wall("plaster", w, ops, wc)
        if lod >= 1 and L > 2.4:
            for f in range(4):
                vb = v_g + .6 + f * (h_w - 1.4) / 4
                m.panel("flat", w, .7, vb, L - 1.4, 1.55, .02, GLASS)
        m.block("plaster", w, 0, H - .9, L, .9, 0, .16, PIL)      # low parapet
    if wr:
        m.polygon("ballast", wr, zg + h_w - .02, color=rc)
        if lod == 0:
            wcx = sum(p[0] for p in wr) / len(wr)
            wcy = sum(p[1] for p in wr) / len(wr)
            zr = zg + h_w
            for dx, dy in ((-6.0, 2.0), (4.0, -4.0), (0.0, 6.0)):
                vent(m, wcx + dx, wcy + dy, zr, r)
            # stair bulkhead + AC plant so the long roof reads from above, not as a slab;
            # anchored along the longest roof edge so it can't hang over a skewed parapet
            be, bl = 0, 0.0
            for i in range(len(wr)):
                qx, qy = wr[(i + 1) % len(wr)], wr[i]
                e2 = (qx[0] - qy[0]) ** 2 + (qx[1] - qy[1]) ** 2
                if e2 > bl:
                    be, bl = i, e2
            bl = math.sqrt(bl)
            ra = math.atan2(wr[(be + 1) % len(wr)][1] - wr[be][1], wr[(be + 1) % len(wr)][0] - wr[be][0])
            ax, ay = math.cos(ra), math.sin(ra)
            bx, by = wcx + ax * bl * .30, wcy + ay * bl * .30
            m.box("plaster", (bx, by, zr + 1.3), (4.0, 3.0, 2.6), ra, wc)
            m.box("concrete_panel", (bx - ay * 4.5, by + ax * 4.5, zr + .60), (2.4, 1.6, 1.2), ra, "#9a968c")
            m.box("concrete_panel", (bx + ay * 4.5, by - ax * 4.5, zr + .50), (1.8, 1.4, 1.0), ra, "#8f8b81")

    # ---------------------------------------------------- annex (2 floors)
    for i in range(len(ar)):
        w = Wall(ar[i], ar[(i + 1) % len(ar)], z0, zg + h_a)
        L, H = w.L, w.H
        v_g = zg - z0
        ops = []
        if L > 2.0:
            n_w2 = max(1, round(L / 3.0))
            for f in range(2):
                vb = v_g + .8 + f * 3.0
                for k in range(n_w2):
                    ops.append(Opening((k + .5) * L / n_w2 - .7, vb, 1.4, 1.5, .3))
                    if lod == 0:
                        cu = (k + .5) * L / n_w2
                        m.panel("glass", w, cu - .7, vb, 1.4, 1.5, -.07, GLASS)
        m.wall("plaster", w, ops, wc)
        if lod >= 1 and L > 2.0:
            for f in range(2):
                vb = v_g + .8 + f * 3.0
                m.panel("flat", w, .6, vb, L - 1.2, 1.5, .02, GLASS)
        m.block("plaster", w, 0, H - .7, L, .7, 0, .14, PIL)
    if ar:
        m.polygon("ballast", ar, zg + h_a - .02, color=rc)

    # ---------------------------------------------------- entrance: canopy + flags (NW face)
    w = Wall(tr[bi], tr[(bi + 1) % nw], z0, zt)
    u_e = float(np.dot(ent - np.asarray(tr[bi], float), w.d))
    u_e = min(max(u_e, 2.0), w.L - 2.0)
    v_g = zg - z0
    if lod == 0:
        m.panel("glass", w, u_e - 1.6, v_g, 3.2, 2.5, .03, DARK)      # door glazing
        m.block("plaster", w, u_e - 1.8, v_g, .3, 2.9, 0, .18, PIL)   # jambs
        m.block("plaster", w, u_e + 1.5, v_g, .3, 2.9, 0, .18, PIL)
        m.block("plaster", w, u_e - 1.8, v_g + 2.9, 3.6, .3, 0, .18, PIL)
    m.block("metal", w, u_e - 2.2, v_g + 3.0, 4.4, .25, 0, 1.7, PARA)  # canopy
    # flag poles in front of the entrance
    nrm = np.array([w.n[0], w.n[1]])
    base = np.asarray(tr[bi], float) + w.d * u_e + nrm * 2.2
    for k, kind in enumerate(("bg", "eu", "bg")):
        px, py = base[0] + (k - 1) * 1.1 * w.d[0], base[1] + (k - 1) * 1.1 * w.d[1]
        m.tube("metal", [[px, py, zg], [px, py, zg + 9.0]], .05, 6, "#b9b8b2")
        if lod == 0:
            fw, fh = 1.5, .95
            fx, fy = px + nrm[0] * .05, py + nrm[1] * .05
            if kind == "bg":                            # white / green / red horizontal
                for j, col in enumerate(("#e8e6e0", "#2f7d4f", "#b5122e")):
                    zt0 = zg + 9.0 - .05 - (j + 1) * fh / 3
                    m.quad("flat", (px, py, zt0 + fh / 3), (fx + fw * w.d[0], fy + fw * w.d[1], zt0 + fh / 3),
                           (fx + fw * w.d[0], fy + fw * w.d[1], zt0), (px, py, zt0), col)
            else:                                       # EU: blue field, gold ring
                zt0 = zg + 9.0 - .05 - fh
                m.quad("flat", (px, py, zt0 + fh), (fx + fw * w.d[0], fy + fw * w.d[1], zt0 + fh),
                       (fx + fw * w.d[0], fy + fw * w.d[1], zt0), (px, py, zt0), "#2c3f8f")
                for a in range(8):
                    ang = 2 * math.pi * a / 8
                    mx = fx + fw / 2 + .28 * math.cos(ang) * w.d[0]
                    my = fy + fw / 2 + .28 * math.sin(ang) * w.d[1]
                    mz = zt0 + fh / 2 + .28 * math.sin(ang)
                    m.quad("flat", (mx - .05, my - .05, mz + .05), (mx + .05, my - .05, mz + .05),
                           (mx + .05, my + .05, mz - .05), (mx - .05, my + .05, mz - .05), "#e8c447")
    _ = z1  # main-ring height kept for reference; parts drive the real volumes