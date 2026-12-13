#!/bin/bash
# Start in a clean checkout or move the external kit's work directory first.
set -eu
cd "$(dirname "$0")"
if [ -e work ]; then echo "Render cache already exists. Use a new working copy." >&2; exit 1; fi
export OPENBLAS_NUM_THREADS=1
mkdir -p work/Probe work/probe
# Use the V17 release scene for a controlled renderer comparison.
if [ ! -s ../V17/work/PipPlus/PipPlus.blend ]; then
  (cd ../V17 && blender -b --python-exit-code 1 -P stage.py -- Pip && python revise.py)
fi
cp ../V17/work/PipPlus/geo.npz work/Probe/
for engine in BLENDER_EEVEE_NEXT CYCLES; do
  blender -b ../V17/work/PipPlus/PipPlus.blend -t 8 --python-exit-code 1 -P trial.py -- "$engine"
done
python testgl.py > work/probe/gl.time
python timing.py
for n in Watch Islands Rain; do
  bash prepare.sh "$n"
  python grade.py "$n"
  python plates.py "$n"
  python score.py "$n"
  bash finish.sh "$n"
done
python refine.py
blender -b -t 3 --python-exit-code 1 -P brake.py -- Signal
bash deliver.sh
bash validate.sh
python stability.py *-V18.mp4
python check.py
python -m unittest test_checks
