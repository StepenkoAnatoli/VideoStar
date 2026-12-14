from raster import Stage
import subprocess as sp,sys
for n in sys.argv[1:]:
    s=Stage(n,180)
    p=sp.Popen(f'ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 180x320 -r 6 -i - -i work/{n}/mix.wav -c:a aac -c:v libx264 -crf 16 -pix_fmt yuv420p work/{n}/preview.mp4'.split(),stdin=sp.PIPE)
    for i in range(0,360,4):p.stdin.write(s.draw(i).tobytes())
    p.stdin.close();assert not p.wait()
