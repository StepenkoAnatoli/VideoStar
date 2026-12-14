from sample import *
from film import cues
def luma(rgb):
    a=np.array(rgb)/255
    return float(np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4)@np.array([.2126,.7152,.0722]))
def contrast(a,b):
    x,y=sorted([luma(bytes_to_list(c)) for c in (a,b)])
    return round((y+.05)/(x+.05),2)
def bytes_to_list(c):return list(bytes.fromhex(c))
def phone():
    a=read('Final')
    # Stress test insets are editorial choices. They are not platform specs.
    checks=[]
    for start,end,lines in cues:
        idx=range(int(np.ceil(start*24)),int(np.ceil(end*24)))
        roi=a[list(idx),365:406,17:237]
        mask=np.min(roi,axis=3)>186
        hits=mask.sum(axis=(1,2))
        _,y,x=np.where(mask)
        checks.append(dict(start=start,characters_per_second=round(len(' '.join(lines))/(end-start),1),min_bright_pixels=int(hits.min()),right_margin=int(269-17-x.max()),bottom_margin=int(479-365-y.max())))
    assert all(c['min_bright_pixels']>60 and c['right_margin']>=30 and c['bottom_margin']>=72 for c in checks)
    colors={k:contrast(*p) for k,p in dict(caption=('fffefa','09121f'),title=('122f3d','ffcd8c'),total=('ffc445','122f3d'),review=('b22b31','fff4d8')).items()}
    assert min(colors.values())>=4.5
    return dict(cues=checks,source_color_contrast=colors)
if __name__=='__main__':print(json.dumps(phone(),indent=2))
