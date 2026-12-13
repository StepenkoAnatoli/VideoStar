set -eu
mkdir -p assets
base=https://dl.polyhaven.org/file/ph-assets
curl -fsSL --retry 3 "$base/HDRIs/hdr/1k/studio_small_08_1k.hdr" -o assets/studio.hdr
sha256sum -c assets.sha256
url=https://raw.githubusercontent.com/makehumancommunity/makehuman/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data
mkdir -p human/3dobjs human/targets/macrodetails
for f in 3dobjs/base.obj targets/macrodetails/african-male-young.target targets/macrodetails/caucasian-male-young.target; do
    curl -fsSL --retry 3 "$url/$f" -o "human/$f"
done
sha256sum -c human.sha256
