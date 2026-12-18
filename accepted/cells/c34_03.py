"""c34_03 - streets and courtyards, the middle belt (Жетварка / Елемаг / бл. 303-304).

What the map does not carry and the street eye expects here:

  * a guard booth and a barrier arm at the entrance of the big parking lot
    (w360142847, parking_entrance 5180.9,-850),
  * worn gravel footpaths: through the yard between бл. 303, бл. 304, the
    mural house and the playground, and along the warehouse service roads,
    with a bench and a bin where the path bends.

(The blue roofs on бул. Драган Цанков are the metro cut covers in the median,
not bus shelters - nothing waits under them.)

Lod 1 keeps only the instanced props and drops everything drawn by hand.
"""
from shapely.geometry import LineString, Point

from ks import D, cell_box, ground
from ks import roads as R

GRAV_DZ = .07          # worn gravel above the terrain yard patches
PAVE_DZ = .13          # pavement / median top


def _track(pts, w):
    return LineString(pts).buffer(w, cap_style=2, join_style=2)


def _clipped(m, cell, g, mat, dz, tint=None, step=4.):
    g = g.intersection(cell_box(cell))
    if g.is_empty or g.area < 3: return
    m.drape(mat, g, dz, step, tint)


def build(cell, m, lod):
    if not lod:
        # ---- worn footpaths through the yard of бл. 303 / 304 / the mural house
        _clipped(m, cell, _track([(5079.5, -841.0), (5076.4, -835.6), (5066., -830.), (5058.4, -828.1)], 1.1),
                 "gravel", GRAV_DZ, "#d0cdc6", 3.)
        _clipped(m, cell, _track([(5070., -838.2), (5072.5, -843.5)], .7), "soil", GRAV_DZ + .01, "#aeb9c4", 3.)

        # ---- wear along the warehouse service roads
        _clipped(m, cell, _track([(5092, -962.), (5100, -960.), (5108, -962.)], 2.0),
                 "gravel", GRAV_DZ, "#cfccc6", 3.)
        _clipped(m, cell, _track([(5132, -942.), (5140, -940.), (5148, -942.)], 1.8),
                 "gravel", GRAV_DZ, "#c9c6c0", 3.)

        # ---- guard booth + barrier at the parking entrance: the drive
        #      (w550702224) runs between two footways, so the booth stands on
        #      the grass island SE of the footway end (5183.1,-851.9), facing
        #      the oncoming drive; the arm crosses it perpendicular
        bx, by = 5182.8, -853.3
        bz = ground(bx, by)
        if not R.in_lane(bx, by, .2):
            rot = 111.6                                   # booth faces the drive
            m.box("plaster", (bx, by, bz + 1.25), (1.7, 1.7, 2.5), rot=rot, color="#c4c0b4")
            m.box("roof_metal", (bx, by, bz + 2.56), (2.0, 2.0, .12), rot=rot, color="#8a877e")
            # glazing on the drive (NW) face, 3 cm clear of the wall
            m.tri("glass_shop",
                  [(5183.04, -852.26, bz + .5), (5181.92, -852.70, bz + .5), (5181.92, -852.70, bz + 2.1),
                   (5183.04, -852.26, bz + .5), (5181.92, -852.70, bz + 2.1), (5183.04, -852.26, bz + 2.1)],
                  None, "#9fb4bc")
            # barrier arm, RAISED (the normal state of an unattended entry):
            # it stands vertical on a post at the booth's SW corner - a lowered
            # arm would put geometry over the drive, which nothing may do
            px, py = 5181.7, -853.9
            m.box("metal_dark", (px, py, bz + .45), (.22, .22, .9))
            for z0, h, col in ((.95, 1.2, "#e8e6e0"), (2.15, 1.2, "#b04a42"), (3.35, .4, "#e8e6e0")):
                m.box("metal", (px, py, bz + z0 + h / 2), (.11, .11, h), color=col)



def _clear(cell, x, y, pad):
    """True where a prop may stand: out of the traffic lanes and clear of every
    building footprint (the checker counts the canopy roofs as buildings)."""
    if R.in_lane(x, y, .3): return False
    for b in D.buildings:
        g = b.poly()
        if g.distance(Point(x, y)) < pad: return False
    return True


def place(cell):
    # two benches and a bin on the worn path through the бл. 303 / 304 yard,
    # only where nothing mapped (building, lane) already stands
    got = 0
    for x, y, rot in ((5070.0, -838.2, 118.), (5065.0, -826.0, 22.), (5073.0, -842.0, 60.)):
        if got >= 2: break
        if not _clear(cell, x, y, 1.2): continue
        z = ground(x, y) + GRAV_DZ
        yield "furniture/bench", x, y, z, rot, 1.0
        if got == 0:
            yield "furniture/bin_steel", x + .8, y + .8, z, 0., 1.0
        got += 1