import machine as m
from machine import base,out,render
from PIL import ImageDraw,ImageFont,Image,ImageFilter,ImageChops
from functools import lru_cache
import subprocess as sp,sys,time,os,json
import numpy as np
@lru_cache(None)
def face(sz,b=1):
 return ImageFont.truetype(str(base/'font'/('SpaceGrotesk_700Bold.ttf' if b else 'SpaceGrotesk_400Regular.ttf')),sz)
def txt(d,x,y,t,size=60,color='#fff9ea',b=1,anchor='mm'):
 while d.textlength(t,font=face(size,b))>865:size-=1
 d.text((x,y),t,font=face(size,b),anchor=anchor,fill=color)
@lru_cache(None)
def shade(mode):
 y=np.linspace(0,1,1920)
 q=np.maximum(np.clip((.275-y)*4.4,0,1),np.clip((y-.59)*3.25,0,1)) if mode==0 else np.ones_like(y)*.84
 return Image.fromarray((np.repeat(q[:,None],1080,1)*228).astype('uint8'))
black=Image.new('RGB',(1080,1920),'#030b13')
def finish(image,i):
 t=i/24;im=Image.composite(black,image,shade(int(i>=490)))
 d=ImageDraw.Draw(im);ice='#8ef9fa';fire='#ffb071';stop='#ff8769'
 if i<490:
  txt(d,94,170,'HOLDSHORT',33,'#f5f7ee',1,'lm');txt(d,954,170,'S08   /   SIMULATION',29,'#f5f7ee',0,'rm')
 if i<90:
  txt(d,514,1414,'Why stop a 6¢ job?',95)
  txt(d,514,1532,'10¢ available',56,ice)
 elif i<174:
  txt(d,510,1480,'It needs a review.',76)
 elif i<322:
  n=sum(t>=7.30+.4*k for k in range(6))+sum(t>=10.55+.52*k for k in range(5))
  col=ice if i<250 else fire if n<=10 else stop
  label='WORK' if i<250 else 'WORK  +  REVIEW'
  txt(d,512,1375,label,36,col)
  txt(d,512,1492,f'{n}¢  /  10¢',104)
 elif i<387:
  d.rounded_rectangle((151,1298,873,1580),36,fill="#08151f")
  txt(d,513,1380,'6¢  +  5¢  =  11¢',91)
  txt(d,513,1503,'One cent over.',63,stop)
 elif i<445:
  txt(d,511,1400,'Route blocked',91)
  txt(d,512,1511,'Before dispatch',47,fire,0)
 else:
  if i<490:
   im=Image.composite(black,image,shade(1));d=ImageDraw.Draw(im)
   txt(d,514,715,'S08   /   GATE 4',54,fire)
   txt(d,514,906,'11¢ exceeds 10¢',98)
   txt(d,514,1040,'Cost check failed',55,ice,0)
   return im
  txt(d,514,536,'Holdshort',126)
  txt(d,514,706,'LOCAL DECISION TESTS',41,ice)
  txt(d,514,854,'94 / 94 passed',94)
  txt(d,514,964,'57 fixture IDs   ·   b094c7a',44,'#eef3f1',0)
  txt(d,514,1250,'github.com/StepenkoAnatoli/Holdshort',50)
  txt(d,514,1340,'tests/holdshort_decisions.py',47,fire,0)
 return im
def budget(im):
 d=ImageDraw.Draw(im)
 d.rounded_rectangle((196,1475,832,1604),radius=24,fill='#051620')
 txt(d,514,1535,'10¢ available',82,'#8ef9fa')
 return im
