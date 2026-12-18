#!/bin/bash
. /srv/krasno/env.sh
cd "$(dirname "$(readlink -f "$0")")" && exec python -W ignore -m ks.cli "$@"
