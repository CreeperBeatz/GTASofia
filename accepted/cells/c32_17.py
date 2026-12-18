"""c32_17 - Centre, Oborishte Southeast (Sofia).

What this cell really is, from the photos and the map:
  * two Nikola Lazarov villas (w301560799 salmon 1945, w301688771 cream 1911) stand
    back-to-back across Oborishte where it meets bul. Evlogi i Hristo Georgievi.
    Both have octagonal corner turrets with tall dark spires (see photos
    w301560799_1.jpg / w301688771_1.jpg). The archetypes draw plain hipped roofs,
    so the turrets are added here: plaster drum wrapping the corner, dark collar,
    steep octagonal cone and a thin spike.
  * the blocks between Oborishte / Roncalli / Gerlovo have worn dirt desire-lines
    across the yards where people actually walk; the yard is mapped, the paths are not.
  * the garage row at Vurbitsa/Evlogi corner works off a gravel apron.
  * benches along the Evlogi pavement, the Oborishte pavement and the canal
    (Perlovtska) promenade on the east bank; a postbox at the villa corner and
    bike racks at the theatre.

Standalone: no imports from other gen/cells or gen/landmarks files.
"""
import math
import shapely
from ks import D, ground, rng, surfaces

CELL = "c32_17"

WALL_SALMON = "#e6bfa6"   # w301560799, as in the override
WALL_CREAM = "#e9dfc2"    # w301688771
ROOF_DARK = "#4a3f38"     # both villas' turret cones


def _turret(m, x, y, b, wall, r=1.75):
    """Octagonal corner turret: drum from below ground to just over the eaves,
    then a dark collar, a steep cone and a spike. Flat shading (smooth=False)."""
    z1 = b.z1
    m.revolve("plaster", [(r, b.z0), (r, z1 + 0.7)], (x, y, 0), sides=8,
              color=wall, smooth=False)
    m.revolve("roof_tile", [(r + 0.3, z1 + 0.7), (r + 0.3, z1 + 1.0),
                            (0.55, z1 + 1.3), (0.10, z1 + 4.8), (0.03, z1 + 5.8)],
              (x, y, 0), sides=8, color=ROOF_DARK, smooth=False)


def build(cell, m, lod):
    if cell != CELL:
        return
    # ---- corner turrets of the cream villa (kept at lod 1: cheap silhouette).
    # The salmon villa w301560799 has its own landmark module with full corner
    # towers, so no turrets are added here for it.
    v2 = D.by_id["w301688771"]          # SW + NE corners flank its corner entrance
    _turret(m, *v2.ring[0], v2, WALL_CREAM)
    _turret(m, *v2.ring[7], v2, WALL_CREAM)

    if lod > 0:
        return

    # ---- worn desire-lines across the mapped yards (dirt, a little above the yard)
    S = surfaces(cell)
    ground_ok = shapely.union_all([S[k] for k in ("yard", "pavement", "path_paved")
                                   if k in S and not S[k].is_empty])
    paths = [
        # alley between the Oborishte row and the Roncalli row
        [(4620, 1908), (4632, 1908), (4648, 1906), (4662, 1904)],
        # connector north into the Roncalli yard
        [(4632, 1908), (4633, 1925), (4634, 1940)],
        # Gerlovo row -> Oborishte, two connectors
        [(4650, 1836), (4652, 1850), (4654, 1862)],
        [(4676, 1836), (4676, 1852), (4676, 1866)],
        # theatre forecourt link
        [(4700, 1946), (4700, 1958)],
    ]
    for pts in paths:
        g = shapely.LineString(pts).buffer(0.9, cap_style=2).intersection(ground_ok)
        if g.is_empty:
            continue
        m.drape("soil", g, dz=0.15, step=2.0)

    # ---- gravel apron in front of the garage row at the Vurbitsa corner
    apron = shapely.box(4643, 1978, 4648, 1989).intersection(
        shapely.union_all([S["yard"], S["pavement"]]))
    if not apron.is_empty:
        m.drape("gravel", apron, dz=0.05, step=2.0)


def place(cell):
    """Benches, bike racks, postbox. All on pavement/grass, none in a traffic lane."""
    if cell != CELL:
        return
    bench = [  # (x, y, rot) - rot 0 faces +x (east)
        (4700, 1852, 0), (4700, 1864, 0),          # Evlogi west pavement
        (4708, 1926, 0), (4708, 1932, 0),          # Evlogi, north of Oborishte
        (4638, 1862, 270), (4656, 1859, 270), (4674, 1856, 270),  # Oborishte south pavement
        (4770, 1889, 180), (4773, 1910, 180), (4776, 1928, 180),  # canal promenade, facing the water
        (4678, 1930, 90),                          # Roncalli pavement
        (4697, 1949, 180),                         # theatre forecourt
    ]
    for x, y, rot in bench:
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.13, rot, 1.0
    for x, y in ((4699, 1950), (4701, 1951)):
        yield "furniture/bike_rack", x, y, ground(x, y) + 0.13, 0, 1.0
    yield "furniture/postbox", 4702, 1852, ground(4702, 1852) + 0.13, 0, 1.0