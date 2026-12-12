"""Pip, night-shift postmaster. Illustrated with articulated shapes in screen space."""
from film import *
sky='#ffcd8c';sea='#44817c';shadow='#153943';navy='#122f3d';red='#b22b31';gold='#ffc445';feather='#ef663c'
def disk(d,x,y,r,s,c,edge=None,w=5):
    d.ellipse((x-r,y-s,x+r,y+s),fill=c,outline=edge,width=w)
def background(d,t):
    disk(d,823,518,185,185,'#fff0bb')
    for j in range(3):
        x=(356*j+17*t+120)%1460-220;y=450+96*j
        for dx,r in [(-65,39),(0,68),(77,31)]:disk(d,x+dx,y-r/2,r,r*.65,cream)
        d.rounded_rectangle((x-155,y-12,x+145,y+13),12,cream)
    for k,c in enumerate(['#dfa06c','#bb7462','#497975']):
        for n in range(-1,5):
            x=n*390+85*k-14*(k+1)*sin(t*.42)
            y=629+115*k+62*sin(n*5+k)
            d.polygon([(x-355,1250),(x,y),(x+355,1250)],fill=c)
            if k==0:d.polygon([(x-60,y+105),(x,y),(x+62,y+109),(x+8,y+79),(x-18,y+105)],fill=cream)
    for x in range(0,1160,90):
        h=90+70*sin(x)
        d.rectangle((x,1100-h,x+80,1210),fill=shadow)
        for j in range(2):d.rectangle((x+13+34*j,1120-h,x+31+34*j,1147-h),fill=gold)
    for y in (826,864):
        d.line([(x,y-((x-530)/61)**2) for x in range(0,1081,10)],fill=navy,width=6)
    for n in range(5):
        x=(1000-32*t+222*n)%1210-65
        y=660+38*sin(n*3)+14*sin(t*3+n)
        for a in (-1,1):d.line((x,y,x+18*a,y-10-7*sin(5*t+n)),fill=navy,width=4)
def package(d,x,y,rev):
    d.rounded_rectangle((x-144,y-218,x+144,y),15,'#c47844',navy,8)
    d.rectangle((x-134,y-205,x+134,y-46),fill='#e8a057')
    d.rectangle((x-27,y-214,x+27,y-5),fill='#ffe3a7')
    d.line((x-139,y-154,x+139,y-154),fill=navy,width=6)
    d.rounded_rectangle((x-92,y-139,x+92,y-34),9,cream,navy,5)
    tx(d,x,y-89,'6¢',76,navy)
def bird(d,t,rev):
    look=ease((t-3.42)/.29)-ease((t-6.76)/.23)+ease((t-10.06)/.31)-ease((t-13.29)/.24)
    if rev:look+=.98*ease((t-16.14)/.3)-.6*ease((t-18.3)/.4)
    stop=ease((t-16.10)/.525)
    crouch=sin(pi*ease((t-15.72)/.7))
    x=316+17*sin(t*1.82)-28*crouch+20*stop
    y=1026+7*cos(t*3.4)+43*crouch
    for a in [-1,1]:
        u=312+65*a
        d.line((u,1101,u,1202,u+46,1202),fill=navy,width=22,joint='curve')
        disk(d,u+15,1202,49,13,navy)
    # Tail fan, torso and near wing share the moving shoulder.
    for n in range(3):
        d.polygon([(x-62,y+86),(x-258+n*22,y-35+45*n+14*sin(4*t+n)),(x-122,y+108)],fill=navy)
    disk(d,x,y,180,160,feather,navy,9)
    disk(d,x+55,y+29,112,117,cream)
    disk(d,x-112,y+5,85,112,'#c53e34',navy,7)
    for k in range(3):d.arc((x-178+28*k,y-24,x-139+28*k,y+63),10,158,fill=navy,width=6)
    d.polygon([(x-98,y-95),(x-231,y-103+19*sin(t*5)),(x-205,y-63),(x-250,y-38),(x-99,y-55)],fill='#208a87',outline=navy,width=6)
    d.rounded_rectangle((x-145,y-122,x+151,y-56),32,'#208a87',navy,7)
    h=x+31+17*look;k=y-209-20*look
    disk(d,h,k,170,155,feather,navy,9)
    disk(d,h+63,k+21,99,104,cream)
    d.polygon([(h+127,k+2),(h+229,k+28),(h+132,k+60)],fill=gold,outline=navy,width=8)
    d.line((h+148,k+31,h+214,k+28),fill=navy,width=5)
    blink=min(abs(t-a) for a in [1.67,4.94,8.81,12.52,15.68,18.69])
    eyeh=4+46*ease(blink/.105)
    disk(d,h+81,k-10,37,eyeh,'white',navy,7)
    if eyeh>32:
        disk(d,h+95,k-4-20*look,19,22,navy)
        disk(d,h+101,k-12-20*look,6,6,'white')
    d.line((h+45,k-86+22*stop,h+108,k-86+8*look+32*stop),fill=navy,width=12)
    disk(d,h-20,k-125,156,65,navy)
    d.rounded_rectangle((h-158,k-138,h+136,k-102),12,sea,navy,5)
    disk(d,h+91,k-99,114,17,navy)
    disk(d,h+17,k-148,28,28,gold,navy,4)
    d.polygon([(h+1,k-148),(h+24,k-161),(h+16,k-139)],fill=navy)
    # Signal rotates around the wrist, then settles.
    if t>15.85 and not rev:
        a=-1.64*(1-stop)-.48*stop+.09*sin(19*(t-16.625))*exp(-7*max(0,t-16.625))*stop
        u=x+187;v=y+21
        px=u-300*sin(a);py=v-300*cos(a)
        d.line((u,v,px,py),fill=navy,width=22)
        disk(d,u,v,46,47,feather,navy,7)
        disk(d,px,py,120,120,red,cream,12)
        d.rounded_rectangle((px-76,py-19,px+76,py+19),8,cream)
def Pip(i,rev=False):
    t=i/24;j=beat(i)
    im=Image.new('RGB',(1080,1920),sky)
    d=ImageDraw.Draw(im);background(d,t)
    if j==6:
        im=Image.blend(im,Image.new('RGB',im.size,navy),.93)
        close(ImageDraw.Draw(im),cream,gold)
        return im
    d.rectangle((0,1215,1080,1920),fill=navy)
    d.rectangle((0,1215,1080,1235),fill=gold)
    for x in range(30,1140,94):
        disk(d,x,1289,34,34,sea)
        disk(d,x,1289,13,13,navy)
    x=766
    package(d,x,1215,rev)
    q=ease((t-3.75)/.85)
    if q:
        y=516+476*q
        d.rounded_rectangle((x-135,y-135,x+135,y),12,sea,navy,7)
        tx(d,x,y-99,'REVIEW',37,cream)
        tx(d,x,y-45,'+5¢' if i>=251 else '?',59,cream)
    bird(d,t,rev)
    if rev:
        from finish import revision
        revision(d,i)
        return im
    branding(d,navy)
    title=['Send it?','Check the review','Work up to 6¢','Review up to 5¢','11¢ maximum','No dispatch'][j]
    tx(d,511,294,title,95,navy)
    tx(d,512,1391,['10¢ limit','10¢ limit','10¢ limit','6¢ + 5¢','1¢ over the 10¢ limit','Work never started'][j],66,gold)
    return im
