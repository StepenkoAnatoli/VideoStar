set -eu
rev=a8bc2d54ff0ac92e78ff71431b1023eda42bf482
while read -r checksum file; do
 if ! test -f "$file"; then
  mkdir -p "$(dirname "$file")"
  curl -fsSL --retry 3 "https://raw.githubusercontent.com/makehumancommunity/makehuman/$rev/makehuman/$file" -o "$file"
 fi
done < assets.sha256
sha256sum -c assets.sha256
