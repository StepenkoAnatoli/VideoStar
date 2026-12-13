"""Production planning and an independent, text-driven motion graphics renderer."""
import argparse,json,re,subprocess as sp
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw,features
from math import sin,pi,ceil
styles=json.loads(Path('styles.json').read_text())
keys=['medium','palette','silhouette','world','camera','timing','story','sound','edit']
def signature(b):return [b.get('direction',{}).get(k,x) for k,x in zip(keys,styles[b['style']])]
def distance(a,b):return sum(i!=j for i,j in zip(a,b))/len(keys)
def propose(brief,history):
 b=brief.copy();q=b['prompt'].lower()
 if not q.strip():raise ValueError('Supply a subject')
 matches=re.search(r'(\d+)\s*[- ]?(seconds?|s\b|minutes?|min\b)',q)
 b.setdefault('seconds',int(matches[1])*(60 if matches[2].startswith('m') else 1) if matches else 30)
 if not isinstance(b['seconds'],int) or b['seconds']<1:raise ValueError('Use positive whole seconds')
 b.setdefault('aspect',next((a for a in ['9:16','16:9','1:1','21:9'] if a in q),'9:16' if 'vertical' in q else '1:1' if 'square' in q else '16:9'))
 if b['aspect'] not in ['9:16','16:9','1:1','21:9']:raise ValueError('Unsupported aspect')
 tags={'stop motion':'clay','stop-motion':'clay','product':'macro','photoreal':'macro','3d':'cinematic 3d','anima ':'anime','live-action':'live action','explainer':'motion graphics'}
 explicit=b.get('style') or next((k for k in styles if k in q),None) or next((v for k,v in tags.items() if k in q),None)
 hist=[signature(x) for x in history]
 def novelty(a):return min([distance(a,h) for h in hist] or [1])
 ranked=sorted(styles,key=lambda k:novelty(styles[k]),reverse=True)
 b['style']=explicit or ranked[0]
 if b['style'] not in styles:raise ValueError('Unknown style, supply a supported medium')
 delta=novelty(signature(b))
 alts=[a for a in ranked if a!=b['style'] and novelty(styles[a])>=.45]
 if delta<.45 and not explicit and not b.get('continuity') and alts:
    b['style']=alts.pop(0);delta=novelty(signature(b))
 b.update(signature=dict(zip(keys,signature(b))),novelty=round(delta,3),alternatives=alts[:3],review_similarity=delta<.45 and not b.get('continuity',False))
 b['status']='kinetic typesetting' if b['style']=='motion graphics' else 'needs scene authoring or footage'
 b.setdefault('audience','general');b.setdefault('language','en')
 b.setdefault('cards',[p.strip() for p in b['prompt'].split('|') if p.strip()])
 if not b['cards'] or any(not isinstance(p,str) or not p.strip() for p in b['cards']) or len(b['cards'])>24*b['seconds']:raise ValueError('Empty or overfull timeline')
 b['frames']=[round(i*b['seconds']*24/len(b['cards'])) for i in range(len(b['cards'])+1)]
 return b
def typography(b,out):
 if b['style']!='motion graphics':raise ValueError('No automatic scene builder for this style')
 if b['language']=='he' and not features.check('raqm'):raise ValueError('Install RAQM for Hebrew')
 w,h={'9:16':(720,1280),'16:9':(1280,720),'1:1':(960,960),'21:9':(1512,648)}[b['aspect']]
 command=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-s',f'{w}x{h}','-pix_fmt','rgb24','-r','24','-i','-']
 if 'audio' in b:command+=['-i',b['audio'],'-map','0:v','-map','1:a:0','-af','apad','-shortest','-c:a','aac']
 proc=sp.Popen(command+['-vcodec','libx264','-pix_fmt','yuv420p','-crf','16',str(out)],stdin=sp.PIPE)
 rtl=b['language']=='he';direction='rtl' if rtl else 'ltr'
 try:
    for j,title in enumerate(b['cards']):
        for size in range(int(min(w,h)*.16),11,-2):
            font=ImageFont.truetype('DejaVuSans-Bold.ttf',size)
            lines=['']
            for word in title.split():
                s=(lines[-1]+' '+word).strip()
                if font.getlength(s,direction=direction)>.79*w:lines.append(word)
                else:lines[-1]=s
            if len(lines)*size*1.24<h*.66 and all(font.getlength(x,direction=direction)<.81*w for x in lines):break
        else:raise ValueError('Split long copy')
        length=b['frames'][j+1]-b['frames'][j]
        for k in range(length):
            t=k/length;u=1-(1-min(1,t*4))**3
            bg,fg=b.get('colors',['#0c1721','#c5ff69'])[::(-1 if j%2 else 1)]
            im=Image.new('RGB',(w,h),bg);d=ImageDraw.Draw(im)
            for r in range(8):
                rad=(.22+r*.033+.08*t)*w;cx=w*.93;cy=h*.09
                d.ellipse((cx-rad,cy-rad,cx+rad,cy+rad),outline=fg,width=2)
            d.rectangle((.1*w,h*.887,w*(.1+.8*(k+1)/length),h*.899),fill=fg)
            for l,text in enumerate(lines):
                y=h/2+size*1.19*(l-(len(lines)-1)/2)+size*(1-u)
                d.text((w*(.9 if rtl else .1),y),text,fill=fg,font=font,direction=direction,anchor='rm' if rtl else 'lm',stroke_width=3,stroke_fill=bg)
            proc.stdin.write(im.tobytes())
 finally:proc.stdin.close();status=proc.wait()
 if status:raise RuntimeError(status)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('prompt');a.add_argument('--render',type=Path);a.add_argument('--history',type=Path,default=Path('work/history.json'));a.add_argument('--keep',action='store_true')
 args=a.parse_args();memory=args.history
 history=json.loads(memory.read_text()) if memory.exists() else json.loads(Path('history.json').read_text())
 b=propose(json.loads(Path(args.prompt[1:]).read_text()) if args.prompt.startswith('@') else {'prompt':args.prompt},history)
 print(json.dumps(b,indent=2,ensure_ascii=False))
 if args.render:
    args.render.parent.mkdir(parents=True,exist_ok=True);typography(b,args.render)
 if args.keep:
    memory.parent.mkdir(exist_ok=True,parents=True);memory.write_text(json.dumps(history+[b],indent=2,ensure_ascii=False))
