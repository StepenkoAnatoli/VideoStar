import machine as m,time
from pathlib import Path
plates=m.base.parent/'plates'
def run():
 plates.mkdir(exist_ok=True)
 print(m.setup(1080),flush=True)
 st=time.time()
 for i in [*range(174),*range(387,576)]:
  t=i/24
  m.render(t).save(plates/f'{i}.bmp')
  if i%24==0:print(i,time.time()-st,flush=True)
if __name__=='__main__':run()
