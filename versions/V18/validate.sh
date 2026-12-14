set -eu
for n in Watch Rain Islands IslandsPlus; do
  blender -b work/$n/$n.blend -t 3 --python-exit-code 1 -P inspect_scene.py
  python metrics.py $n
  cp work/$n/grade.json $n-grade.json
done
blender -b work/Signal/Signal.blend -t 3 --python-exit-code 1 -P check_signal.py
