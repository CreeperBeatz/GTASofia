"""c39_21 - Suhata reka NW: the 14-storey tower бл.21 above Ботьо Петков, the seven-storey
twin blocks бл.25/26 with their courtyard (kindergarten w315552938 squeezed between), the
school + two football pitches south of Константин Фотинов, and the parking by Гаврил Кръстевич.

Ground truth here is worn: dirt paths across the yard from every entrance, a sand-box and
clothes-lines in the courtyard, benches and bins along the tower's paved footway.
Standalone file (no imports from other gen/cells files)."""
import math
import numpy as np
import shapely

from ks import Mesh, Wall, ground, rng, surfaces

# ---- named sizes (metres) -------------------------------------------------
PATH_W = 1.7          # worn dirt footpath width
PATH_DZ = 0.09        # yard is draped at 0.06, so worn dirt sits 3 cm above it
SAND_DZ = 0.10        # sand in the box, above yard level and inside the edging
LAWN = 0.06           # grass / yard drape, so props stand on it and not in it
CLOTH_H = 1.85        # clothes-line post height
EDGING_H = 0.25       # timber edging of the sand-box
GRASS = "#8fa878"


def _paths(m):
    """Worn gravel footpaths: from every entrance of бл.21 out to the open ground,
    through the courtyard between бл.26/25, and around the school yard."""
    z = lambda xs, ys: ground(xs, ys) + PATH_DZ
    segs = [
        # бл.21 tower, south face -> paved footway / yard ( entrances on the slab )
        [(6015.5, 2762.5), (6012.0, 2748.0)],
        [(6040.0, 2765.0), (6037.0, 2750.0)],
        [(6067.3, 2781.5), (6066.0, 2794.0)],
        [(6091.4, 2788.0), (6090.0, 2797.0)],
        # a trodden line along the tower's south footway
        [(6008, 2746.5), (6030, 2749), (6055, 2752), (6080, 2754), (6100, 2756)],
        # courtyard between бл.26 and бл.25, kindergarten door to Ботьо Петков
        [(6046, 2696), (6052, 2701), (6058, 2706), (6062, 2716), (6060, 2727)],
        [(6058, 2706), (6066, 2703), (6072, 2698)],
        # school yard: doors to the pitches and the little square by the east corner
        [(6085, 2652), (6085, 2640), (6078, 2634), (6068, 2630), (6060, 2624)],
        [(6120, 2650), (6128, 2642), (6138, 2636), (6148, 2630)],
        [(6085, 2640), (6100, 2644), (6112, 2648)],
        # parking -> tower footway
        [(6142, 2762), (6128, 2759), (6112, 2757)],
    ]
    for s in segs:
        m.ribbon("gravel", s, PATH_W, z)


def _sand_box(m, x0, y0, w, h):
    """Timber-edged sand-box: flat sand inside, 25 cm boards around."""
    ring = [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)]
    z = lambda xs, ys: ground(xs, ys) + SAND_DZ
    m.drape("sand", shapely.box(x0 + .12, y0 + .12, x0 + w - .12, y0 + h - .12), dz=SAND_DZ, step=2.0)
    zb = ground(x0, y0)
    m.prism("wood", ring, zb, zb + EDGING_H, walls=True, top=False)


def _clothesline(m, p, q):
    """Two steel posts with a wire between, in the courtyard."""
    p, q = np.asarray(p), np.asarray(q)
    zp = ground(*p) + .05
    zq = ground(*q) + .05
    for e, zz in ((p, zp), (q, zq)):
        m.tube("metal_dark", [(e[0], e[1], zz), (e[0], e[1], zz + CLOTH_H)], .035, sides=6)
    a = (p[0], p[1], zp + CLOTH_H - .05)
    b = (q[0], q[1], zq + CLOTH_H - .05)
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 - .12)   # slight sag
    m.tube("metal_dark", [a, mid, b], .008, sides=4)


def build(cell, m, lod):
    if lod > 0:
        return                                    # the far view keeps the plain ground
    _paths(m)
    # sand-box + playground in the courtyard between бл.26 / бл.25
    _sand_box(m, 6047.5, 2693.0, 5.5, 3.5)
    for p, q in (((6056, 2709), (6064, 2711.5)), ((6050, 2712), (6058, 2714.5)),
                 ((6062.5, 2700.5), (6069, 2702.5))):
        _clothesline(m, p, q)


def place(cell):
    g = lambda x, y: ground(x, y) + LAWN
    out = [
        # courtyard playground (between бл.26 and бл.25)
        ("furniture/swing", 6059.5, 2712.0, g(6059.5, 2712.0), 200, 1.0),
        ("furniture/slide", 6053.0, 2706.0, g(6053.0, 2706.0), 250, 1.0),
        ("furniture/spring_rider", 6061.5, 2698.5, g(6061.5, 2698.5), 30, 1.0),
        ("furniture/bench_iron", 6047.0, 2705.0, g(6047.0, 2705.0), 75, 1.0),
        ("furniture/bin_steel", 6061.0, 2717.5, g(6061.0, 2717.5), 0, 1.0),
        # tower footway: benches face south over Ботьо Петков
        ("furniture/bench_iron", 6022.0, 2747.5, ground(6022.0, 2747.5) + .06, 270, 1.0),
        ("furniture/bench_iron", 6052.0, 2750.5, ground(6052.0, 2750.5) + .13, 270, 1.0),
        ("furniture/bench_iron", 6082.0, 2753.0, ground(6082.0, 2753.0) + .06, 270, 1.0),
        ("furniture/bin_steel", 6037.0, 2748.0, ground(6037.0, 2748.0) + .13, 0, 1.0),
        ("furniture/bin_steel", 6067.0, 2751.5, ground(6067.0, 2751.5) + .13, 0, 1.0),
        ("furniture/bike_rack", 6028.0, 2747.0, ground(6028.0, 2747.0) + .13, 90, 1.0),
        # north of the tower, towards Тодорини кукли
        ("furniture/bin_steel", 6070.0, 2795.0, g(6070.0, 2795.0), 0, 1.0),
        # school yard: bins and bench beside, not in front of, the entrance
        ("furniture/bin_steel", 6070.0, 2648.0, g(6070.0, 2648.0), 0, 1.0),
        ("furniture/bench", 6137.0, 2637.0, g(6137.0, 2637.0), 200, 1.0),
        # parking edge
        ("furniture/bike_rack", 6144.0, 2760.0, ground(6144.0, 2760.0), 90, 1.0),
    ]
    return iter(out)