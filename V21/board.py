from raster import Stage
from timeline import refs
from PIL import Image
import sys
for name in sys.argv[1:]:
    s=Stage(name,180)
    keys=refs(name)
    out=Image.new('RGB',(180*len(keys),320))
    for j,i in enumerate(keys):out.paste(s.draw(i),(180*j,0))
    out.save(s.path/'board.jpg',quality=95)
