set -eu
python film.py "$1"
python audit.py "$1-V22.mp4"
python stability.py "$1-V22.mp4"
