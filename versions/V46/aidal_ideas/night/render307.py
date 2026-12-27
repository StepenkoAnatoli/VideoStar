import sys,subprocess,time,os
sys.path.insert(0,'/home/claude/x/ideas'); import n307 as film; os.chdir('/home/claude/x/ideas/t1')
a,b,n=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]; t=time.time(); tmp=f'seg_v/{n}.tmp.mp4'
p=subprocess.Popen(f'ffmpeg -y -v error -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 24 -i - -vf scale=out_color_matrix=bt709:out_range=tv -c:v libx264 -preset veryfast -crf 13 -pix_fmt yuv420p -g 24 -color_primaries bt709 -color_trc bt709 -colorspace bt709 {tmp}',shell=True,stdin=subprocess.PIPE)
for f in range(a,b):
    p.stdin.write(film.frame(f/24)[...,::-1].tobytes())
    if f%24==0: print(f,round(time.time()-t),flush=True)
p.stdin.close(); assert p.wait()==0; os.rename(tmp,f'seg_v/{n}.mp4'); print('done',n,round(time.time()-t),flush=True)
