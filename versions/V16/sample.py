import subprocess as sp,sys,numpy as np,json
from PIL import Image
from pathlib import Path
r=Path(__file__).resolve().parent
def read(name):
    path=r/(name+'-V16.mp4')
    raw=sp.check_output(['ffmpeg','-v','error','-xerror','-i',str(path),'-an','-vf','scale=270:480:flags=area','-pix_fmt','rgb24','-f','rawvideo','-'])
    return np.frombuffer(raw,dtype='uint8').reshape(576,480,270,3)
if __name__=='__main__':
 for name in sys.argv[1:]:
    a=read(name)
    seq=[16,79,119,206,247,268,322,355,395,430,481,541]
    grid=Image.new('RGB',(4*180,3*320))
    for j,i in enumerate(seq):
        im=Image.fromarray(a[i])
        im.save(r/'frames'/f'{name}{i}.png')
        grid.paste(im.resize((180,320)),(j%4*180,j//4*320))
    grid.save(r/(name+'.jpg'),quality=95)
    print(name,len({x.tobytes() for x in a}))
