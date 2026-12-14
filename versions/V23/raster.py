from pathlib import Path
import sys,numpy as np,moderngl as gl
from PIL import Image,ImageFilter
root=Path(__file__).resolve().parent
import environment as machine
def unit(v):return v/np.linalg.norm(v)
def sun_matrix(light):
    z=unit(np.array(light));x=unit(np.cross([0,0,1],z));y=np.cross(z,x)
    mat=np.eye(4);mat[:3,:3]=np.array([x/.55,y/.55,-z/1.35]);mat[:3,3]=-mat[:3,:3]@[0,0,.15]
    return mat
def bytes4(a):return a.T.astype('f').tobytes()
class Stage:
    def __init__(self,name,w=1080):
        self.size=w,w*16//9
        self.path=root/'work'/name
        cache=np.load(self.path/'geo.npz')
        self.view=cache['cam'];self.m=cache['m']
        self.star=cache['gift'] if 'gift' in cache else np.zeros((360,3))
        c=self.ctx=machine.ctx=gl.create_standalone_context(backend='egl')
        c.enable(gl.DEPTH_TEST)
        vert=(root/'scene.vert').read_text()
        self.main=c.program(vertex_shader=vert,fragment_shader=(root/'pbr.frag').read_text())
        self.light=c.program(vertex_shader=vert,fragment_shader='#version 330\nvoid main(){}')
        vb=c.buffer(cache['v'].tobytes());ib=c.buffer(cache['ix'].tobytes())
        self.vb=vb;self.dynamic=[]
        for j,start in enumerate(cache["offsets"]):
            changed=np.load(self.path/f"shape{j}.npy",mmap_mode="r")
            self.dynamic.append((changed,cache["v"][start:start+changed.shape[1]].copy(),int(start)*52))
        self.obj=c.vertex_array(self.main,[(vb,'3f 3f f 3f 3f','pos','norm','idx','base','params')],ib)
        self.depth=c.vertex_array(self.light,[(vb,'3f 12x f 24x','pos','idx')],ib)
        self.map=c.depth_texture((1024,1024));self.map.repeat_x=self.map.repeat_y=False
        self.shadow=c.framebuffer(depth_attachment=self.map)
        from timeline import brief
        art=brief(name)["art"];self.sun=sun_matrix(art["light"])
        self.light['vp'].write(bytes4(self.sun));self.main['sun'].write(bytes4(self.sun))
        self.main['studio']=1;self.main['shadow']=2
        self.main["place"]=float(art["mode"])+.25*brief(name).get("revision",False)
        self.env=machine.studio();self.transforms=c.texture((4,self.m.shape[1]),4,dtype='f4')
        self.fb=c.simple_framebuffer(self.size,components=4,samples=0 if w<1080 else 2)
        self.depthbuf=c.depth_texture(self.size);self.depthbuf.compare_func=''
        self.color=c.texture(self.size,4)
        for tex in (self.depthbuf,self.color):tex.repeat_x=tex.repeat_y=False
        self.resolved=c.framebuffer([self.color],self.depthbuf)
        self.done=c.simple_framebuffer(self.size,components=4)
        self.post=c.program(vertex_shader='''#version 330
out vec2 uv;
void main(){uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(uv*2.-1.,0.,1.);}''',fragment_shader=(root/'indirect.frag').read_text())
        self.post['rgb']=3;self.post['depth']=4
        self.quad=c.vertex_array(self.post,[])
    def draw(self,i):
        c=self.ctx
        for changes,block,offset in self.dynamic:
            block[:,:6]=changes[i];self.vb.write(block.tobytes(),offset)
        self.transforms.write(self.m[i].tobytes());self.transforms.use(0);self.env.use(1)
        self.shadow.use();self.shadow.clear(depth=1);self.map.use(2);self.depth.render()
        self.fb.use();self.fb.clear(.008,.019,.058,1)
        v=self.view[i];camera=v[:16].reshape(4,4)
        f=2*v[16]/24;proj=np.array([[f,0,0,0],[0,f*9/16,0,0],[0,0,-1.001,-.012],[0,0,-1,0]])
        vp=proj@np.linalg.inv(camera)
        self.main['time']=i/24
        self.main["gift"]=tuple(self.star[i])
        self.main['vp'].write(bytes4(vp))
        self.main['eye']=tuple(camera[:3,3]);self.main['focus']=v[17]
        self.obj.render()
        c.copy_framebuffer(self.resolved,self.fb)
        self.done.use();self.color.use(3);self.depthbuf.use(4)
        c.disable(gl.DEPTH_TEST);self.quad.render(vertices=3);c.enable(gl.DEPTH_TEST)
        rgba=Image.frombytes('RGBA',self.size,self.done.read(components=4,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        im=rgba.convert('RGB')
        blur=im.resize((self.size[0]//5,self.size[1]//5),2).filter(ImageFilter.GaussianBlur(1.45*self.size[0]/1080)).resize(im.size,2)
        im.paste(blur,mask=rgba.getchannel('A'))
        return im
