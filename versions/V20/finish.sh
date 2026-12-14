set -eu
python film.py "$1"
out="$1-V20.mp4"
if [ "$1" = GlowPlus ]; then
  python film.py GlowPlus clean
  out="Final-V20.mp4 Clean-V20.mp4"
fi
python audit.py $out
python stability.py $out
python verify.py "$1"
python hear.py $out
