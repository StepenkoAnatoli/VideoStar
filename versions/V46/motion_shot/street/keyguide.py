from frames import *
C=json.load(open('crop.json')); S=load(False); W,H=576,1024; G=[]
def crop(im,f,w,h,fl=cv2.INTER_LINEAR,bv=0):
    x,y,hh=C[f-1]; s=im.shape[0]/1920; k=h/(hh*s); return cv2.warpAffine(im,np.float32([[k,0,w/2-x*s*k],[0,k,h/2-y*s*k]]),(w,h),flags=fl,borderMode=cv2.BORDER_REPLICATE,borderValue=bv)
if __name__=='__main__':
    for f in (1,17,33,49,65):
        bg,_=frame(S,f,1080,1920,1); sh=cv2.resize(cv2.imread(f'fig/s_{f:04d}.png',0),(1080,1920)); a,z=S.ids(S.cam(f),1080,1920); g=(a==0)&(z<20)
        dark=cv2.GaussianBlur(((sh<40)&g).astype(np.float32),(0,0),2)[...,None]; bg=bg*(1-.85*dark)
        c=cv2.imread(f'fig/c_{f:04d}.png',-1).astype(np.float32); al=c[...,3:]/255; im=(bg*(1-al)+(255*(c[...,:3]/255)**.95)*al).clip(0,255).astype('uint8'); o=crop(im,f,W,H); cv2.imwrite(f'keys/g_{f:04d}.png',o); G.append(cv2.resize(o,(360,640)))
    cv2.imwrite('/tmp/g.jpg',np.hstack(G))
    w=json.load(open('/home/claude/x/motion/paint/words.json'))
    P="Finish this Korean action manhwa picture. The street behind is already painted: keep it exactly as it is. The man is only a rough 3D figure: draw him as a finished manhwa hero in the same ink style, in exactly the same pose, size and place: the same head direction, arms, hands, fingers, legs and feet, and the same coat silhouette with the same folds and hem. He has two legs. The man: handsome young Korean, slim and athletic, messy spiky jet-black hair with bangs over the forehead, sharp jaw, narrow glowing pale violet eyes, serious look; one charcoal-black trench coat down to the knees with wide lapels, a violet upper collar turned up, two buttons at the chest and waist, open below the waist, one flap pocket on each hip, thin violet edges, violet lining, dark violet shirt with open collar; black trousers, black laced boots. Each hand has four fingers and a thumb. {} Bold black ink outlines of varying thickness, large solid black shadow shapes over half of the coat and the face, crisp hard cel shading with mauve skin shadows, bright violet-white rim light along his edges from the light behind him. No text."
    v={1:'He walks straight toward us.',17:'He walks toward us, the coat opens with the step.',33:'He steps toward us, his head turned slightly to the right side of the picture.',49:'He turns toward the right side of the picture, the coat swings out to the left, his face in three-quarter view.',65:'He strides toward the right side of the picture, his face in three-quarter view.'}
    json.dump([{"out":f"/home/claude/x/street/keys/k_{f:04d}.png","prompt":P.format(v[f]),"w":W,"h":H,"seed":21,"steps":4,"refs":[f"/home/claude/x/street/keys/g_{f:04d}.png"] } for f in (65,33,17,49)],open('j2.json','w'))
