"""c45_00: corner of Tsarigradsko shose / Prof. Petar Mutafchiev: new 6-storey flat, the
low offices by the Bricolage parking and the big open field (former poligon ground) with
its groves. The arc road hairpins here; worn dirt paths run from the two zebra crossings
into the woods on their own side of the road, benches under the trees, bins where the
paths meet the road."""
from shapely.geometry import LineString
from ks import ground

SOIL_TINT = "#9d8d78"          # worn compacted earth: reads on green grass and on the grey bare-ground patches


def _path(m, pts, w=1.4, dz=0.07):
    """worn footpath: a soil ribbon lying a few cm over the grass/bare ground"""
    g = LineString(pts).buffer(w / 2.0, cap_style=1, join_style=1)
    m.drape("soil", g, dz=dz, step=1.0, color=SOIL_TINT)


def _z(x, y):
    return float(ground(x, y)) + 0.06


def build(cell, m, lod):
    if lod > 0:
        return
    # zebra at (7285,-1580): worn path from just south of the asphalt west along the tree row
    _path(m, [(7285, -1584.5), (7275.2, -1589.6), (7266.7, -1589.5), (7256, -1590.5),
              (7248.8, -1593.5), (7238, -1590.5), (7228, -1587), (7223.6, -1585.0)])
    # and a short branch dipping into the field to the east
    _path(m, [(7285, -1584.5), (7294.1, -1592.2), (7302, -1591.5)], w=1.2)
    # zebra at (7324,-1522): short worn link from the crossing into the small grass wedge
    # inside the hairpin of the arc road, to the bench and bin under the trees (the wedge
    # is ringed by sidewalks; the path stays on the grass between them)
    _path(m, [(7320, -1522.3), (7318, -1519.5), (7316.8, -1516.5)], w=1.2)
    # the bigger wood north-west of the arc: path from its south edge (near the tree at
    # 7282.4,-1534.4) up to the benches among the trees
    _path(m, [(7284, -1533.5), (7287, -1527), (7291, -1520), (7295.5, -1512), (7295.5, -1504.5)], w=1.2)
    _path(m, [(7295.5, -1504.5), (7290, -1502.5), (7285.5, -1501)], w=1.0)
    # the new 6-storey (m2721018510): stub from its court towards the field
    _path(m, [(7216, -1496), (7220, -1501), (7224, -1506)], w=1.2)


def place(cell):
    # benches among the trees of the big wood and in the hairpin wood
    yield "furniture/bench", 7295.5, -1504.5, _z(7295.5, -1504.5), 115, 1.0
    yield "furniture/bench", 7285.5, -1501, _z(7285.5, -1501), 100, 1.0
    yield "furniture/bench", 7315.3, -1519.2, _z(7315.3, -1519.2), 90, 1.0
    yield "furniture/bench_iron", 7261, -1588.3, _z(7261, -1588.3), 190, 1.0
    # bins where paths meet the road, in the hairpin wood and by the 6-storey
    yield "furniture/bin_steel", 7290.5, -1504, _z(7290.5, -1504), 80, 1.0
    yield "furniture/bin_steel", 7318.5, -1518.5, _z(7318.5, -1518.5), 80, 1.0
    yield "furniture/bin_steel", 7222.5, -1504, _z(7222.5, -1504), 45, 1.0
    # waste container by the Bricolage access road
    yield "furniture/container_green", 7318, -1526, _z(7318, -1526), 10, 1.0