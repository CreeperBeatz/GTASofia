#!/bin/bash
# The drivable vehicle types 1-9 from the city's free car models: tools/kit_vehicles.sh OUTDIR [KEY ...]
# Which model and which parts: tools/vehicle_specs.py ("src" are absolute paths: the Objaverse kit /srv/krasno/raw/kit/oa/glb, and /srv/krasno/work/vehicles/real/src for the RX-7, Niva and step van).
# Then copy OUTDIR/*.glb *.bin to the site's assets/vehicles/ (the measures go into web/engine/vehicles.js).
T=$(cd "$(dirname "$0")" && pwd); O=$1; shift; K=${*:-city sedan taxi sports suv van police jeep truck}; . /srv/krasno/env.sh; mkdir -p $O; cd $O
for k in $K; do nice -n 15 blender -b --factory-startup -t 4 -P $T/kit_vehicle.py -- $T/vehicle_specs.py $k $O > $O/$k.log 2>&1; echo "$k exit $?"; grep -E "^(lamps|TRIS)|Error" $O/$k.log | cut -c1-200; done
/srv/krasno/tools/py/bin/python -I $T/vehicle_width.py $O
/srv/krasno/tools/py/bin/python -I $T/vehicle_dims.py $T/../web/engine/vehicles.js $O
