set -eu
for name in Ember Shell Echo
do
    python studio.py "$name" --render "$name-V26.mp4"
done
python studio.py Nest --width 1280 --seconds 9 --render Nest-V26.mp4
