from build import *
def guide(S,V,N=1024):
    a,z=S.ids(V,N,N); o=S.shade(V,N,N,ss=2); al=np.clip(o[...,3:],0,1)
    base=np.zeros((N,N,3),np.float32); base[:]=(92,62,72); base[a==0]=(62,44,46); base[a==255]=(110,60,62)
    e=cv2.Laplacian(a.astype(np.float32),cv2.CV_32F)!=0; base[cv2.dilate(e.astype('uint8'),np.ones((3,3)))>0]=(25,15,20)
    return (o[...,:3]+base*(1-al)).astype('uint8'),al
if __name__=='__main__':
    S=Street('scene2.json'); S.add(cv2.imread('p_0001.png'),V1,feather=6); hipm=np.array(hip)
    for i in (1,17,33,49,65):
        q=S.cam(i)[:,3]-P; w=-S.cam(i)[:,2]; print(i,'side',round(float(q@r),2),'along',round(float(q@s),2),'height',round(float(q[2]),2),'yaw left',round(float(np.degrees(np.arctan2(-w@r,w@s))),1))
    c=S.cam(49)[:,3]; V2=level(np.radians(48),np.arctan(188/f),np.array([c[0],c[1],.75])); np.save('V2.npy',V2); g,al=guide(S,V2); cv2.imwrite('r2.png',g); cv2.imwrite('/tmp/g.jpg',g)
    prompt="Finish this half painted Korean action manhwa background. The right part is already painted: keep it exactly as it is, line for line. Paint the flat unfinished parts in the same drawing so the street simply continues to the left: the same row of old ruined concrete apartment buildings seen close and in the same perspective, cut by a side street that opens between two buildings and shows the glowing violet night sky and far ruins at its end; broken dark windows, barred ground floor windows, a metal door, a closed shop shutter, balconies, cables, pipes, stains and cracks, the same small rocks along the foot of the wall, the same cracked dark asphalt with puddles that mirror violet light, the same night sky with violet clouds. Strong violet-white light shines out of the side street and from the right: violet glow on edges that face right, deep blue-black shadow everywhere else. Bold black ink outlines, large solid black shadows, hard cel shading, detailed line work. No people. No text."
    json.dump([{"out":"/home/claude/x/street/p2.png","prompt":prompt,"w":1024,"h":1024,"seed":5,"steps":4,"refs":["/home/claude/x/street/r2.png"]}],open('j3.json','w'))
