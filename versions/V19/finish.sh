set -eu
python film.py "$1"
out="$1-V19.mp4"
if [ "$1" = WishPlus ]; then
  python film.py WishPlus clean
  out="Final-V19.mp4 Clean-V19.mp4"
fi
python audit.py $out
python stability.py $out
