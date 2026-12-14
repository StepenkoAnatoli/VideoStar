from pathlib import Path
import moderngl as gl
from PIL import Image
def camera(w,h):
 c=gl.create_standalone_context(backend='egl')
 prog=c.program(vertex_shader="""#version 330
 void main(){gl_Position=vec4(vec2((gl_VertexID<<1)&2,gl_VertexID&2)*2.-1.,0.,1.);}""",fragment_shader=Path('watch.frag').read_text())
 prog['size']=w,h
 v=c.vertex_array(prog,[]);fb=c.simple_framebuffer((w,h));fb.use()
 def draw(t):
    prog['t']=t;v.render(vertices=3)
    return Image.frombytes('RGB',(w,h),fb.read(alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
 return draw
