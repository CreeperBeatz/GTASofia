"""c11_26 (bul. Сливница 173-175): worn dirt paths between the slabs, through the
building passage, up to bl.174 and out to the football pitches; stone bollards
flanking the passage; a bench and an info board by the passage mouth.
The slab courtyards here are trodden earth, not paving - the paths are the detail.
"""
import math
import shapely
from ks import Mesh, Wall, Opening, D, ground, rng, surfaces

CELL = "c11_26"
PATH_DZ = 0.10          # above the grass drape (0.06), below the 0.2 m lane test
PATH_W = 2.4


def _avoid(cell):
    """Surfaces already laid higher than a worn path - do not draw soil over them."""
    S = surfaces(cell)
    keep = ("carriageway", "pavement", "path_paved", "path_unpaved", "parking",
            "pitch", "playground", "water", "tram_bed", "steps", "cycleway", "building")
    gs = [S[k] for k in keep if k in S and S[k] is not None and not S[k].is_empty]
    return shapely.union_all(gs) if gs else shapely.Point(1e9, 1e9)


def _worn(m, pts, w, r, avoid, mat="soil", color=None):
    """A trodden-earth path: organic edges, 10 cm above the terrain."""
    q = []
    for i, p in enumerate(pts):
        if 0 < i < len(pts) - 1:
            q.append((p[0] + r.uniform(-.7, .7), p[1] + r.uniform(-.7, .7)))
        else:
            q.append(tuple(p))
    g = shapely.LineString(q).buffer(w / 2, cap_style=1, join_style=2).difference(avoid)
    if g.is_empty:
        return
    m.drape(mat, g, PATH_DZ, step=2, color=color)


def _gravel_patch(m, x, y, rad, r, avoid, color=None):
    g = shapely.Point(x, y).buffer(rad, resolution=10).difference(avoid)
    if not g.is_empty:
        m.drape("gravel", g, PATH_DZ, step=2, color=color)


def build(cell, m, lod):
    if lod:
        return                                        # far away the dirt paths vanish
    r = rng(CELL, "paths")
    avoid = _avoid(cell)

    # the passage through bl.173 (447,3628)->(467,3658) and the court around it
    _worn(m, [(446, 3627), (452, 3636), (459, 3647), (466, 3657)], PATH_W + .3, r, avoid)
    _gravel_patch(m, 447, 3628, 2.6, r, avoid)       # churned mouths of the passage
    _gravel_patch(m, 467, 3658, 2.6, r, avoid)
    # court path east along bl.173 to the bl.175 entrances
    _worn(m, [(466, 3657), (482, 3650), (500, 3644), (520, 3650), (540, 3656), (557, 3662)], PATH_W, r, avoid)
    # west arm to the bl.173 corner entrances
    _worn(m, [(446, 3627), (436, 3636), (427, 3642)], 2.2, r, avoid)
    _worn(m, [(427, 3642), (417, 3655), (408, 3666)], 2.2, r, avoid)
    # north through the court, up to the bl.174 front door line
    _worn(m, [(459, 3647), (462, 3662), (466, 3678), (470, 3694), (476, 3708)], 2.2, r, avoid)
    # bl.174 service path along its north-west face (all 9 entrances)
    _worn(m, [(538, 3673), (510, 3692), (482, 3711), (455, 3729), (430, 3746), (420, 3753)], PATH_W + .2, r, avoid)
    # link court to the bl.174 path
    _worn(m, [(540, 3656), (539, 3665), (538, 3673)], 2.2, r, avoid)
    # out east past bl.175 towards the pitches and the recycling points
    _worn(m, [(557, 3662), (572, 3678), (582, 3698), (586, 3720)], 2.2, r, avoid)


def place(cell):
    g = lambda x, y: float(ground(x, y)) + 0.02
    yield "furniture/bench", 457.0, 3647.0, g(457, 3647), 215.0, 1.0        # by the passage mouth
    yield "furniture/bench_iron", 472.0, 3643.0, g(472, 3643), 200.0, 1.0
    yield "furniture/info_board", 461.0, 3652.0, g(461, 3652), 210.0, 1.0
    # stone bollards flanking the south mouth of the passage
    yield "furniture/bollard_stone", 448.7, 3626.9, g(448.7, 3626.9), 0.0, 1.0
    yield "furniture/bollard_stone", 445.3, 3629.1, g(445.3, 3629.1), 0.0, 1.0