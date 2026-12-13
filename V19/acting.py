cuts=[0,35,82,131,180,211,255,303,360]
def mouth(t,take):
    # Blend neighbouring phones, preserve short bilabial closures.
    targets=[]
    for ph,a,b in take['phones']:
        q=t+.031
        weight=max(0,1-max(a-q,0,q-b)/.052)
        if not weight:continue
        if ph in ('p','b','m') and a<=q<b:return (0,0)
        rounded=ph in ('uw','ow','w','oy','uh','ao')
        opening=.93 if ph in ('aa','ae','ay','aw','ah') else .68 if ph in ('eh','iy','er','ey','ih','ax') or rounded else .08 if ph in ('f','v','s','z','p','b','m') else .31
        targets.append((weight,opening,float(rounded)))
    total=max(1,sum(x[0] for x in targets))
    return tuple(sum(x[0]*x[i] for x in targets)/total for i in (1,2))
