set -eu
for entry in Moon:144 Coral:70 LumenPlus:22;do
    n=${entry%:*}
    blender -b "work/$n/$n.blend" -t 3 --python-exit-code 1 -P benchmark.py -- "${entry#*:}"
done
