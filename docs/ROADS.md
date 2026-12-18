# Roads: what to use and what to leave free

People drive a car through this city. Every street must be free, smooth and connected. `from ks import roads as R` knows all of it; do not work out road geometry yourself.

## Already done for you
- `terrain.npy` is pressed flat below every street (`tools/prep_roads.py`). Never change heights.
- Bridges, underpasses, retaining walls, railings and tunnel lamps: `gen/ground/structures.py`.
- Gateways for streets that run through a building are cut out of your finished mesh by `ks/build.py`. You only need `R.passages_of(b)` if you want to design the gateway: a list of `{edge, u0, u1, h, z}` (ring edge, from/to along the edge in metres, clear height, street height).

## Placing things (props, cells)
| Question | Call |
|---|---|
| Does a lamp, sign, tree stand in a street? | `R.in_lane(x, y, margin=.3)` |
| Move it to the edge of the street | `R.push_out(x, y, gap=.6)` gives `(x, y)`, or `None`: then leave it out |
| Does a vehicle, kiosk or container block a lane? | `R.blocks_lane(x, y, deg, half_length, half_width)` |
| The same for a prop by name | `R.prop_blocks_lane("vehicles/bus", x, y, deg)` |
| Where do parked cars stand? | `R.park_offset(road)`: metres from the road line to the middle of the car; `None` = no parking |
| Cut a fence, wall or hedge where a street crosses | `R.clear(points)` gives the pieces that may stay |

## Drawing on streets
- `R.profile(road, step)`: rows `(x, y, z, dx, dy, s)`. Use this z on bridges and in underpasses, `ks.data.ground(x, y)` everywhere else.
- `R.lanes(road)`: `[(metres to the left of the line, direction +1 or -1)]`. `R.lane_lines(road)`: the same as points in driving direction.
- `R.junctions()`, `R.junction_polygon(j)`, `R.stop_lines()`, `R.crossings()`.
- `R.bridges()`, `R.piers()`, `R.under_area()` (open ramps, roofed part), `R.floor_z(x, y)` (underpass floor).
- Kerbs are 0.13 m high. A step of more than 6 cm inside a lane is an error.

## Checking
`R.check(["c05_05"])` drives a car body along every lane of the cells and returns a list of issues, also written to `work/drive_issues.json`:
`building`, `wall`, `post`, `prop` (something stands in the lane), `step` (over 6 cm), `grade` (over 18 %), `kink` (slope changes by more than 9 % within 2 m), `gap` (hole in the lane).
Each issue has `x, y, z, cell, road, street, what, value`. Look at the place with `ks shot --at x,y,z --to x,y,z`.
Fix what your file caused. Anything else (steps, grades, bridges): write it into your report, do not edit other files.

## Region folders
One region has 300 m of its neighbours around it. The heights on both sides come from one calculation for the whole city, so nothing has to be matched by hand.

## In the browser (`web/engine`)
- `ground.js` `lane(x, y, yaw)`: nearest lane as `{x, y, z, yaw}`. Where a house or wall narrows the street, the lane line moves inside the same carriageway (`laneFree`), up to 1.05 m from its edge.
- `drive.js` holds the car while heights are loading and puts it back on the nearest lane when it is below the ground, too deep or on its roof.
- Test drives: `node tools/drivetest.mjs --site DIR --n 24 --km 3.2 --seed 11 --big [--dodge] [--box x0,y0,x1,y1]`. `--dodge` steers around obstacles and may reverse.
- Every edit of `ks/roads.py` marks the ground tiles of all finished cells as old. Collect small changes.

## Streets narrowed beside houses
Where the default width put mapped houses into a lane of a main street, the way is cut into pieces: the longest keeps its id, the others are called `w35356342.2`, `.3` ... Each piece has its own `width` (`width_src` = `houses`) and `parking:both` = `no`; the line may have moved towards the free side.
Tools: `tools/street_width.py` (plan), `tools/street_fix.py stage | publish` (new region files with `cellver.json`, backup first), `tools/buildings_restore.py ID ...` (puts buildings from `city/removed_buildings.json` back; `city/cut_buildings.json` holds the old footprints of buildings that were cut back).
