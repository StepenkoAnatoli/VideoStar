from raster import Stage
import sys
from PIL import Image
name=sys.argv[1]
stage=Stage(name,216)
im=Image.new('RGB',(1296,384))
for i,t in enumerate([.36,3,6.5,8.36,10.66,14]):
    im.paste(stage.draw(round(t*24)),(i*216,0))
im.save(name+'.jpg',quality=94)
