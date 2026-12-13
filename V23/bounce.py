"""Capture a low-frequency Cycles lighting reference per angle."""
import bpy as b
from pathlib import Path
s=b.context.scene;s.render.resolution_percentage=12
s.cycles.samples=3
s.render.use_persistent_data=True
s.render.use_motion_blur=False
d=Path(b.data.filepath).parent
import sys
sys.path.insert(0,str(d.parent.parent))
from timeline import refs
for i in ([294] if "--line" in sys.argv else refs(d.name)):
    s.frame_set(i+1);s.render.filepath=str(d/f'gi{i}.png')
    b.ops.render.render(write_still=True)
