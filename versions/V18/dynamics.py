"""Metres, seconds, kilograms. Vertical guide with Coulomb side friction."""
import math
def release(height,impact=138,mass=.055,bounce=.23,mu=.18,normal=.075,trace=None):
    dt=1/480
    a=9.81-mu*normal/mass
    duration=math.sqrt(2*height/a)
    state=[];hits=[]
    x=height;v=0.;asleep=False
    for k in range(360*20):
        t=k*dt-impact/24+duration
        if t>=0 and not asleep:
            v-=a*dt;x+=v*dt
            if x<=0:
                hits.append((round(k*dt,5),round(-v*mass*(1+bounce),6)))
                x=0;v=-bounce*v
                if v<.07:asleep=True;v=0
        if trace is not None:trace.append(x)
        if k%20==0:state.append(x/.05)
    return state,hits
def pendulum(length=.19):
    theta=.42;v=0;data=[]
    for k in range(7200):
        if k%20==0:data.append(theta)
        t=k/480
        v+=(-9.81/length*math.sin(theta)-(.023 if t<9.5 else 6.7)*v)/480
        theta+=v/480
    return data
def ribbon(count=8):
    # Chain of constrained fabric strips under variable wind, root pinned.
    import numpy as np
    p=np.zeros((count+1,2));p[:,0]=np.arange(count+1)*.19
    last=p.copy();poses=[]
    for k in range(360*4):
        t=k/96
        vel=(p-last)*.965;last=p.copy()
        p[1:]+=vel[1:]+np.array([109+58*math.cos(3*t),-36+68*math.sin(6*t)])/96**2
        for j in range(6):
            for i in range(count):
                d=p[i+1]-p[i];err=d*(1-.19/math.hypot(*d))
                if i:p[i]+=.5*err;p[i+1]-=.5*err
                else:p[i+1]-=err
        if k%4==0:poses.append(p.copy())
    return poses
