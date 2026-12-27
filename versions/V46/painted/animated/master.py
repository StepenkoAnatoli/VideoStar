import sys,subprocess
u=-14-float(sys.argv[1])
for e in (0,.5,1,1.5,2):
    subprocess.run(['ffmpeg','-v','error','-y','-i','mix_raw.wav','-af',f'volume={u+e}dB,aresample=192000,alimiter=limit=0.83:attack=2:release=60:level=false,aresample=48000','-c:a','pcm_s24le','mix.wav'],check=True)
    o=subprocess.run(['ffmpeg','-hide_banner','-i','mix.wav','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr; I=float(o.split('Integrated loudness:')[1].split('I:')[1].split('LUFS')[0]); print(I,o.split('Peak:')[-1].split('dBFS')[0])
    if I>-14.3: break
