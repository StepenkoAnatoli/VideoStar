set -eu
python compare.py
ffmpeg -y -v error -xerror -i Compare-V33.mp4 -vf "fps=1/8,scale=240:240,tile=2x2" -frames:v 1 compare.jpg
ffprobe -v error -show_entries stream=duration,nb_frames Compare-V33.mp4
