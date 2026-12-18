"""Британско посолство (British Embassy, Moskovska 9, Triaditsa).

A late-1990s office block (9 floors, 32.4 m to the parapet) on the corner of
Moskovska: the whole south-west street front is one convex, blue-green glass
curtain wall (9 faceted segments bulging ~2.2 m out, horizontal spandrel band
per floor, slim steel columns in front of the recessed dark lobby glass, a
pale plaster entablature over the lobby), everything else is pale grey plaster
with narrow punched window pairs and many blank bays. On the pavement: a grey
plaster balustrade with planters and three flag poles (EU, UK, Bulgaria). Flat roof with a glazed
stair penthouse and a slim steel canopy frame.

Params: wall_color (stone cladding), accent (curtain glass tint), roof_color."""
import math
import numpy as np
from ks import Wall, Opening, rng
from parts.windows import window, GLASS
from parts.roofs import flat_roof

PLASTER_W = "#b6b4ac"      # sun-faded pale grey plaster, side/rear facades
GLASS_C = "#6f9fae"        # blue-green curtain glass
SPAN = "#c8cccd"           # spandrel band, light grey metal
MULL = "#9ba1a3"           # mullions
LOBBY = "#232b2f"          # recessed lobby glass, near black
BALU = "#96938b"           # grey stone balustrade
PLANT = "#4c5c38"          # planter shrub
METAL = "#b9bdbf"
ROOF = "#57585c"
EU = "#27357f"
GOLD = "#d8b62a"
BG_W, BG_G, BG_R = "#f2f0ea", "#2a7f62", "#b53233"
UK_B, UK_W, UK_R = "#2a3670", "#e8e6e0", "#b03038"

LOBBY_H = 4.8              # ground-floor lobby height
ENT_H = 1.1                # stone entablature over the lobby
SEG = 9                    # curtain-wall facets
BULGE = 2.2                # outward bulge of the arc at mid-span
NFLOOR = 8                 # floors above the lobby


def _arc(p0, p1, nrm, bulge, segs):
    """Quadratic bezier p0..p1 bulging `bulge` m along nrm; returns point list."""
    p0, p1, nrm = np.asarray(p0, float), np.asarray(p1, float), np.asarray(nrm, float)
    c = (p0 + p1) / 2 + nrm * (2.0 * bulge)
    t = np.linspace(0, 1, segs + 1)[:, None]
    pts = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * c + t ** 2 * p1
    return [tuple(q) for q in pts]


def build(b, m, lod, r, P):
    R = b.ring
    E = {e["i"]: e for e in b["edges"]}
    zg, z1 = b.zg, b.z1
    H = z1 - zg
    glass = P.get("accent") or GLASS_C
    fh = (H - LOBBY_H - ENT_H) / NFLOOR          # ~3.3 m per upper floor
    e = E.get(1)
    nrm = np.asarray(e["normal"], float) if e else np.asarray([-.305, -.952])

    # ---------------------------------------------------------------- curtain wall on edge 1 (Moskovska)
    arc = _arc(R[1], R[2], nrm, BULGE, SEG)
    walls = [Wall(arc[i], arc[i + 1], zg, z1) for i in range(SEG)]
    if lod == 2:
        for w in walls:
            m.wall("flat", w, color=glass)
    elif lod == 1:
        zc = LOBBY_H + ENT_H
        for w in walls:
            m.quad("flat", w.at(0, zc), w.at(w.L, zc), w.at(w.L, H), w.at(0, H), glass)
            for f in range(NFLOOR):
                v = zc + f * fh + fh * .55
                m.block("flat", w, 0, v, w.L, .18, 0, .06, "#7d8f94")
    else:
        zc = LOBBY_H + ENT_H                 # curtain glass starts above the lobby entablature
        for w in walls:
            m.quad("glass_curtain", w.at(0, zc, -.02), w.at(w.L, zc, -.02), w.at(w.L, H, -.02), w.at(0, H, -.02), glass)
            for f in range(NFLOOR + 1):
                v = zc + f * fh
                if v + .6 > H: break
                m.block("metal", w, 0, v, w.L, .55, -.02, .10, SPAN)
            for u in np.linspace(.06, w.L - .06, 3):
                m.block("metal", w, u - .05, zc, .10, H - zc - .3, -.02, .12, MULL)
            m.block("metal", w, 0, H - .3, w.L, .3, -.02, .12, MULL)
        for w in walls:
            m.quad("glass", w.at(0, .05, -1.7), w.at(w.L, .05, -1.7), w.at(w.L, LOBBY_H, -1.7), w.at(0, LOBBY_H, -1.7), LOBBY)
            m.block("metal", w, 0, LOBBY_H, w.L, ENT_H, -1.7, .55, "#565c61")   # dark steel fascia over the lobby
            m.block("metal", w, 0, LOBBY_H + ENT_H - .14, w.L, .14, -1.7, .60, "#41474c")
        for p in arc:
            m.tube("metal", [(p[0], p[1], zg), (p[0], p[1], zg + LOBBY_H)], .17, 8, METAL)
        w = walls[int(SEG * .7)]
        m.panel("flat", w, w.L * .5 - 1.1, .05, 2.2, 2.8, -1.66, "#31383c")

    # ---------------------------------------------------------------- side/rear facades: pale plaster, narrow glazed pairs
    wall = P.get("wall_color") or PLASTER_W
    for i in range(len(R)):
        if i == 1:
            continue
        w = Wall(R[i], R[(i + 1) % len(R)], b.z0, z1)
        if w.L < 1.2:
            m.wall("flat" if lod == 2 else "plaster", w, color=wall)
            continue
        if lod == 2:
            m.wall("flat", w, color=wall)
            continue
        party = E[i]["party"] > .5 if i in E else False
        if lod == 1 or party:
            m.wall("plaster", w, color=wall)
            if lod == 1 and not party:
                n = max(1, round(w.L / 3.4))
                for f in range(NFLOOR):
                    m.block("flat", w, w.L * .08 / n, zg + LOBBY_H + ENT_H + .6 - b.z0 + f * fh, w.L * .84 / n, 1.3, 0, .03, "#5f7278")
            continue
        n = max(1, round(w.L / 3.2))
        s = w.L / n
        v0 = zg + LOBBY_H + ENT_H + .62 - b.z0
        floors = max(1, int((H - LOBBY_H - ENT_H - .5) / fh))
        pw, gp = .9, .35                        # narrow leaf + plaster pier between the pair
        ops = []
        for f in range(floors):
            for k in range(n):
                cu = k * s + s * .5
                if r.random() < .35:            # many bays stay blank, like the real facade
                    continue
                u0 = cu - (2 * pw + gp) * .5
                if u0 < .5 or u0 + 2 * pw + gp > w.L - .5:
                    continue
                ops.append(Opening(u0, v0 + f * fh, pw, 1.9, .18))
                ops.append(Opening(u0 + pw + gp, v0 + f * fh, pw, 1.9, .18))
        m.wall("plaster", w, ops, color=wall)
        for op in ops:
            window(m, w, op.u, op.v, op.w, op.h, 0, "dark", rng(round(w.p[0], 1), round(op.u, 1)), sill=False)
        m.block("plaster", w, 0, (z1 - b.z0) - .3, w.L, .3, 0, .12, "#a9a79f")

    # ---------------------------------------------------------------- balustrade + planters in front (edge 1)
    if lod < 2:
        off = []
        for k in range(SEG + 1):
            a = np.asarray(arc[max(k - 1, 0)]); c = np.asarray(arc[min(k + 1, SEG)])
            d = c - a; d = d / (np.linalg.norm(d) or 1)
            off.append(tuple(np.asarray(arc[k]) + np.asarray([d[1], -d[0]]) * 2.0))
        if lod == 0:
            for i in range(SEG):
                w = Wall(off[i], off[i + 1], zg, zg + 1.0)
                m.block("plaster", w, 0, 0, w.L, .16, -.05, .14, BALU)          # bottom rail
                m.block("plaster", w, 0, .92, w.L, .14, -.07, .17, "#a8a59d")   # top rail
                for u in np.arange(.21, w.L - .1, .42):
                    m.block("plaster", w, u, .16, .10, .76, -.02, .10, BALU)    # balusters
            for k in range(0, SEG + 1, 3):
                p = np.asarray(arc[k]) + nrm * 2.0
                m.box("plaster", (p[0], p[1], zg + .62), (.55, .55, 1.24), 0, BALU)
                m.box("plaster", (p[0], p[1], zg + 1.30), (.72, .72, .12), 0, "#a8a59d")
                m.box("plaster", (p[0], p[1], zg + 1.68), (.62, .62, .64), 0, "#918e87")
                m.box("hedge", (p[0], p[1], zg + 2.16), (.5, .5, .42), 0, PLANT)
        else:
            for i in range(SEG):
                w = Wall(off[i], off[i + 1], zg, zg + 1.0)
                m.wall("flat", w, color=BALU)

    # ---------------------------------------------------------------- flag poles (EU, UK, BG) in front
    if lod < 2:
        p0 = np.asarray(R[1], float); p1 = np.asarray(R[2], float)
        d = p1 - p0; Ln = np.linalg.norm(d); d /= Ln
        for t, kind in ((.58, "eu"), (.68, "uk"), (.78, "bg")):
            p = p0 + d * (Ln * t) + nrm * 3.4
            top = zg + 10.5
            m.tube("metal", [(p[0], p[1], zg), (p[0], p[1], top)], .09, 6, "#8f9294")
            if lod == 0:
                FW = 1.25                                   # flag width, hangs along the facade
                E2 = d * FW
                zt = top - .3 - {"eu": 0.0, "uk": .55, "bg": 1.0}[kind]
                q = lambda a, z: (p[0] + E2[0] * a, p[1] + E2[1] * a, z)
                if kind == "bg":
                    for (c0, c1), col in (((0, 1 / 3), BG_W), ((1 / 3, 2 / 3), BG_G), ((2 / 3, 1), BG_R)):
                        m.quad("fabric", q(c0 * FW, zt - .5), q(c1 * FW, zt - .5), q(c1 * FW, zt), q(c0 * FW, zt), col)
                elif kind == "eu":
                    m.quad("fabric", q(0, zt - 1.0), q(FW, zt - 1.0), q(FW, zt), q(0, zt), EU)
                    ctr = np.asarray([p[0] + E2[0] * .5, p[1] + E2[1] * .5, zt - .5])
                    dd = np.asarray([d[0], d[1], 0.0]); zz = np.asarray([0.0, 0.0, 1.0])
                    for k in range(10):
                        ang = 2 * math.pi * k / 10
                        s0 = ctr + dd * (.26 * math.cos(ang)) + zz * (.26 * math.sin(ang))
                        m.tri("flat", [s0 + zz * .05, s0 + dd * .04, s0 - zz * .05], None, GOLD)
                        m.tri("flat", [s0 - zz * .05, s0 - dd * .04, s0 + zz * .05], None, GOLD)
                else:
                    off = np.asarray([nrm[0], nrm[1], 0.0]) * .02
                    Q = lambda a, z: tuple(np.asarray(q(a, z)) + off)
                    m.quad("fabric", q(0, zt - 1.0), q(FW, zt - 1.0), q(FW, zt), q(0, zt), UK_B)
                    for (a0, a1), za, zb, col in (((0, FW), zt - .62, zt - .38, UK_W), ((0, FW), zt - .56, zt - .44, UK_R),
                                                   ((.52, .73), zt - 1.0, zt, UK_W), ((.57, .68), zt - 1.0, zt, UK_R)):
                        m.quad("fabric", Q(a0, za), Q(a1, za), Q(a1, zb), Q(a0, zb), col)
            else:
                m.panel("flat", Wall(tuple(p[:2]), tuple((p + d)[:2]), zg, zg + 1), 0, 9.2, 1.2, .8, 0, "#8a8f96")

    # ---------------------------------------------------------------- roof
    flat_roof(m, b, z1, lod, r, parapet=.9, color=P.get("roof_color") or ROOF, details=False)
    if lod == 0:
        cx, cy = b.centre
        m.box("glass_curtain", (cx - 2, cy - 2, z1 + 1.4), (9, 6, 2.8), 0, "#7fa2ab")
        m.box("metal", (cx - 2, cy - 2, z1 + 2.9), (9.4, 6.4, .25), 0, "#8d9094")