from raster import Stage
from PIL import Image
import sys
for n in sys.argv[1:]:
    s=Stage(n,216)
    board=Image.new('RGB',(864,768))
    for j,i in enumerate([12,56,98,159,192,239,274,344]):
        board.paste(s.draw(i),(j%4*216,j//4*384))
    board.save(s.path/'board.jpg',quality=94)
