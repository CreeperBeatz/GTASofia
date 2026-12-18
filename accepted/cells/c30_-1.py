"""c30_-1 — Ловен парк: the forest, restaurant Villa Victoria with its mapped terrace,
two little utility huts and the car park. Detail: terrace tables on the paved strip
beside the restaurant, a trail bench and info board at the forest edge, wooden
benches deeper in the wood."""
import math
import shapely
from ks import D, ground, rng, surfaces, cell_box

_DZ = {"pavement": 0.13, "path_paved": 0.13, "path_unpaved": 0.02, "grass": 0.06,
       "yard": 0.06, "wood": 0.06, "playground": 0.06, "pitch": 0.06}


def build(cell, m, lod):
    pass                                          # the park needs no built detail; the props speak


def place(cell):
    sf = surfaces(cell)

    def z(x, y):
        for k, g in sf.items():
            if g is not None and not g.is_empty and g.covers(shapely.Point(x, y)):
                return ground(x, y) + _DZ.get(k, 0.0)
        return ground(x, y) + 0.06

    # the outdoor seating the map marks: tables on the paved strip between the
    # restaurant and the two utility huts
    yield "furniture/picnic_table", 4256.0, -1666.0, z(4256.0, -1666.0), 15.0, 1.0
    yield "furniture/picnic_table", 4258.0, -1668.5, z(4258.0, -1668.5), 100.0, 1.0
    yield "furniture/picnic_table", 4260.0, -1664.0, z(4260.0, -1664.0), 250.0, 1.0
    # bench north of the restaurant, looking into the forest
    yield "furniture/bench", 4249.0, -1647.0, z(4249.0, -1647.0), 90.0, 1.0
    # trail info board + bin at the forest edge
    yield "furniture/info_board", 4240.0, -1640.0, z(4240.0, -1640.0), 200.0, 1.0
    yield "furniture/bin_steel", 4241.5, -1641.5, z(4241.5, -1641.5), 0.0, 1.0
    # wooden benches deeper in the park
    yield "furniture/bench", 4300.0, -1700.0, z(4300.0, -1700.0), 320.0, 1.0
    yield "furniture/bench", 4260.0, -1620.0, z(4260.0, -1620.0), 140.0, 1.0