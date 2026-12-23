import sys,json,os; sys.path.insert(0,'/home/claude/videostar/versions/V45'); os.chdir('/home/claude/x/aidal/prod')
from director import film as F,brief as B,soundtrack as S,voice as V
R=os.getcwd(); b=json.load(open('brief.json')); print('BRIEF',B.validate(b)); print('APPROVED?',B.approved(R+'/brief.json')); f=json.load(open('film.json')); print('FILM',*F.validate(f,R),sep='\n  ')
s=json.load(open('sound.json')); print('SOUND',S.validate(s)); r=S.make(s,'out',V.kokoro('/home/claude/x/tts'),V.whisper()); print(json.dumps(r['lines'],indent=0)[:900]); print('lost',r['lost'])
