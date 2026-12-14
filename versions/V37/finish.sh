set -eu
python score.py
ffmpeg -v error -y -framerate 30 -i work/%03d.png -i work/mix.wav -t 8 \
 -vf 'scale=out_color_matrix=bt709,format=yuv420p' -color_primaries bt709 -colorspace bt709 -color_trc bt709 \
 -c:v libx264 -threads 5 -preset medium -crf 15 -c:a aac -b:a 224k -movflags +faststart FirstLight-V37.mp4
