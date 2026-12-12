import sys,io
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'video-art-direction/scripts'))
from first_view import summarize,fields
def run(s):return summarize(io.StringIO(','.join(fields)+'\n'+s))
assert run('')['status']=='pending'
valid='a,V12,mute,1,1,1,0,0\n'
assert run(valid)['groups']['V12-mute']['complete']==1
assert run(valid.replace('1,0,0','1,1,0'))['groups']['V12-mute']['complete']==0
assert run('a,V12,on,0,0,0,0,0\nb,V12,on,0,0,0,1,0')['groups']['V12-on']['action']=='revisit explanation'
for row in (valid*2,valid.replace('V12','V13'),valid.replace('mute','?'),valid[:-3],valid.replace('1','x'),valid.strip()+',0'):
 try:run(row)
 except ValueError:continue
 raise AssertionError(row)
print('10 pilot checks passed')
