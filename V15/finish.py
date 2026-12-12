from pipbird import *
def receipt(d,i):
    # Isolated insert, drawn at native size. The amount is a ceiling.
    t=i/24
    d.rectangle((0,0,1080,1920),fill=navy)
    for n in range(-18,26):
        x=107*n+2*i%107
        d.line((x,0,x-1430,1920),fill=shadow,width=29)
    branding(d,cream)
    tx(d,511,290,'Dispatch estimate',85,cream)
    y=442
    x=118
    d.rounded_rectangle((x+19,y+26,934,y+884),30,'#0b212c')
    d.rounded_rectangle((x,y,910,y+851),23,cream)
    for k in range(19):
        for cy in [y,y+851]:disk(d,144+k*41,cy,10,10,navy)
    for u in range(147,880,65):
        d.polygon([(u,y+33),(u+24,y+33),(u+10,y+62),(u-14,y+62)],fill=red if (u-147)%130==0 else sea)
    tx(d,514,y+136,'AIR MAIL    /    MAXIMUM COST',46,navy)
    d.line((159,y+196,871,y+196),fill=navy,width=6)
    tx(d,293,y+310,'Work',74,navy)
    tx(d,743,y+310,'6¢',120,navy)
    q=ease((i-251)/8)
    tx(d,324,y+496,'Review',74,navy)
    tx(d,743,y+496,'+5¢' if i>=251 else '?',round(115+18*sin(q*pi)),red)
    for x0 in range(160,873,34):d.line((x0,y+606,x0+18,y+606),fill=navy,width=5)
    for x0 in (118,910):disk(d,x0,y+606,32,32,navy)
    tx(d,311,y+717,'LIMIT',63,navy)
    tx(d,731,y+711,'10¢',112,navy)
    tx(d,511,1394,'Review required' if i<251 else '6¢ + 5¢ maximum',62,gold)
def revision(d,i):
    t=i/24
    if 174<=i<324:
        receipt(d,i)
        return
    branding(d,navy)
    j=beat(i)
    tx(d,511,294,['Send a 6¢ job?','Review required','','','6¢ + 5¢ = 11¢','Dispatch blocked'][j],92,navy)
    tx(d,511,1391,['10¢ limit','10¢ limit','','','1¢ over the 10¢ limit','Work never started'][j],65,gold)
    # Swing the signal up from behind the counter. Occlude it with both
    # parcels, so it never passes in front of their prices.
    if i>=376:
        q=ease((i-376)/23)
        dt=max(0,t-16.625)
        u=499+11*sin(t*1.82);v=1168-197*q
        px=602+155*q
        py=1440-835*q-26*sin(20*dt)*exp(-6*dt)
        d.line((u,v,px,py),fill=navy,width=26)
        disk(d,px,py,134,134,red,cream,12)
        d.rounded_rectangle((px-84,py-20,px+84,py+20),8,cream)
        package(d,766,1215,True)
        d.rounded_rectangle((631,857,901,992),12,sea,navy,7)
        tx(d,766,893,'REVIEW',37,cream)
        tx(d,766,947,'+5¢',59,cream)
        # A hinged wing, attached at the shoulder.
        d.line((418,1072,u,v),fill=navy,width=83)
        d.line((418,1072,u,v),fill=feather,width=68)
        disk(d,u,v,44,46,feather,navy,7)
        d.rectangle((0,1215,1080,1920),fill=navy)
        d.rectangle((0,1215,1080,1235),fill=gold)
        for x in range(30,1140,94):
            disk(d,x,1289,34,34,sea);disk(d,x,1289,13,13,navy)
        tx(d,511,1391,'1¢ over the 10¢ limit' if i<399 else 'Work never started',65,gold)
def Final(i):return Pip(i,True)
if __name__=='__main__':
    from score import score
    from direct import run
    assert run()['winner']=='Pip'
    score(2,True)
    render('Final',Final)
    render('Final',Final,False)
