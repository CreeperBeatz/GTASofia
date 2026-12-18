"""c18_-2: the park along the promenade (west of the quarter).

The map gives the promenade, the benches, two shelters and a memorial to the
historian Simeon Radev. What the generic modules leave empty is read into the
place: a worn gravel apron and flower beds at the memorial, desire lines people
actually cut between the promenade and the benches, a few extra benches and
bins under the trees.
"""
import math
import shapely
from shapely.geometry import Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

MEM = (1873.7, -1888.0)          # memorial "Симеон Радев" from D.points
PLAZA_R = 3.4                    # paved apron around it
PAVE_DZ = 0.13                   # same top as the promenade slabs
BED_R = 1.6                      # flower bed radius
CURB_W = 0.12


def _sf_union(cell, keys, pad=0.0):
    sf = surfaces(cell)
    us = []
    for k in keys:
        q = sf.get(k)
        if q is not None and not q.is_empty:
            us.append(q)
    if not us:
        return None
    u = unary_union(us)
    return u.buffer(pad) if pad else u


def _free(cell, g, pad=0.15):
    """g minus everything already paved, built or driven on, and minus the cell box."""
    keep = _sf_union(cell, ("path_paved", "path_unpaved", "pavement", "carriageway",
                            "building", "parking", "water", "cycleway", "steps"), pad)
    g = g.intersection(cell_box(cell))
    if keep is not None:
        g = g.difference(keep)
    return g


def _disc(cx, cy, r, n=18):
    return Point(cx, cy).buffer(r, n)


def build(cell, m, lod):
    r = rng(cell, "c18_-2")
    # ---- memorial apron: worn slabs around the statue, cut out of the promenade
    plaza = _free(cell, _disc(MEM[0], MEM[1], PLAZA_R, 22))
    if plaza is not None and not plaza.is_empty and plaza.area > 4:
        m.drape("paving_slab", plaza, PAVE_DZ, 2.0, "#c9c3b6")
    # ---- flower beds ringing the memorial on the two open sides
    for a0 in (200, 320):
        a = math.radians(a0)
        bx, by = MEM[0] + 2.6 * math.cos(a), MEM[1] + 2.6 * math.sin(a)
        bed = _free(cell, _disc(bx, by, BED_R, 14), pad=0.1)
        if bed is None or bed.is_empty:
            continue
        parts = [bed] if bed.geom_type == "Polygon" else \
            [q for q in getattr(bed, "geoms", []) if q.geom_type == "Polygon"]
        for outer in parts:
            if outer.area < 2.5:
                continue
            zs = [ground(*p) for p in outer.exterior.coords]
            z0, z1 = min(zs) - 0.05, max(zs) + 0.22
            inner = outer.buffer(-CURB_W)
            if inner.is_empty or inner.geom_type != "Polygon":
                continue
            outer_ring = [tuple(p)[:2] for p in outer.exterior.coords][:-1]
            inner_ring = [tuple(p)[:2] for p in inner.exterior.coords][:-1]
            m.prism("kerb", outer_ring, z0, z1, holes=[inner_ring], top=True, color="#b0aca2")
            m.drape("soil", inner, max(zs) + 0.10, 2.0, "#6d5a44")
            if lod == 0:
                for k in range(5):                          # little bushes in the bed
                    aa = r.uniform(0, 2 * math.pi); rr = r.uniform(0.1, BED_R - 0.5)
                    sx, sy = bx + rr * math.cos(aa), by + rr * math.sin(aa)
                    sz = float(ground(sx, sy))
                    h = r.uniform(0.45, 0.7)
                    m.quad("hedge", (sx - .3, sy, sz + .08), (sx + .3, sy, sz + .08),
                           (sx + .3, sy, sz + h), (sx - .3, sy, sz + h),
                           color=r.choice(["#4d6b3a", "#57744a", "#465f36"]))
                    m.quad("hedge", (sx, sy - .3, sz + .08), (sx, sy + .3, sz + .08),
                           (sx, sy + .3, sz + h), (sx, sy - .3, sz + h),
                           color=r.choice(["#4d6b3a", "#57744a"]))
    # ---- desire lines: worn dirt from the promenade to the bench rows
    for (x0, y0), (x1, y1), w in (((1900, -1871), (1908, -1858), 1.2),
                                  ((1930, -1868), (1934, -1852), 1.0),
                                  ((1965, -1867), (1968, -1850), 1.0)):
        line = shapely.geometry.LineString([(x0, y0), (x1, y1)]).buffer(w / 2, 8)
        worn = _free(cell, line, pad=0.05)
        if worn is not None and not worn.is_empty and worn.area > 2:
            m.drape("soil", worn, 0.03, 2.0, "#8a7a63")


def place(cell):
    r = rng(cell, "c18_-2p")
    # extra benches under the trees, a bit off the ones the map already lists
    for x, y, rot in ((1898, -1872, 180), (1913, -1871, 175), (1924, -1869, 185),
                      (1950, -1868, 180), (1982, -1862, 200)):
        if R.in_lane(x, y):
            continue
        yield "furniture/bench", x, y, float(ground(x, y)) + 0.02, rot, 1.0
    for x, y in ((1907, -1868), (1930, -1866), (1962, -1865), (1986, -1861)):
        if R.in_lane(x, y):
            continue
        yield "furniture/bin_steel", x, y, float(ground(x, y)) + 0.02, r.uniform(0, 360), 1.0
