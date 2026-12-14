import argparse,json,subprocess as sp,tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from director import plan,timing,frame,BRIEFS

ROOT=Path(__file__).resolve().parent

def render(p,dest,width=1920,seconds=18,jobs=5):
    count=24*seconds
    if dest.exists():raise FileExistsError(dest)
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        exe=folder/'stage'
        sp.run(['g++','-std=c++17','-Ofast','-march=native',ROOT/'stage.cpp','-o',exe],check=True)
        def segment(k):
            path=folder/f'{k}.mp4'
            with open(folder/f'{k}.bin','wb+') as script:
                for i in range(k*count//jobs,(k+1)*count//jobs):
                    script.write(frame(p,i/count))
                script.seek(0)
                with sp.Popen([exe,str(width),str(p['seed'])],stdin=script,stdout=sp.PIPE) as raw:
                    sp.run(['ffmpeg','-v','error','-f','rawvideo','-pixel_format','rgb24',
                        '-s',f'{width}x{width*9//16}','-r','24','-i','-','-filter_threads','1',
                        '-vf','scale=out_color_matrix=bt709,format=yuv420p','-colorspace','bt709',
                        '-color_trc','bt709','-color_primaries','bt709','-c:v','libx264','-threads','2',
                        '-crf','15','-preset','veryfast',path],stdin=raw.stdout,check=True)
                    if raw.wait():raise RuntimeError("stage failed")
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
    a.add_argument('--width',type=int,choices=(640,960,1280,1920),default=1920)
    a.add_argument('--seconds',type=int,choices=range(6,31),default=18)
    opt=a.parse_args()
    p=plan(BRIEFS.get(opt.prompt,opt.prompt),opt.seed)
    print(json.dumps(dict(p,shots=list(timing(p))),indent=2),flush=True)
    if opt.render:render(p,opt.render,opt.width,opt.seconds)
