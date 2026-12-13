"""Choose one of four moving camera paths per beat with a continuity cost."""

def lens(style,j,k,f,plus):
    side=-1 if j in [2,4,6] else 1
    h={'Glow':0,'Snow':1,'Fold':-1}[style]
    if j in (1,2,6):
        x=side*(1.57 if j!=6 else 1.45)
        p=(x,-.91,3.24)
        angle=-side*(.24+.085*h-.085*f)
        high=.08*h+.07
        w=[2.33,3.2,3.86,6.92][k]
        focal=[79,68,61,50][k]
        if k==3:p=(0,-.64,2.86)
    else:
        p=(0,-.8,2.82)
        angle=.2*h+.14-.23*f
        high=.13*h+.08
        w=[4.7,6.32,7.44,8.65][k]
        focal=[65,54,48,39][k]
        if j==0:
            high+=.11-.17*f
            angle+=.27*(1-f)
        if j==3:p=(0,-1.48,2.25);angle=-.18+.32*f
        if j==4:high=.19;angle=-.14+.12*f
        if j==5:p=(.06,-1.21,2.32);angle=.11-.21*f
        if j==7:
            p=(0,-.62,3.0+f*.36);angle=-.31+.47*f
            high=-.045+.1*f
            w*=1+.18*f
        if plus and j in [4,5]:angle+=.185*(j-4)
    d=(w-.32*f)*focal/24
    return p,angle,high,d,focal

def choose(costs,framing):
    # A locally cheap framing can make a later cut needlessly repetitive.
    paths=[(v,[k]) for k,v in enumerate(costs[0])]
    for j in range(1,len(costs)):
        new=[]
        for k,loss in enumerate(costs[j]):
            def penalty(prev):
                x,a,w=framing[j-1][prev];y,b,z=framing[j][k]
                return 3.6 if abs(x-y)<.65 and abs(a-b)<.21 and abs(w/z-1)<.19 else 0
            new.append(min((score+loss+penalty(seq[-1]),seq+[k]) for score,seq in paths))
        paths=new
    return min(paths)
