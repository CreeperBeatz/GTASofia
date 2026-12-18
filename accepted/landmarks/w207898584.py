"""Сграда на „Цариградско шосе“ № 99 (Mladost 1): a 10-storey office block, 35.9 m, 1980s.
Rotated-rectangle plan ~45 x 38 m. Light-beige panel facade with a ribbon window per floor and
concrete slab bands, clinker base with glass shopfront, glazed entrance vestibule with a canopy
on the boulevard side, flat roof with parapet and stair house.
"""
import math
from ks import Wall

WALL = "#cfc8b8"          # beige panel
BAND = "#b6afa0"          # slab / spandrel band
GLASS = "#5d6c78"
FRAME = "#8f8b83"
BASE = "#8d8272"          # clinker base
CONC = "#b5b0a7"
ROOF = "#7c7b77"          # dark bitumen deck, reads grey from above


def build(b, m, lod, r, P):
    ring = b.ring
    z0, zg, z1 = b.z0, b.zg, b.z1
    levels = max(1, int(b.levels or 10))
    if lod == 2:
        m.prism("flat", ring, z0, z1, color=WALL)
        return
    gh = min(4.3, max(3.0, (z1 - zg) / levels * 1.25))
    uh = (z1 - zg - gh) / (levels - 1)
    for i in range(len(ring)):
        w = Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1)
        if w.L < .3:
            continue
        vg = zg - z0
        m.wall("concrete_panel", w, color=WALL)
        if lod == 0:
            # clinker base with glazing and piers
            m.panel("clinker", w, 0, 0, w.L, vg + gh - .0, .04, BASE)
            nb = max(2, round(w.L / 3.2))
            for k in range(nb):
                u = (k + .5) * w.L / nb
                m.panel("glass", w, u - 1.25, vg + .35, 2.5, gh - 1.2, .07, GLASS)
                m.panel("metal", w, u - .05, vg + .35, .1, gh - 1.2, .09, FRAME)
            m.panel("concrete", w, 0, vg + gh - .3, w.L, .3, .07, "#b3afa6")
        else:
            m.panel("flat", w, 0, 0, w.L, vg + gh, .02, BASE)
        # upper floors: ribbon window per floor
        for f in range(1, levels):
            zf = vg + gh + (f - 1) * uh
            vh = min(1.7, uh * .55)
            m.panel("glass", w, .35, zf + .8, w.L - .7, vh, .03, GLASS)
            if lod == 0:
                nd = max(1, int((w.L - .7) / 1.6))
                for k in range(nd + 1):
                    u = .35 + k * (w.L - .7) / nd
                    m.panel("concrete", w, u - .06, zf + .74, .12, vh + .12, .05, "#b3afa6")
                m.panel("concrete", w, 0, zf + uh - .28, w.L, .28, .05, "#c2bcae")   # slab band
        # cornice / top band
        m.panel("concrete", w, 0, (z1 - z0) - .5, w.L, .5, .06, "#c2bcae")
    # entrance vestibule on the boulevard edge (1), facing SW
    w = Wall(ring[1], ring[2], z0, z1)
    vg = zg - z0
    u = w.L * .5
    wide, hh, p = 5.0, 3.1, 1.4
    m.panel("glass", w, u - wide / 2, vg, wide, hh, p, "#5c6a75")
    for s in (-1, 1):
        a, bq = w.at(u + s * wide / 2, vg, 0), w.at(u + s * wide / 2, vg + hh, 0)
        c, d = w.at(u + s * wide / 2, vg + hh, p), w.at(u + s * wide / 2, vg, p)
        m.quad("glass", a, bq, c, d, color="#5c6a75")
    m.block("concrete", w, u - wide / 2 - .8, vg + hh + .05, wide + 1.6, .14, 0, p + .2, "#8a8781")   # canopy
    if lod == 0:
        for s in (-1, 1):
            m.tube("metal", [w.at(u + s * (wide / 2 - .1), vg, p - .1), w.at(u + s * (wide / 2 - .1), vg + hh, p - .1)], .07, color=FRAME)
        m.block("concrete", w, u - wide / 2 - .4, vg - .13, wide + .8, .13, 0, p + .3, "#aaa69d")  # landing
    # roof: deck, parapet, stair house, vents
    m.polygon("roof_bitumen", ring, z1, color=ROOF)
    if lod == 0:
        for i in range(len(ring)):
            w2 = Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1)
            if w2.L < .3:
                continue
            m.sweep("concrete", [(-.18, 0.), (-.18, .55)], [w2.p, w2.q], z1, color="#c2bcae")
        import shapely
        from shapely.geometry import Polygon
        g = Polygon(ring).buffer(-3.0)
        if not g.is_empty and g.area > 6:
            rp = g.representative_point()
            cx, cy = float(rp.x), float(rp.y)
            m.box("concrete", (cx, cy, z1 + 1.5), (6.0, 4.0, 3.0), 33, "#b9b4a9")
            m.box("metal_dark", (cx, cy, z1 + 3.06), (6.2, 4.2, .12), 33, "#7e8489")
            for k, (du, dv) in enumerate(((-5.2, -1.6), (-5.6, -4.2))):    # AC plant by the stair house
                ax = cx + du * math.cos(math.radians(33)) - dv * math.sin(math.radians(33))
                ay = cy + du * math.sin(math.radians(33)) + dv * math.cos(math.radians(33))
                m.box("metal", (ax, ay, z1 + .55), (2.2, 1.6, 1.1), 33, "#9aa0a4")
                m.box("metal_dark", (ax, ay, z1 + 1.13), (2.3, 1.7, .08), 33, "#7e8489")
    return