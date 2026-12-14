for n in "$@"; do
 ffmpeg -loglevel error -y -i work/$n/preview.mp4 -vf 'fps=1,scale=100:-2,tile=5x3' -frames:v 1 $n-small.jpg
done
