import numpy as np
def studio():
    u,v=np.mgrid[-1:1:256j,-1:1:256j]
    cube=ctx.texture_cube((256,256),3,dtype='f4')
    for side in range(6):
        rgb=np.zeros((256,256,3))+[.025,.04,.076]
        if side!=3:
            rgb+=(np.exp(-((v-.44)/.12)**8-((u+.23)/.68)**8))[...,None]*([3,1.5,.58] if side%2 else [.58,1.34,2.2])
            rgb+=np.exp(-((u-.5)/.04)**4)[...,None]*[1,.75,.55]
        cube.write(side,rgb.astype('f').tobytes())
    cube.build_mipmaps()
    return cube
