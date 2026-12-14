from raster import Stage
import time,json
s=Stage('Probe')
t=time.perf_counter()
for i in range(198,203):s.draw(i).save('work/probe/gl%d.jpg'%(i+1),quality=94)
print((time.perf_counter()-t)/5)
