set -eu
export OPENBLAS_NUM_THREADS=1 LP_NUM_THREADS=6
python film.py "$1"
python captions.py "$1"
python qa.py "$1"
python listen.py "$1"
ffmpeg -hide_banner -i "$1-V35.mp4" -af ebur128=peak=true -vn -f null - 2>&1 | tail -16
