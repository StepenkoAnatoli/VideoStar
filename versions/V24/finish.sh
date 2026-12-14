set -eu
name=$1
if [ "$name" = clay ];then
 ffmpeg -v error -y -framerate 12 -i work/clay/full%03d.png -vf "hqdn3d=5:4:4:3,unsharp=5:5:0.4,fps=24" -c:v libx264 -crf 14 -pix_fmt yuv420p work/clayfull.mp4
fi
src=work/${name}full.mp4
out="$(printf %s "$name" | sed 's/^./\U&/')-V24.mp4"
if [ "$name" = final ];then src=work/trainplus.mp4;out=Clean-V24.mp4;fi
ffmpeg -v error -y -i "$src" -i work/${name}mix.wav -map 0:v -map 1:a -c:v copy -af "loudnorm=I=-16:TP=-2.2:LRA=10,aresample=48000" -c:a aac -b:a 192k -movflags faststart "$out"
if [ "$name" = final ];then
 ffmpeg -v error -y -i Clean-V24.mp4 -vf "subtitles=Final-V24.srt:force_style='Fontname=DejaVu Sans,FontSize=16,Outline=1.1,Shadow=0,MarginV=18,Bold=1'" -c:v libx264 -crf 15 -preset veryfast -c:a copy -movflags faststart Final-V24.mp4
fi
