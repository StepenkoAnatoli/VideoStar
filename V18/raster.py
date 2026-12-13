from pathlib import Path
import sys,numpy as np,moderngl as gl
from PIL import Image,ImageFilter
root=Path(__file__).resolve().parent
import studio as machine
def unit(v):return v/np.linalg.norm(v)
def sun_matrix():
    z=unit(np.array([-5.,-6.,8.]));x=unit(np.cross([0,0,1],z));y=np.cross(z,x)
    mat=np.eye(4);mat[:3,:3]=np.array([x/.55,y/.55,-z/1.35]);mat[:3,3]=-mat[:3,:3]@[0,0,.15]
    return mat
def bytes4(a):return a.T.astype('f').tobytes()
class Stage:
    def __init__(self,name,w=1080):
        self.size=w,w*16//9
        self.path=root/'work'/name
        cache=np.load(self.path/'geo.npz')
        self.rain=name.startswith('Rain')
        self.plus=name.endswith('Plus')
        self.view=cache['cam'];self.m=cache['m']
        c=self.ctx=machine.ctx=gl.create_standalone_context(backend='egl')
        c.enable(gl.DEPTH_TEST)
        vert=(root/'scene.vert').read_text()
        self.main=c.program(vertex_shader=vert,fragment_shader=(root/'pbr.frag').read_text())
        self.light=c.program(vertex_shader=vert,fragment_shader='#version 330\nvoid main(){}')
        vb=c.buffer(cache['v'].tobytes());ib=c.buffer(cache['ix'].tobytes())
        self.obj=c.vertex_array(self.main,[(vb,'3f 3f f 3f 3f','pos','norm','idx','base','params')],ib)
        if self.rain:
            from weather import Weather
            self.weather=Weather()
            self.ref=c.program(vertex_shader=vert,fragment_shader=(root/'mirror.frag').read_text())
            self.refobj=c.vertex_array(self.ref,[(vb,'3f 3f f 3f 3f','pos','norm','idx','base','params')],ib)
            self.pool=c.texture((w//3,self.size[1]//3),4)
            self.pool.repeat_x=self.pool.repeat_y=False
            self.planar=c.framebuffer(self.pool,c.depth_renderbuffer(self.pool.size))
        self.main['pool']=3
        self.main['size']=self.size
        self.depth=c.vertex_array(self.light,[(vb,'3f 12x f 24x','pos','idx')],ib)
        self.map=c.depth_texture((1536,1536));self.map.repeat_x=self.map.repeat_y=False
        self.shadow=c.framebuffer(depth_attachment=self.map)
        self.sun=sun_matrix()
        self.light['vp'].write(bytes4(self.sun));self.main['sun'].write(bytes4(self.sun))
        self.main['studio']=1;self.main['shadow']=2
        self.main["night"]=float(name in ('Probe','Rain','RainPlus'))
        self.main["sky"]=2. if name=="IslandsPlus" else float(name.startswith("Islands"))
        self.env=machine.studio();self.transforms=c.texture((4,self.m.shape[1]),4,dtype='f4')
        self.fb=c.simple_framebuffer(self.size,components=4,samples=0 if w<1080 else 2)
        self.done=c.simple_framebuffer(self.size,components=4)
    def draw(self,i):
        c=self.ctx
        self.transforms.write(self.m[i].tobytes());self.transforms.use(0);self.env.use(1)
        self.shadow.use();self.shadow.clear(depth=1);self.map.use(2);self.depth.render()
        self.fb.use();self.fb.clear(.025,.055,.08,1)
        v=self.view[i];camera=v[:16].reshape(4,4)
        f=2*v[16]/24;proj=np.array([[f,0,0,0],[0,f*9/16,0,0],[0,0,-1.001,-.012],[0,0,-1,0]])
        vp=proj@np.linalg.inv(camera)
        if self.rain:
            self.planar.use();self.planar.clear(.014,.03,.08,1)
            self.ref['vp'].write(bytes4(vp@np.diag([1,1,-1,1])))
            self.refobj.render()
            self.fb.use();self.pool.use(3)
        self.main['time']=i/24
        self.main['vp'].write(bytes4(vp))
        self.main['eye']=tuple(camera[:3,3]);self.main['focus']=v[17]
        self.obj.render()
        c.copy_framebuffer(self.done,self.fb)
        rgba=Image.frombytes('RGBA',self.size,self.done.read(components=4,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        im=rgba.convert('RGB')
        blur=im.resize((self.size[0]//5,self.size[1]//5),2).filter(ImageFilter.GaussianBlur(2.05*self.size[0]/1080)).resize(im.size,2)
        im.paste(blur,mask=rgba.getchannel('A'))
        return self.weather.composite(im,vp,i,self.plus) if self.rain else im
