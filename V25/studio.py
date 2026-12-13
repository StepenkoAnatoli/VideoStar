"""A constrained prompt director for original 3D animal vignettes."""
import argparse, hashlib, subprocess as sp, tempfile, json, re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ROOT = Path(__file__).resolve().parent
GROUPS = {
    "actor": ("fox", "rabbit bunny hare", "bear cub", "creature sprite"),
    "place": ("station train platform", "sea lighthouse ocean coast", "forest woodland woods", "sky balloons"),
    "visitor": ("butterfly moth", "moon", "bluewing morpho"),
    "acting": ("curious lively", "sleepy gentle", "shy hesitant", "playful dancing"),
}
COLORS = dict(red="b92223", teal="157277", berry="982759", green="387148",
              gold="df952b", blue="29508d", pink="c45079", purple="683974")
def plan(prompt, seed=None):
    words=set(re.findall('[a-z]+', prompt.lower()))
    digest=hashlib.sha256(prompt.encode()).digest()
    if seed is None: seed=int.from_bytes(digest[:2],'big')
    if not 0 <= seed <= 65535: raise ValueError("seed must fit 16 bits")
    choices={}
    defaults=[]
    for i,(group,options) in enumerate(GROUPS.items()):
        hits=[j for j,v in enumerate(options) if words.intersection(v.split())]
        if len(hits)>1: raise ValueError("Choose one "+group)
        if not hits:
            if group=='actor': raise ValueError("Specify fox, rabbit bear or sprite")
            defaults.append(group)
        choices[group]=hits[0] if hits else (seed+digest[i])%len(options)
    coat=(('df6322','be5125','e88940'),('ddc1a9','b3a09f','e4c091'),
          ('9a6351','864433','ae7e50'),('248b90','76539e','255fa1'))[choices['actor']][(seed//10+1)%3]
    match=re.search(r'(\w+) scarf\b',prompt.lower())
    if match and match[1] not in COLORS: raise ValueError('Unknown scarf color')
    scarf=COLORS[match[1]] if match else list(COLORS.values())[seed%len(COLORS)]
    return dict(prompt=prompt,seed=seed,**choices,coat=coat,scarf=scarf,inferred=defaults)
def render(p, dest, width=1080, seconds=15, jobs=5):
    count=24*seconds
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        exe=folder/'stage'
        sp.run(['g++','-std=c++17','-Ofast','-march=native',ROOT/'stage.cpp','-o',exe],check=True)
        def segment(k):
            path=folder/f'{k}.mp4'
            params=[p[x] for x in ('seed','actor','place','visitor','coat','scarf','acting')]
            args=[width,*params,k*count//jobs,(k+1)*count//jobs,count]
            with sp.Popen([exe,*map(str,args)],stdout=sp.PIPE) as raw:
                sp.run(['ffmpeg','-v','error','-f','rawvideo','-pixel_format','rgb24',
                    '-s',f'{width}x{width*16//9}','-r','24','-i','-','-filter_threads','1',
                    '-vf','scale=out_color_matrix=bt709,format=yuv420p','-colorspace','bt709',
                    '-color_trc','bt709','-color_primaries','bt709','-c:v','libx264','-threads','2',
                    '-crf','15','-preset','veryfast',path],stdin=raw.stdout,check=True)
                if raw.wait(): raise RuntimeError("stage failed")
            return "file '"+path.name+"'\n"
        with ThreadPoolExecutor(jobs) as pool:
            (folder/'cuts').write_text(''.join(pool.map(segment,range(jobs))))
        from score import score
        score(p,seconds,folder/'cue.wav')
        sp.run(['ffmpeg','-v','error','-f','concat','-i',folder/'cuts','-i',folder/'cue.wav',
                '-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart','-n',dest],check=True)
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('prompt')
    a.add_argument('--seed',type=int)
    a.add_argument('--render',type=Path)
    a.add_argument('--width',type=int,choices=(360,540,720,1080),default=1080)
    a.add_argument('--seconds',type=int,choices=range(5,31),default=15)
    opts=a.parse_args()
    p=plan(opts.prompt,opts.seed)
    print(json.dumps(p,indent=2),flush=True)
    if opts.render: render(p,opts.render,opts.width,opts.seconds)
