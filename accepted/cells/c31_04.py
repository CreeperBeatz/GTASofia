"""c31_04 (Иzgrev, north end of Незабравка / service road): street and courtyard detail.

Two public buildings on the east side of Незабравка: a 6-floor office block
(w363477214) whose stepped west side faces the service road, and a low
government building (w166204256) north of it. The west of the cell is pine wood
crossed by two mapped footpaths. Nothing mapped distinguishes the front doors,
so the detail here is modest: worn dirt desire-lines from the service road to
the two public buildings, from the government building's west side out to
Незабравка where the wood paths end, a small paved entry apron, and a bench /
bin / bike rack where staff and visitors stand.

build(): the paths and the apron.
place(): benches, bins, bike racks on yard and pavement.
"""
import shapely
from ks import ground, rng

SOIL = "#b4a68c"          # worn dirt: dry, dusty, a shade above the grass
PAVE = "#cfc9bc"          # entry apron slabs


# ---- helpers (copied into every cell file; they must stand alone) ----
def _path(m, pts, w=1.4, dz=.09, color=SOIL, mat="soil"):
    """Worn desire-line: a dirt ribbon draped on the terrain, a hair above grass."""
    g = shapely.LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    m.drape(mat, g, dz, 2, color)


def build(cell, m, lod):
    if lod:
        return
    # office block's long north facade faces the service-road bend between the buildings
    _path(m, [(4588.0, -773.5), (4585.0, -776.0), (4582.0, -778.0)])
    # service road -> government building's south face
    _path(m, [(4583.0, -768.0), (4583.0, -764.5), (4583.1, -762.6)])
    # government building's west side -> Незабравка, where the wood paths end
    _path(m, [(4578.0, -740.0), (4574.0, -742.0), (4571.5, -743.5)])
    # small paved apron in front of the government building's south face
    m.drape("paving_slab", shapely.box(4581.0, -765.0, 4586.0, -762.2), .13, 4, PAVE)


def place(cell):
    g = ground
    r = rng(cell, "props")
    # government building entry: bench and bike rack on the apron
    yield "furniture/bench_iron", 4582.5, -763.6, g(4582.5, -763.6) + .13, 180, 1.0
    yield "furniture/bike_rack", 4585.0, -763.4, g(4585.0, -763.4) + .13, 90, 1.0
    # bin by the office block's north facade, where the worn path arrives
    yield "furniture/bin_steel", 4584.5, -776.8, g(4584.5, -776.8) + .06, r.uniform(0, 360), 1.0
    # bench by Незабравка, near where the west path and the wood paths meet the road
    yield "furniture/bench_iron", 4575.0, -739.0, g(4575.0, -739.0) + .06, 90, 1.0