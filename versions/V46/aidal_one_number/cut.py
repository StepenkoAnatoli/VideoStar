import sys,json,os,subprocess,time; sys.path.insert(0,'/home/claude/videostar/versions/V45'); os.chdir('/home/claude/x/aidal/prod')
from director import film as F,picture as P,checks as K
f=json.load(open('film.json')); t=time.time(); P.encode(f,'final',lambda s:'media/lights.mp4','out/pic.mp4'); print('V45 encode',round(time.time()-t),'s',round(os.path.getsize('out/pic.mp4')/1e6,1),'MB')
subprocess.run(['ffmpeg','-y','-v','error','-i','out/pic.mp4','-i','out/master.wav','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-shortest','out/v45.mp4'],check=True)
rep=K.run(f,'out/v45.mp4',json.load(open('out/sound.json'))); print(json.dumps(rep,indent=1)[:2500])
subprocess.run(['ffmpeg','-y','-v','error','-i','out/v45.mp4','-c:v','libx264','-preset','slow','-crf','21','-maxrate','9M','-bufsize','18M','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:a','copy','-movflags','+faststart','out/Aidal_one_number.mp4'],check=True); print('delivery',round(os.path.getsize('out/Aidal_one_number.mp4')/1e6,1),'MB')
