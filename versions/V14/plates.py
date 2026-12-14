"""Change the camera target in world space and preserve V13 contact timing."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parent
sys.path[:0]=[str(root.parent/'V12/src'),str(root.parent/'V13')]
import stage13 as scene
import machine
def compose(at,*args):
    machine.eye((-.82,at[1],at[2]),*args)
def generate():
    cache=root/'cache'
    cache.mkdir(exist_ok=True)
    scene.eye=compose
    scene.setup(1080)
    for i in dict.fromkeys([174,245,280,303,306,320,386,*range(274,322),*range(174,387)]):
        scene.draw(i/24,'Blocks').save(cache/f'{i}.bmp')
        if i%24==0:print(i,flush=True)
if __name__=='__main__':generate()
