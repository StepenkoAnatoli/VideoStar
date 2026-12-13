set -eu
python score.py "$1"
python shot.py "$1"
python qa.py "$1"
python timeline.py "$1"
python listen.py "$1"
ffmpeg -hide_banner -i "$1-V30.mp4" -af ebur128=peak=true -vn -f null - 2>&1 | tail -13
