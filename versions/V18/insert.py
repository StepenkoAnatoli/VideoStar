from pathlib import Path
from PIL import Image
import shutil
for i in range(24):
    src=Path(f'work/Signal/filtered/{i:03}.jpg')
    assert Image.open(src).size==(1080,1920)
    shutil.copyfile(src,f'work/IslandsPlus/plates/{228+i:03}.jpg')
