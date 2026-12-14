set -eu
python edit.py "$1" "$2" "$3"
python qa.py "$3"
python listen.py "$3"
ffmpeg -hide_banner -i "$3-V29.mp4" -af ebur128=peak=true -vn -f null - 2>&1 | tail -13
