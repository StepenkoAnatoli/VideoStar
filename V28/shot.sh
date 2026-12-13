#!/bin/bash
set -eu
mkdir -p "$6"
blender -b -t 9 --factory-startup --python-exit-code 1 -P cinema.py -- "$@" >"$6/run.log" 2>&1 || { tail -30 "$6/run.log"; exit 1; }
grep '^FRAME' "$6/run.log" | tail -5
