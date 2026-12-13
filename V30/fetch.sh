set -eu
mkdir -p assets
base=https://dl.polyhaven.org/file/ph-assets
curl -fsSL --retry 3 "$base/HDRIs/hdr/1k/studio_small_08_1k.hdr" -o assets/studio.hdr
curl -fsSL --retry 3 "$base/Textures/jpg/1k/wood_table_001/wood_table_001_diff_1k.jpg" -o assets/wood.jpg
curl -fsSL --retry 3 https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/WaterBottle/glTF-Binary/WaterBottle.glb -o assets/bottle.glb
sha256sum -c assets.sha256
