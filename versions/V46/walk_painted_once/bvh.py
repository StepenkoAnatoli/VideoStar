import numpy as np,re
def load(p):
    L=open(p).read().split('MOTION'); T=L[0].split(); names=[];par=[];off=[];ch=[];st=[];i=0;cur=-1
    while i<len(T):
        t=T[i]
        if t in('ROOT','JOINT'): names.append(T[i+1]); par.append(cur); off.append(None); ch.append([]); cur=len(names)-1; i+=2
        elif t=='End': names.append('End'); par.append(cur); off.append(None); ch.append([]); cur=len(names)-1; i+=2
        elif t=='OFFSET': off[cur]=[float(x) for x in T[i+1:i+4]]; i+=4
        elif t=='CHANNELS': n=int(T[i+1]); ch[cur]=T[i+2:i+2+n]; i+=2+n
        elif t=='}': cur=par[cur]; i+=1
        else: i+=1
    m=L[1].split('\n'); ft=float(re.search(r'Frame Time:\s*([\d.]+)',L[1]).group(1)); D=np.array([[float(x) for x in l.split()] for l in m if l.strip() and l.strip()[0] in '-0123456789']); return names,par,np.array(off),ch,ft,D
def R(ax,a):
    c,s=np.cos(a),np.sin(a); o=np.zeros_like(a); e=np.ones_like(a)
    M={'X':[[e,o,o],[o,c,-s],[o,s,c]],'Y':[[c,o,s],[o,e,o],[-s,o,c]],'Z':[[c,-s,o],[s,c,o],[o,o,e]]}[ax]; return np.moveaxis(np.array(M),2,0)
def fk(p):
    n,par,off,ch,ft,D=load(p); N=len(D); P=[];G=[];k=0
    for j in range(len(n)):
        t=np.tile(off[j],(N,1)); r=np.tile(np.eye(3),(N,1,1))
        for c in ch[j]:
            v=D[:,k]; k+=1
            if c.endswith('position'): t[:,'XYZ'.index(c[0])]=v if par[j]<0 else v
            else: r=r@R(c[0],np.radians(v))
        if par[j]<0: P.append(t);G.append(r)
        else: P.append(P[par[j]]+np.einsum('nij,nj->ni',G[par[j]],t)); G.append(G[par[j]]@r)
    return n,np.array(P),np.array(G),ft
