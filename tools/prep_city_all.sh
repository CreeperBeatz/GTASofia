#!/bin/bash
# Rebuilds every region in a staging folder and swaps it in at the end, so the website build never sees half-finished data.
#   prep_city_all.sh            after a change of the pipeline, new OSM data ...
#   prep_city_all.sh terrain    also makes the terrain again (after raw/ds656.zip arrived)
set -e; . /srv/krasno/env.sh; C=/srv/krasno/city; N=/srv/krasno/city.new; cd /srv/krasno/project; rm -rf $N; mkdir -p $N
for f in work photos landmarks.json; do [ -e $C/$f ] && ln -s $C/$f $N/$f; done
export KS_CITY=$N JOBS=${JOBS:-4}; P="nice -n 15 python -W ignore"
$P tools/prep_city.py $1 build surfaces
$P tools/prep_roads.py --city $N --jobs $JOBS
[ -s $C/photos/index.json ] && $P tools/prep_city_landmarks.py attach
rm -rf $C/regions.old; mv $C/regions $C/regions.old; mv $N/regions $C/regions; for f in index.json ids.sqlite areas.json roads_report.json; do [ -e $N/$f ] && mv $N/$f $C/$f; done; rm -rf $N $C/regions.old; echo "$(date) SWAPPED IN"
