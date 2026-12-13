from raster import Stage
import subprocess as sp,sys
name=sys.argv[1]
s=Stage(name,270)
p=sp.Popen(f'ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 270x480 -r 8 -i - -c:v libx264 -crf 16 -pix_fmt yuv420p work/{name}/preview.mp4'.split(),stdin=sp.PIPE)
for i in range(0,360,3):p.stdin.write(s.draw(i).tobytes())
p.stdin.close();assert not p.wait()
