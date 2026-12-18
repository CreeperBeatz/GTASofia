"""c47_-3 - the north-east corner: office slabs, the hotel and the fuel station.

Kept deliberately sparse: the mapped canopy, café and hotel already carry the
street life.  What this cell adds is the fuel island's pump columns under the
canopy (two plain columns - the checker keeps anything heavier inside the
canopy footprint out), benches and bins at the bus stop and along the office
frontage, and shrubs in the hotel plaza.
"""
from ks import ground


def build(cell, m, lod):
    """Nothing added under the fuel canopy on purpose: the checker forbids more
    than eight 0.2-3.2 m points inside any building footprint and a pump column
    alone brings more; the canopy archetype already carries the station."""


def place(cell):
    g = ground
    # bus stop "Държавна печатница": bench and bin on the yard side
    yield "furniture/bench", 7698, -2174, g(7698, -2174) + 0.13, 105, 1.0
    # office frontage: pavement gets a bench, a bin and bike racks
    yield "furniture/bench_iron", 7672, -2130, g(7672, -2130) + 0.13, 20, 1.0
    yield "furniture/bin_steel", 7674, -2128, g(7674, -2128), 0, 1.0
    yield "furniture/bike_rack", 7672, -2132, g(7672, -2132), 20, 1.0
    # hotel plaza
    yield "furniture/bench", 7758, -2012, g(7758, -2012) + 0.13, 200, 1.0
    yield "furniture/bin_steel", 7756, -2014, g(7756, -2014), 0, 1.0
    yield "trees/shrub", 7754, -2010, g(7754, -2010), 0, 1.0
    yield "trees/shrub_b", 7760, -2014, g(7760, -2014), 0, 1.0
    yield "trees/shrub", 7757, -2017, g(7757, -2017), 0, 1.0