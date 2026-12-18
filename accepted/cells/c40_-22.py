"""Cell c40_-22: the Околовръстен / бул. Александър Малинов corner - a wide fast road with a
pavement, a flight of steps and a little fenced garden at the village side, a wood with a worn
service track through it, and one new building still standing unfinished on bare ground at the
east end.  The cell script adds what the modules cannot know: a worn gravel landing at the top
of the steps, two kitchen beds inside the fenced garden, a bench and bin where the service track
leaves the wood, and the site clutter (heaps, pallet stack, skip, toilet) around the unfinished
building.  Nothing stands in a traffic lane or inside a footprint."""
import math
from shapely.geometry import Point, Polygon, box as SBox
from ks import D, ground, rng, roads as R, surfaces

CELL = "c40_-22"
APRON = (6236.0, -5981.5, 2.2)            # worn gravel landing at the head of the steps
BEDS = ((6209.0, -5994.0, 4.0, 1.2), (6215.0, -5996.5, 5.0, 1.2))   # kitchen beds in the garden
SOIL = ("#8a7357", "#93795c", "#7d6a50")
SITE = (6364.4, -5834.1)                  # the unfinished building w1508262263
HEAPS = ((6388.0, -5836.0, "sand", 2.6, 1.7), (6390.0, -5830.0, "gravel", 2.0, 1.2))
BLOCKS = (6375.0, -5820.0, 8.0)
SKIP = (6388.0, -5824.0, 20.0)
TOILET = (6352.0, -5820.0, 200.0)


def _heap(m, x, y, mat, rad, hgt):
    z = ground(x, y)
    m.revolve(mat, [(0, 0), (rad, 0.02), (rad * 0.55, hgt * 0.72), (rad * 0.16, hgt), (0, hgt * 1.03)],
              (x, y, z - 0.05), 12)


def _skip(m, x, y, rot, lod):
    """Open steel skip with a load of gravel in it."""
    z = ground(x, y)
    r = math.radians(rot)
    C, S = math.cos(r), math.sin(r)
    ring = [(x + u * C - v * S, y + u * S + v * C) for u, v in ((-1.3, -0.65), (1.3, -0.65), (1.3, 0.65), (-1.3, 0.65))]
    m.prism("metal", ring, z + 0.06, z + 0.9, top=False, color="#5d6a70")
    inner = [(x + u * C - v * S, y + u * S + v * C) for u, v in ((-1.2, -0.55), (1.2, -0.55), (1.2, 0.55), (-1.2, 0.55))]
    m.polygon("gravel", inner, z + 0.62, color="#a89a80")


def _steps_apron(m, box, sf):
    """A worn gravel landing where the steps meet the yard, so feet do not walk on grass."""
    x, y, rad = APRON
    g = Point(x, y).buffer(rad).intersection(box)
    for k in ("carriageway", "pavement", "path_paved"):
        if sf.get(k) is not None:
            g = g.difference(sf[k].buffer(0.2))
    if sf.get("yard") is not None:
        g = g.intersection(sf["yard"].buffer(1.0))
    if g.is_empty or g.area < 1.0:
        return
    m.drape("gravel", g, 0.08, 2, "#cfc4ac")


def _garden_beds(m, box):
    """Two kitchen beds inside the fenced plot at the village end of the cutting."""
    r = rng(CELL, "beds")
    sf = surfaces(CELL)
    pu = sf.get("path_unpaved")
    for cx, cy, L, W in BEDS:
        bed = Polygon([(cx - L / 2, cy - W / 2), (cx + L / 2, cy - W / 2), (cx + L / 2, cy + W / 2), (cx - L / 2, cy + W / 2)])
        bed = bed.intersection(box)
        for k in ("carriageway", "pavement", "steps"):
            if sf.get(k) is not None:
                bed = bed.difference(sf[k].buffer(0.15))
        if pu is not None and pu.distance(bed) < 0.5:
            continue                                            # keep clear of the worn path ribbon
        if bed.is_empty or bed.area < 3:
            continue
        m.drape("soil", bed, 0.08, 2, r.choice(SOIL))


def _site(m, lod):
    """Clutter around the unfinished building: heaps on the bare ground, pallets, skip, toilet."""
    for x, y, mat, rad, hgt in HEAPS:
        _heap(m, x, y, mat, rad, hgt)
    x, y, rot = BLOCKS
    z = ground(x, y)
    m.box("wood", (x, y, z + 0.07), (1.2, 0.9, 0.14), rot, "#8a7455")
    m.box("concrete", (x, y, z + 0.52), (1.14, 0.84, 0.76), rot, "#b6b2a6")
    _skip(m, *SKIP, lod)
    x, y, rot = TOILET
    z = ground(x, y)
    r = math.radians(rot)
    C, S = math.cos(r), math.sin(r)
    P = lambda u, v, h: (x + u * C - v * S, y + u * S + v * C, h)
    m.box("plaster", (x, y, z + 0.1 + 1.15), (1.15, 1.25, 2.3), rot, "#7c8a7d")
    m.box("plaster", (x, y, z + 2.45), (1.3, 1.4, 0.1), rot, "#6d7a6e", bottom=False)
    m.quad("door", P(0.4, 0.66, z + 0.1), P(-0.4, 0.66, z + 0.1), P(-0.4, 0.66, z + 2.0), P(0.4, 0.66, z + 2.0), "#5d6a5f")


def build(cell, m, lod):
    box = SBox(*D.cells[cell]["bounds"])
    _steps_apron(m, box, surfaces(cell))
    _garden_beds(m, box)
    _site(m, lod)


def place(cell):
    # bench and bin where the worn service track leaves the wood; bin by the garden gate
    for n, x, y, dz, rot in (("furniture/bench_iron", 6272.0, -5916.0, 0.06, 160.0),
                             ("furniture/bin_steel", 6274.2, -5914.8, 0.06, 0.0),
                             ("furniture/bin_steel", 6209.0, -5987.5, 0.02, 90.0)):
        if not R.in_lane(x, y):
            yield n, x, y, ground(x, y) + dz, rot, 1.0