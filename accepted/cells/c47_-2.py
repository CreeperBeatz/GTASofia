"""c47_-2  Mladost 1 south-east: The Mall.

The retail archetype draws the mall as plain concrete prisms; this module puts
on the real skin (photos w191124979_1/2/5): blue-green curtain glass over the
two tall parts, the barrel-vault glass entrance on the south-west facade, the
vertical stripe cladding on the low wings, and the plaza in front of it
(planter rows, benches, parking, shelter, lamps).
"""
import math
import shapely
from ks import Wall, D, ground, rng
from ks import roads as R

CELL = "c47_-2"
BX = D.cells[CELL]["bounds"]

# ---- colours (photo w191124979_2: green-blue glass, grey metal, red/white fins)
GLASS = "#4d7a86"
SPAND = "#2b474f"
MULL = "#39424a"
GREY = "#8d9194"
CONC = "#a9a79e"
MAROON = "#8c2430"

MALL = "w191124979"
TALL = ("w339118780", "w191149025")           # 16 and 13 floors, curtain glass
WINGS = ("w191149478", "w191149026", "w191149027", "w191149028")
# stripe fins per wing, west -> east (photo 2: white/red left, orange/red/yellow right)
FINS_W = ["#d9d6cd", MAROON, "#47474a"]
FINS_WARM = ["#b4502a", MAROON, "#b08a2e", "#807c76"]
SW = (-0.7071, -0.7071)                        # outward direction of the plaza facade


def _mall():
    for b in D.buildings:
        if b.id == MALL:
            return b
    return None


def _walls(ring, z0, z1):
    return [Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1) for i in range(len(ring))]


def _part(b, pid):
    for p in b.parts or []:
        if p["id"] == pid:
            return p
    return None


# ------------------------------------------------- clear of lanes and buildings
_SH = {}


def _zone():
    if not _SH:
        near = shapely.box(*D.cells[CELL]["bounds"]).buffer(30)
        _SH["hs"] = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)])
        _SH["lane"] = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                                         for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)])
    return _SH


def _free(x, y):
    """A point clear of traffic lanes and of any building volume (the checker's own unions)."""
    z = _zone()
    p = shapely.Point(x, y)
    return not z["hs"].contains(p) and not z["lane"].contains(p)


def _boxfree(cx, cy, ang, hx, hy):
    """Rotated rectangle fully clear: centre and all four corners."""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    if not _free(cx, cy):
        return False
    return all(_free(cx + u * c - v * s, cy + u * s + v * c) for u, v in ((hx, hy), (hx, -hy), (-hx, hy), (-hx, -hy)))


def _inbox(x, y, m=1.0):
    return BX[0] + m <= x <= BX[2] - m and BX[1] + m <= y <= BX[3] - m


# ---------------------------------------------------------------- curtain skin
def _curtain(m, ring, z0, z1, levels, lod):
    """Glass over the tower parts. The bottom 3.3 m stay bare: the checker (and the
    podium in front) owns the ground band, and the part walls below the podium
    roof are hidden inside the base volume anyway."""
    fh = (z1 - z0) / levels
    for w in _walls(ring, z0, z1):
        if w.L < 1.2:
            continue
        v0 = max(0.0, max(ground(w.p[0], w.p[1]), ground(w.q[0], w.q[1])) + 3.3 - z0)
        nb = int(((z1 - z0) - v0) / fh)
        if lod == 0:
            for i in range(nb):
                v = v0 + i * fh
                m.panel("glass_curtain", w, 0, v + .95, w.L, fh - .95, .06, GLASS)
                m.panel("concrete_panel", w, 0, v, w.L, .95, .06, SPAND)
            u = .8
            while u < w.L - .3:
                m.panel("metal_dark", w, u, v0, .1, (z1 - z0) - v0, .09, MULL)
                u += 1.6
        else:                                             # lod 1: one glass strip per floor
            for i in range(nb):
                m.panel("glass_curtain", w, 0, v0 + i * fh, w.L, fh, .06, GLASS)


# ------------------------------------------------- barrel-vault glass entrance
def _arch(m, p, q, lod):
    """Glass barrel vault standing in front of the mall's south-west facade."""
    d = (q[0] - p[0], q[1] - p[1]); L = math.hypot(*d); u_d = (d[0] / L, d[1] / L)
    n = (u_d[1], -u_d[0])                                 # outward (SW)
    Rr, spring, u0, span = 12.5, 5.0, L / 2, 34.0
    zb = ground(p[0] + u_d[0] * u0, p[1] + u_d[1] * u0) + .13
    at = lambda uu, nn, zz: (p[0] + u_d[0] * uu + n[0] * nn, p[1] + u_d[1] * uu + n[1] * nn, zb + zz)
    at2 = lambda uu, nn: (p[0] + u_d[0] * uu + n[0] * nn, p[1] + u_d[1] * uu + n[1] * nn)

    def arc_z(uu):                                        # top of the glass wall
        t = Rr * Rr - (uu - u0) ** 2
        return spring + math.sqrt(t) if t > 0 else spring

    if lod == 0:                                          # glass wall in columns
        uu = u0 - Rr + .85
        while uu < u0 + Rr - .5:
            m.tri("glass_curtain", [at(uu, .06, .1), at(uu + 1.7, .06, .1), at(uu + 1.7, .06, arc_z(uu + 1.7))], None, GLASS)
            m.tri("glass_curtain", [at(uu, .06, .1), at(uu + 1.7, .06, arc_z(uu + 1.7)), at(uu, .06, arc_z(uu))], None, GLASS)
            uu += 1.7
        # horizontal transoms, clipped to the arc
        for zz in (3.0, 6.0, 9.0, 12.0, 15.0):
            hw = math.sqrt(max(0.0, Rr * Rr - (zz - spring) ** 2))
            if hw < 1:
                continue
            w = Wall(at2(u0 - hw, .07), at2(u0 + hw, .07), zb + zz - .06, zb + zz + .06)
            m.panel("metal_dark", w, 0, 0, w.L, .12, 0, MULL)
        # vertical mullions on the glass wall
        uu = u0 - Rr + .85
        while uu < u0 + Rr - .5:
            w = Wall(at2(uu, .05), at2(uu + .09, .09), zb, zb + arc_z(uu))
            m.panel("metal_dark", w, 0, 0, .09, w.H, 0, MULL)
            uu += 1.7
    else:                                                  # lod 1: flat glass band
        w = Wall(at2(u0 - Rr, .06), at2(u0 + Rr, .06), zb, zb + spring + Rr * .8)
        m.panel("glass_curtain", w, 0, 0, w.L, w.H, 0, GLASS)
    if lod < 2:                                            # grey barrel roof over the glass
        us = u0 - span / 2
        seg = span / 4
        for i in range(18):
            a0, a1 = math.pi * i / 18, math.pi * (i + 1) / 18
            r0, r1 = Rr + .6, Rr + .6
            q00 = at(us, r0 * math.cos(a0), spring + r0 * math.sin(a0))
            q01 = at(us, r0 * math.cos(a1), spring + r0 * math.sin(a1))
            q11 = at(us + seg, r0 * math.cos(a1), spring + r0 * math.sin(a1))
            q10 = at(us + seg, r0 * math.cos(a0), spring + r0 * math.sin(a0))
            m.quad("metal", q00, q01, q11, q10, GREY)
        # end fasciae: the arc band seen from the side
        for uu, flip in ((us, 0), (us + span, 1)):
            pts = [at(uu, (Rr + .6) * math.cos(a), spring + (Rr + .6) * math.sin(a)) for a in [math.pi * i / 18 for i in range(19)]]
            for i in range(18):
                m.tri("metal_dark", [pts[0], pts[i + 1], pts[i]] if flip else [pts[0], pts[i], pts[i + 1]], None, GREY)


# ------------------------------------------------------- vertical stripe fins
def _stripes(m, part, z0, cols, lod):
    """Vertical colour fins on the plaza-facing wings, photo 2: 4 m to 17 m."""
    if lod == 0:
        for w in _walls(part["ring"], z0, z0 + 24):
            if w.L < 2 or w.n[0] * SW[0] + w.n[1] * SW[1] < .5:
                continue
            v0 = max(ground(w.p[0], w.p[1]), ground(w.q[0], w.q[1])) + 3.35 - z0
            u, k = .3, 0
            while u < w.L - .8:
                fx, fy, _ = w.at(u + .275, v0 + 6.6, .07)
                if _inbox(fx, fy):                      # the cell ends mid-wing
                    m.panel("clinker" if k % 3 else "concrete_panel", w, u, v0, .55, 13.0, .07, cols[k % len(cols)])
                u += 1.05
                k += 1


# ------------------------------------------------------------------- the plaza
def _plaza(m, cell, lod):
    b = _mall()
    if not b:
        return
    ring = b.ring
    p, q = ring[13], ring[14]
    d = (q[0] - p[0], q[1] - p[1]); L = math.hypot(*d); u_d = (d[0] / L, d[1] / L); n = (u_d[1], -u_d[0])
    ang = math.degrees(math.atan2(u_d[1], u_d[0]))
    r = rng(cell, "plaza")
    if lod == 0:
        # paved plaza: light concrete setts between the facade and the parking
        cw = 4.0
        uu = 2.0
        while uu < 62.0:
            nn = 1.0
            while nn < 27.0:
                q = [(uu, nn), (uu + cw, nn), (uu + cw, nn + cw), (uu, nn + cw)]
                pts = [(p[0] + u_d[0] * a + n[0] * bb, p[1] + u_d[1] * a + n[1] * bb) for a, bb in q]
                cx, cy = (pts[0][0] + pts[2][0]) / 2, (pts[0][1] + pts[2][1]) / 2
                if not R.in_lane(cx, cy, -.05) and _inbox(cx, cy, .5):
                    m.quad("concrete", *[(x, y, ground(x, y) + .05) for x, y in pts], "#b9b6ac")
                nn += cw
            uu += cw
        for i in range(8):                                 # planter row next to the facade
            uu = 9 + i * 6.5
            x, y = p[0] + u_d[0] * uu + n[0] * 13, p[1] + u_d[1] * uu + n[1] * 13
            if _boxfree(x, y, ang, .8, .8):
                m.box("concrete", (x, y, ground(x, y) + .27), (1.6, 1.6, .55), ang, "#a09d93")
        for i in range(6):                                 # second row, bigger trees
            uu = 14 + i * 9.0
            x, y = p[0] + u_d[0] * uu + n[0] * 21, p[1] + u_d[1] * uu + n[1] * 21
            if _boxfree(x, y, ang, 1.0, 1.0):
                m.box("concrete", (x, y, ground(x, y) + .22), (2.0, 2.0, .45), ang, "#a09d93")


def build(cell, m, lod):
    if lod >= 2:
        return
    b = _mall()
    if not b:
        return
    z0 = b.z0
    for pid in TALL:                                       # curtain glass over the tall parts
        p = _part(b, pid)
        if p:
            _curtain(m, p["ring"], z0, b.zg + (p.get("min_height") or 0) + p["height"],
                     int(p["levels"] or 10), lod)
    for pid in WINGS:                                      # stripe fins on the low wings
        p = _part(b, pid)
        if p:
            _stripes(m, p, z0, FINS_W if pid in ("w191149478", "w191149026") else FINS_WARM, lod)
    _arch(m, b.ring[13], b.ring[14], lod)
    _plaza(m, cell, lod)


def place(cell):
    """Plaza life: trees in planters, benches, bins, bikes, shelter, lamps, cars."""
    b = _mall()
    if not b:
        return
    ring = b.ring
    p, q = ring[13], ring[14]
    d = (q[0] - p[0], q[1] - p[1]); L = math.hypot(*d); u_d = (d[0] / L, d[1] / L); n = (u_d[1], -u_d[0])
    ang = math.degrees(math.atan2(u_d[1], u_d[0]))
    r = rng(cell, "plaza")

    def put(kind, x, y, dz=.13, rot=0.0, sc=1.0):
        if _free(x, y):
            yield kind, x, y, ground(x, y) + dz, rot, sc

    for i in range(8):                                     # small trees in the first planter row
        uu = 9 + i * 6.5
        x, y = p[0] + u_d[0] * uu + n[0] * 13, p[1] + u_d[1] * uu + n[1] * 13
        yield from put("trees/plane", x, y, .5, ang + r.uniform(-20, 20), .8)
    for i in range(6):                                     # bigger trees in the second row
        uu = 14 + i * 9.0
        x, y = p[0] + u_d[0] * uu + n[0] * 21, p[1] + u_d[1] * uu + n[1] * 21
        yield from put("trees/lime", x, y, .4, ang + r.uniform(-20, 20), 1.0)
    for i in range(6):                                     # benches facing the mall
        uu = 12 + i * 7.5
        x, y = p[0] + u_d[0] * uu + n[0] * 17, p[1] + u_d[1] * uu + n[1] * 17
        yield from put("furniture/bench_iron", x, y, .13, ang + 90, 1.0)
    for i in range(4):                                     # bins next to the benches
        uu = 16 + i * 11.0
        x, y = p[0] + u_d[0] * uu + n[0] * 16, p[1] + u_d[1] * uu + n[1] * 16
        yield from put("furniture/bin_steel", x, y, .13, ang, 1.0)
    for uu, nn in ((30, 26), (52, 26), (20, 33), (44, 40)):  # parking rows
        for k in range(9):
            x, y = p[0] + u_d[0] * uu + n[0] * nn + u_d[0] * (k * 3.1 - 12), p[1] + u_d[1] * uu + n[1] * nn + u_d[1] * (k * 3.1 - 12)
            if not _free(x, y):
                continue
            yield "vehicles/" + r.choice(["hatch", "saloon", "wagon", "taxi", "compact", "hatch5"]), \
                x, y, ground(x, y), ang + (90 if k % 2 else -90), 1.0
    for pts, kind in (((7661.9, -1872.3), "furniture/bike_rack"), ((7727.6, -1936.2), "furniture/bike_rack"),
                      ((7793.5, -1868.6), "furniture/bike_rack"), ((7630.4, -1943.1), "furniture/container_green"),
                      ((7625.3, -1938.0), "furniture/container_green")):
        x, y = pts
        yield from put(kind, x, y, .13, r.uniform(0, 180), 1.0)
    for x, y, s in ((7648.0, -1998.8, 1.1), (7605.8, -1822.9, 1.1), (7618.5, -1834.9, 1.0),
                    (7655.5, -1977.0, 1.0), (7786.9, -1976.9, 1.0), (7777.3, -1987.1, 1.0)):
        yield from put("trees/ash", x, y, .06, r.uniform(0, 360), s)
    for uu, nn in ((8, 24), (34, 24), (58, 24), (26, 34), (50, 34)):   # plaza lamps
        x, y = p[0] + u_d[0] * uu + n[0] * nn, p[1] + u_d[1] * uu + n[1] * nn
        yield from put("lights/lamp_steel2", x, y, .13, ang, 1.0)
    sx, sy = p[0] + u_d[0] * 4 + n[0] * 16, p[1] + u_d[1] * 4 + n[1] * 16
    yield from put("furniture/shelter", sx, sy, .13, ang + 90, 1.0)