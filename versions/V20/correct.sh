set -eu
for file in pickup inspect_scene performance; do
 blender -b -t 2 --python-exit-code 1 work/GlowPlus/GlowPlus.blend -P "$file.py"
done
python preview.py GlowPlus
