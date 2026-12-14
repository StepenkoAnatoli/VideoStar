"""Expand the underwater midtones, keeping chroma and the specular shoulder."""
from PIL import Image,ImageChops
from pathlib import Path
from math import tanh
def water(im):
    a,b,c=im.split()
    y=Image.blend(Image.blend(a,b,.5),c,1/3)
    delta=y.point([round(128+93+79*tanh((x-73)/26)+.25*(x-70)-x) for x in range(256)])
    return ImageChops.add(im,Image.merge('RGB',(delta,)*3),offset=-128)
