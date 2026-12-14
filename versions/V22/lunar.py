# The Sun stays on +X. Move the viewing axis around the sphere.
b.ops.object.light_add(type='SUN',location=(2,0,0));key=b.context.object
key.rotation_euler=(0,pi/2,0);key.data.energy=4.
b.ops.mesh.primitive_ico_sphere_add(subdivisions=6,radius=C*2)
moon=end('stone',(0,0,0),0,True)
xyz=np.array([tuple(q.co) for q in moon.data.vertices])/(C*2)
height=np.zeros(len(xyz))
for i in range(148):
    v=Vector((rng.gauss(0,1),rng.gauss(0,1),rng.gauss(0,1))).normalized()
    r=rng.uniform(.04,.16)**1.24
    u=np.sqrt(np.maximum(0,2-2*xyz@np.array(v)))/r
    height+=r*(.088*np.exp(-((u-1)*5)**2)-.155*np.maximum(0,1-u*u))
for q,h in zip(moon.data.vertices,height):q.co*=1+h+rng.uniform(-.0014,.0014)
moon.data.update()
for i in range(390):
    a=rng.uniform(-pi,pi);z=rng.uniform(-13,13)
    dot((17*cos(a),17*sin(a),z),rng.uniform(.019,.062),'lamp')
def pose(t):
    j,f=section(t)
    a=[-1.04+.36*f,-.68+.68*f,0,.01+1.35*f,pi/2,pi/2+1.94*f][j]
    width=[5.1+.73*f,6.1-.65*f,5.61+.55*f,5.29+.35*f,5.59-.88*f,5.4+.89*f][j]
    frame((0,0,.085),width,a,.005,56)
