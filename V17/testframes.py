from film import *
from raster import Stage
s=Stage('PipPlus',270)
q=Image.new('RGB',(270*5,480))
for j,i in enumerate([221,279,292,307,326]):
    im=s.draw(i)
    c=card('PipPlus',3 if i<228 else 5).resize(im.size)
    im.paste(c,(0,0),c.getchannel('A'))
    q.paste(im,(j*270,0))
q.save('train.jpg',quality=95)
