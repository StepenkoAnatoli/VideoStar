import sys,io
from pathlib import Path
from first_view import summarize,fields
def run(s):return summarize(io.StringIO(','.join(fields)+'\n'+s))
assert run('')['status']=='pending'
valid='a,Final,mute,1,1,1,0,0\n'
assert run(valid)['groups']['Final-mute']['complete']==1
assert run(valid.replace('1,0,0','1,1,0'))['groups']['Final-mute']['complete']==0
assert run('a,Final,on,0,0,0,0,0\nb,Final,on,0,0,0,1,0')['groups']['Final-on']['action']=='revisit explanation'
for row in (valid*2,valid.replace('Final','Unknown'),valid.replace('mute','?'),valid[:-3],valid.replace('1','x'),valid.strip()+',0'):
 try:run(row)
 except ValueError:continue
 raise AssertionError(row)
for f in ('limit_total','before_work'):
 row=valid.strip().split(',')
 row[fields.index(f)]='0'
 sample=','.join(row)+'\n'
 assert run(sample+'b'+sample[1:])['groups']['Final-mute']['action']=='revisit explanation'
print('12 pilot checks passed')
