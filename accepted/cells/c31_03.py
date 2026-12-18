"""c31_03 (Иzgrev, Елемаг / Незабравка / Анна Политковская): street and courtyard detail.

Mid-rise and tower blocks on a slope, a 1930s-ish brick row on Анна Политковская
and two street cafés mapped as POIs: "Юн" on the south face of w166204492 and
"Erdinche" on the east face of w256056556. Both get a small paved terrace with
round tables and parasols; the brick row's back yard gets a bench and a bin.

build(): terrace pads, tables, parasols, one worn path from the tower door.
place(): yard bench and bin. Positions are read off the mapped facades only.
"""
import shapely
from ks import ground, rng

PAVE = "#d3cdc1"          # patio slabs, sun-faded
FABRIC = ("#b7ae9d", "#a8a294", "#c0b6a4")     # parasol canvases, muted
METAL = "#8d9295"


# ---- helpers (copied into every cell file; they must stand alone) ----
def _path(m, pts, w=1.5, dz=.09, color="#b4a68c", mat="soil"):
    g = shapely.LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    m.drape(mat, g, dz, 2, color)


def _table(m, x, y, z, r=None):
    """Round cafe table: disc top, centre leg, foot. Profiles run bottom->top."""
    m.revolve("flat", [(0.0, .69), (.36, .69), (.36, .74), (0.0, .74)], (x, y, z), 10,
              color=r.choice(("#c9c2b4", "#b9b2a4")))
    m.tube("metal", [(x, y, z), (x, y, z + .70)], .035, 6, color=METAL)
    m.revolve("metal", [(0.0, .02), (.22, .02), (.22, .05), (0.0, .05)], (x, y, z), 8, color=METAL)


def _parasol(m, x, y, z, r=None):
    m.tube("metal", [(x, y, z), (x, y, z + 2.42)], .03, 6, color=METAL)
    m.revolve("fabric", [(1.25, 2.02), (.55, 2.30), (0.0, 2.42)], (x, y, z), 8,
              color=r.choice(FABRIC))


def _terrace(m, rect, tables, parasols, r):
    """Paved patio pad with tables and parasols standing on it."""
    g = shapely.box(*rect)
    m.drape("paving_slab", g, .13, 4, PAVE)
    for x, y in tables:
        _table(m, x, y, ground(x, y) + .13, r)
    for x, y in parasols:
        _parasol(m, x, y, ground(x, y) + .13, r)


def build(cell, m, lod):
    if lod:
        return
    r = rng(cell, "cafe")
    # "Юн": south facade of w166204492 at 4542.3,-985.7, terrace on the yard behind
    _terrace(m, (4538.0, -990.6, 4547.0, -986.3),
             [(4540.2, -988.4), (4543.0, -988.7), (4545.4, -988.2)],
             [(4541.6, -988.6), (4544.6, -988.4)], r)
    # "Erdinche": east facade of w256056556 at 4586.8,-878.4, terrace on the yard
    _terrace(m, (4587.6, -882.0, 4592.6, -875.0),
             [(4589.6, -880.2), (4591.0, -877.4)],
             [(4590.1, -879.0), (4591.4, -878.2)], r)
    # worn path from the 16-floor tower's south door towards Жoлио-Кюри
    _path(m, [(4558.0, -906.0), (4559.0, -896.0)], w=1.4)


def place(cell):
    g = ground
    r = rng(cell, "props")
    # brick-row back yard between w166204324 and w256056558
    yield "furniture/bench_iron", 4569.0, -850.0, g(4569.0, -850.0) + .06, 90, 1.0
    yield "furniture/bin_steel", 4572.0, -849.0, g(4572.0, -849.0) + .06, r.uniform(0, 360), 1.0
    # tower door: bench facing the new path
    yield "furniture/bench_iron", 4556.0, -906.0, g(4556.0, -906.0) + .06, 180, 1.0