# Reuse verified picture after a narration-only revision.
set -eu
name=$1
python voice.py "$name"
python score.py "$name"
ffmpeg -v error -y -i "$name-V33.mp4" -i "work/$name/mix.wav" -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k -movflags +faststart "work/$name/remix.mp4"
mv "work/$name/remix.mp4" "$name-V33.mp4"
python timeline.py "$name"
python qa.py "$name"
python listen.py "$name"
ffmpeg -hide_banner -i "$name-V33.mp4" -af ebur128=peak=true -vn -f null - 2>&1 | tail -13
