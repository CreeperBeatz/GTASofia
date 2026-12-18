"""c19_08 cell details: the forest park edge by the car park - benches and picnic
tables on the clearings, a bike rack and a bin where the drive meets the park.
Sizes in metres, z from ground()."""
from ks import ground


def build(cell, m, lod):
    pass                                        # the park ground, paths and steps are mapped


def place(cell):
    g = ground
    yield "furniture/bench", 2030.0, 150.0, g(2030.0, 150.0), 315, 1.0
    yield "furniture/bench", 2020.0, 170.0, g(2020.0, 170.0), 0, 1.0
    yield "furniture/bench", 2040.0, 165.0, g(2040.0, 165.0), 270, 1.0
    yield "furniture/picnic_table", 2045.0, 175.0, g(2045.0, 175.0), 20, 1.0
    yield "furniture/picnic_table", 2050.0, 180.0, g(2050.0, 180.0), 75, 1.0
    yield "furniture/bike_rack", 2018.0, 166.0, g(2018.0, 166.0), 90, 1.0
    yield "furniture/bin_steel", 2016.0, 166.0, g(2016.0, 166.0), 0, 1.0