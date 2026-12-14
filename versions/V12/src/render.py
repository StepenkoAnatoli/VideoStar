from stage import draw,setup,base,out
from cut import *
from outer import plates
def layout(i,name):
 t=i/24
 if not 174<=i<387:
  image=Image.open(plates/f'{i}.bmp')
  if i<90:return budget(finish(image,i))
  if i<174 or i>=490:return finish(image,i)
  im=Image.composite(black,image,shade(0));d=ImageDraw.Draw(im)
  txt(d,510,1398,'Blocked before launch',84)
  txt(d,510,1515,'Work never started.',59,'#8ef9fa')
  return im
 im=draw(t,name)
 d=ImageDraw.Draw(im)
 for y1,y2 in [(0,358),(1596 if name=="Rack" else 1582,1920)]:
  patch=im.crop((0,y1,1080,y2))
  im.paste(Image.blend(patch,black.crop((0,y1,1080,y2)),.82),(0,y1))
 txt(d,99,144,'HOLDSHORT',32,'#fff9ea',1,'lm');txt(d,957,144,'S08   /   SIMULATION',30,'#fff9ea',0,'rm')
 txt(d,526,258,'10¢ limit' if i<326 else '1¢ over the limit',80,'#fff9ea' if i<326 else '#ff9177')
 label,color=('Work up to 6¢','#8ef9fa') if i<250 else ('Review adds up to 5¢','#ffc181') if i<326 else ('6¢ + 5¢ = 11¢','#fff9ea')
 txt(d,515,1660 if name=="Rack" else 1666,label,77,color)
 return im
def export(c,trial):
 start,end=(288,360) if trial else (0,576)
 name=c if trial else 'Holdshort-V12'
 cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-s','1080x1920','-pix_fmt','rgb24','-r','24','-i','-','-ss',str(start/24),'-i',str(out/'mix.wav'),'-t',str((end-start)/24),'-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0','-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-color_range','tv','-c:v','libx264','-threads','5','-preset','veryfast','-crf','18' if trial else '16','-c:a','aac','-b:a','192k','-movflags','+faststart',str(out/(name+'.mp4'))]
 p=sp.Popen(cmd,stdin=sp.PIPE)
 for i in range(start,end):
  im=layout(i,c)
  if trial and i==320:im.save(out/(name+'.jpg'),quality=96)
  if i%24==0:print(name,i,flush=True)
  p.stdin.write(im.tobytes())
 p.stdin.close()
 if p.wait():raise RuntimeError(name)
if __name__=='__main__':
 setup(1080)
 if sys.argv[1]=='proof':
  for n in ['Rack','Rail','Dial']:export(n,True)
 else:
  from art_gate import validate
  export(validate(out/'decisions.json')['choice'],False)
