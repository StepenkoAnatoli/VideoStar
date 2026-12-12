"""Desk instrument. One world unit is a centimetre. Motion is sampled at 24 Hz."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'V12/src'))
import machine as m
from machine import item,eye,polar,smooth
from math import *
def gear(x,y,r,z,n,phase):
    item(1,3,x,y,z,r,r,.078,phase)
    item(2,2,x,y,z,r*.23,r*.23,.13)
    for j in range(n):
        a=phase+2*pi*j/n
        item(0,3,x+r*cos(a),y+r*sin(a),z,.097,.058,.069,a)
    for j in range(6):
        a=phase+pi*j/3
        item(0,11,x+.49*r*cos(a),y+.49*r*sin(a),z,.36*r,.063,.05,a)
def angle(v):return radians(210-v*20)
def instrument(t):
    if t<3.75:
        eye((.64-.52*t/3.75,.45,.27),-.46+.116*t,.58+.16*t,12.6,5.7+.83*t)
    elif t<7.25:
        q=t-3.75
        eye((.45-q*.28,-3.16,.13),.15-.14*q,.76+.18*q,11,5.1+.8*q)
    elif t<16.625:
        u=smooth((t-7.25)/6.25)
        eye((0,-.15,.35),-.16+.16*u,1.29+.24*u,18,9.14-.48*u)
    else:
        u=smooth((t-16.625)/4)
        eye((.58*u,.08,.42),.08+.24*u,1.31-.47*u,14,8.7-1.7*u)
    item(0,0,0,0,-1.2,9,14,.32)
    for j in range(-9,10):
        item(0,1,j*1.02,0,-.91,.491,14,.04)
    for x in [-1,1]:
        item(0,11,x*3.86,0,-.4,.13,6.15,.24)
        for y in [-1,1]:
            item(2,2,x*3.57,y*5.3,-.27,.27,.27,.23)
            item(0,0,x*3.57,y*5.3,-.025,.18,.035,.024,x*y*.56)
    item(0,0,0,0,-.63,3.65,5.88,.22)
    phase=min(t,16.625)*.72
    for y in [-1,1]:
        for j in range(-2,3):
            gear(j*1.65,y*4.04,.795,-.075,24,phase if j%2==0 else -phase+pi/24)
    for r,z,k in [(3.57,.01,2),(3.47,.11,1),(3.33,.18,3),(3.25,.25,0),(3.06,.3,1),(2.97,.35,0)]:
        item(2,k,0,0,z,r,r,.06)
    for j in range(61):
        a=angle(j/5)
        large=j%5==0
        polar(0,6 if j>=50 else (3 if large else 1),2.64,a,.444,.23 if large else .095,.033 if large else .014,.026,.8)
    for j in range(12):
        a=j*pi/6
        polar(2,11,3.16,a,.32,.075,.075,.055)
    a=angle(10)
    polar(0,6,3.04,a,.56,.24,.09,.05,1)
    # The review adds only after the first sweep has settled.
    v=(6 if t<3.75 else 0)+6*smooth((t-7.25)/2.15)+5*smooth((t-10.46)/3.04)
    dt=max(0,t-13.5)
    v+=.24*exp(-5*dt)*sin(dt*20)
    a=angle(v)
    polar(0,0,.96,a,.53,1.69,.106,.04)
    polar(0,3,.96,a,.62,1.69,.073,.055)
    polar(0,6 if v>10 else 4,1.77,a,.694,.84,.038,.018,1)
    for r,z,k in [(.57,.57,0),(.49,.7,3),(.34,.78,11),(.19,.83,0)]:
        item(2,k,0,0,z,r,r,.07)
    for j in range(11):
        a=(j-5)*.2
        polar(2,4 if j<6 else 5 if j<10 else 6,1.90,-pi/2+a,.48,.095,.095,.05,float(j+1<=v+.001))
    for side in [-1,1]:
        q=smooth((t-16.25)/.375)
        item(0,2,side*(4.6-q*.98),0,.76,.67,.37,.18)
        item(0,6,side*(4.6-q*.98),0,.97,.4,.07,.03,l=q)
m.stage=m.foundry=instrument
if __name__=='__main__':
    m.setup(1080)
    for i in dict.fromkeys([0,120,195,230,325,410,*range(576)]):
        m.render(i/24,1).save(root/'work'/f'{i}.bmp')
        if i%48==0:print(i,flush=True)
