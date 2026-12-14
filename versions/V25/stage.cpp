#include <algorithm>
#include <cmath>
#include <vector>
#include <cstdio>
#include <cstdlib>
#include <random>
using namespace std;
struct V{
 float x,y,z;
 V operator+(V b)const{return{x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return{x-b.x,y-b.y,z-b.z};}
 V operator*(float f)const{return{x*f,y*f,z*f};}
 float dot(V b)const{return x*b.x+y*b.y+z*b.z;}
 V turn(float a)const{return{x*cosf(a)+z*sinf(a),y,z*cosf(a)-x*sinf(a)};}
 V tilt(float a)const{return{x*cosf(a)-y*sinf(a),y*cosf(a)+x*sinf(a),z};}
 V nod(float a)const{return{x,y*cosf(a)-z*sinf(a),y*sinf(a)+z*cosf(a)};}
 V unit()const{return *this*(1/sqrtf(dot(*this)+1e-12f));}
};
V rgb(int c){return{float(c>>16),float(c>>8&255),float(c&255)};}
float sat(float a){return clamp(a,0.f,1.f);}
float smooth(float a,float b,float t){float x=sat((t-a)/(b-a));return x*x*(3-2*x);}
V mix(V a,V b,float t){return a+(b-a)*t;}
float rnd(unsigned i){i^=i>>16;i*=0x7feb352d;i^=i>>15;i*=0x846ca68b;i^=i>>16;return i*2.3283064e-10f;}
int W,H,seed,kind,place,prop,coat,scarf,temper;
float T,S,CX,CY,yaw,roll,pitch;
V origin,lamp;
struct P{V c;float z;};
vector<P> buf;
vector<V> bg;
V axis(V a){return a.tilt(roll).nod(pitch).turn(yaw);}
V pos(V a){return origin+axis(a);}
float X(float x){return W*.5f+(x-CX)*S;}
float Y(float y){return H*.5f-(y-CY)*S;}
void reset(){origin={};yaw=roll=pitch=0;}
enum{MAT,FELT,FUR,EYE,GLOW,METAL};
void oval(V o,float a,float b,float d,int col,int mat=0,float angle=0,float twist=0){
 V center=pos(o),U=axis(V{1,0,0}.tilt(angle).turn(twist)),B=axis(V{0,1,0}.tilt(angle).turn(twist)),D=axis(V{0,0,1}.turn(twist));
 V u=U*a,v=B*b,w=D*d;
 float xx=u.x*u.x+v.x*v.x+w.x*w.x,yy=u.y*u.y+v.y*v.y+w.y*w.y,xy=u.x*u.y+v.x*v.y+w.x*w.y;
 float det=xx*yy-xy*xy,rx=sqrtf(xx),ry=sqrtf(yy);
 V i=V{u.x,v.x,w.x},j=V{u.y,v.y,w.y},A=(i*yy-j*xy)*(1/det),L=(j*xx-i*xy)*(1/det);
 V N=V{u.z/(a*a),v.z/(b*b),w.z/(d*d)}.unit();
 V color=rgb(col),light=place==1?V{.62,.46,.63}:V{-.65,.52,.55};
 int x0=max(0,int(X(center.x-rx))),x1=min(W-1,int(X(center.x+rx))+1);
 for(int y=max(0,int(Y(center.y+ry)));y<=min(H-1,int(Y(center.y-ry))+1);y++){
 float dy=(H*.5f-y)/S+CY-center.y;
 for(int x=x0;x<=x1;x++){
 float dx=(x-W*.5f)/S+CX-center.x;
 V q=A*dx+L*dy;float h=1-q.dot(q);if(h<=0)continue;
 q=q+N*sqrtf(h);
 float z=center.z+q.x*u.z+q.y*v.z+q.z*w.z;
 P &p=buf[y*W+x];if(z<p.z)continue;
 V n=(U*(q.x/a)+B*(q.y/b)+D*(q.z/d)).unit();
 float key=sat(.28f+.72f*n.dot(light)),edge=1-n.z;
 V ray=lamp-V{dx+center.x,dy+center.y,z};
 float warm=sat(n.dot(ray.unit()))/(.22f+ray.dot(ray));
 float rim=edge*edge*sat(.3f+n.y+(place==1?-n.x:n.x));
 V c=color*(.46f+.63f*key)+V{9,14,30}*(1-key)+V{95,60,32}*rim+V{32,16,4}*warm;
 if(mat==EYE||mat==METAL){
 float spec=sat(n.dot(V{-.34,.44,.83}));
 c=c+V{45,63,77}*(edge*edge)+V{56,65,78}*sat(n.y)*sat(n.y)+V{215,225,230}*powf(spec,110);
 if(mat==METAL)c=c+V{115,98,60}*powf(spec,10);
 }
 if(mat==FELT||mat==FUR){
 float grain=rnd(int((q.x+2)*210)+1501*int((q.y+2)*240)+234151*int((q.z+2)*150));
 c=c*(.92f+.16f*grain);
 }
 if(mat==GLOW)c=color+V{15,23,29}*key;
 p={c,z};
 }}
 if(mat!=FUR&&mat!=FELT)return;
 // Object-space grooming. Each follicle belongs to the moving surface.
 int count=int((a*b+b*d+a*d)*(mat==FUR?76000:23000));
 for(int k=0;k<count;k++){
 float t=rnd(k+421)*2-1,r=sqrtf(1-t*t),f=rnd(k+82571)*6.283185f;
 V q={r*cosf(f),t,r*sinf(f)},n=(U*(q.x/a)+B*(q.y/b)+D*(q.z/d)).unit();
 if(n.z<-.2)continue;
 V pt=center+u*q.x+v*q.y+w*q.z;
 int x=X(pt.x),y=Y(pt.y);if(x<1||x>=W-1||y<1||y>=H-1)continue;
 P base=buf[y*W+x];if(abs(base.z-pt.z)>.033)continue;
 V dir=(n*.65f+axis({q.x*.74f+.29f*(rnd(k+22)-.5f),-.72f+.29f*(rnd(k+77)-.5f),0}))*((.45f+.65f*rnd(k+99))*(mat==FUR?.028f:.009f));
 int steps=1+int(S*max(abs(dir.x),abs(dir.y)));V c=base.c*(.91f+.18f*rnd(k+322));
 for(int l=1;l<=steps;l++){
 float m=float(l)/steps;int i=X(pt.x+m*dir.x),j=Y(pt.y+m*dir.y);if(i<0||j<0||i>=W||j>=H)break;
 auto &p=buf[j*W+i];float z=pt.z+m*dir.z;
 if(p.z<=z+.002f)p={mix(p.c,c,p.z<-5?1:.74f),z};
 }
 }
}
void stroke(V a,V b,float r,int c,int m=0){
 V diff=b-a;int len=2+sqrtf(diff.dot(diff))*1.45/r;
 for(int i=0;i<=len;i++)oval(mix(a,b,float(i)/len),r,r,r,c,m);
}
void halo(float x,float y,float r,V c){
 int k=r*S;int a=X(x),b=Y(y);
 for(int j=max(0,b-k);j<min(H,b+k);j++)for(int i=max(0,a-k);i<min(W,a+k);i++){
 float v=sat(1-((i-a)*(i-a)+(j-b)*(j-b))/float(k*k));bg[j*W+i]=bg[j*W+i]+c*(v*v*v);}
}
void scenery(){
 mt19937 gen(seed);auto R=[&](){return gen()*(1./4294967296.);};
 V high=rgb(place==1?0x101939:place==0?0x553957:0x123837),low=rgb(place==1?0x487599:place==0?0xffb368:0xcaca77);
 float move=sin(T*.37)*.12;
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
 float v=(H*.5f-y)/S+CY;
 bg[y*W+x]=mix(high,low,smooth(2.3,-.65,v));}
 halo(-.82+move,1,1.7,{68,36,9});
 auto rect=[](float x,float y,float w,float h,V c){
 for(int j=max(0,int(Y(y+h)));j<min(H,int(Y(y)));j++)
 for(int i=max(0,int(X(x)));i<min(W,int(X(x+w)));i++)bg[j*W+i]=c;};
 if(place==0){
 float train=smooth(3,12,T)*7.4-4.5;
 
 for(int i=0;i<34;i++){
 float x=i*.15-2.6+move,h=R()*1.13-.3;
 rect(x,-3,.17,h+3,rgb(0x533f55)*(.7+R()*.45));
 for(int j=0;j<9;j++)if(R()>.43)rect(x+.038,h-.08-j*.13,.052,.054,{255,173,78});}
 if(T>3){
 rect(train-4,-1.42,4,2.13,{94,33,38});
 rect(train-4,-.62,4,.073,{226,152,73});
 for(int i=0;i<6;i++)rect(train-3.88+i*.643,-.33,.52,.85,{255,188,101});
 }
 for(int i=-2;i<=2;i++){
 float x=1.46*i+.54+move*2;
 rect(x,-3,.095,6,{48,32,46});rect(x-.06,1.27,.21,.39,{50,33,40});
 rect(x-.035,1.315,.155,.275,{255,238,147});halo(x,1.45,.64,{138,62,15});}
 rect(-3,1.74,6,.22,{48,33,56});rect(-3,-.84,6,.06,{40,31,50});
 }else if(place==1){
 rect(-3,-3,6,2.56,{14,40,68});
 for(int i=0;i<240;i++)rect(-2+R()*4+.08*sin(i+T),-.44-R()*1.8,R()*.34,.02,rgb(0x3a7792)*(.4+R()));
 float x=.81+move;
 for(int i=0;i<5;i++)rect(x-.21+i*.02,-.47+i*.29,.42-i*.04,.292,rgb(i%2?0x953a3b:0xfbd19d));
 rect(x-.21,.94,.42,.08,{30,30,50});rect(x-.115,1.02,.23,.25,{255,213,93});
 rect(x-.18,1.27,.36,.07,{18,27,48});halo(x,1.12,.8,{160,75,12});
 }else if(place==3){
 high=rgb(0x292359); low=rgb(0xf6ad83);
 for(int j=0;j<H;j++)for(int i=0;i<W;i++)
 bg[j*W+i]=mix(high,low,smooth(2.4,-.91,(H*.5f-j)/S+CY));
 auto disc=[](float x,float y,float w,float h,V c){
 for(int j=max(0,int(Y(y+h)));j<min(H,int(Y(y-h)));j++){
 float dy=((H*.5f-j)/S+CY-y)/h,span=w*sqrtf(sat(1-dy*dy));
 for(int i=max(0,int(X(x-span)));i<min(W,int(X(x+span)));i++)bg[j*W+i]=c;}};
 float sun=(seed%2?-.9:.9)+move;
 disc(sun,1.41,.43,.43,{254,187,107});halo(sun,1.41,1.06,{144,60,29});
 for(int i=0;i<16;i++){
 float x=R()*4.6-2.3+.26*sin(T*.36+i),y=R()*3.2-1.9,w=.14+R()*.41;
 V haze=mix(rgb(0x755284),rgb(0xffbb94),R());
 for(int n=-2;n<=2;n++)disc(x+n*w*.33,y+.04*sin(n),w*.51,w*(.17+R()*.33),haze);
 }
 for(int i=0;i<6;i++){
 float x=R()*4-2+.09*sin(T*.48+i),y=R()*3-1.5,w=.06+R()*.12;
 disc(x,y,w,w*1.26,rgb(i%2?0xb43250:0x155b7d));
 disc(x,y,w*.49,w*1.26,rgb(0xf7ab55));rect(x-w*.25,y-w*1.83,w*.5,w*.43,rgb(0x493047));}
 }else{
 for(int i=0;i<26;i++)rect(R()*4-2+move,-3,.04+R()*.15,6,rgb(0x23443a)*(.55+R()));
 for(int i=0;i<230;i++)halo(R()*4-2+move,R()*4-2,.055+R()*.3,{29,44,9});}
 for(int i=0;i<22;i++){float x=R()*4-2+move,y=R()*4-2;halo(x,y,.11+R()*.13,{50,29,9});}
 // Diffuse the background separately so silhouettes stay sharp.
 vector<V> tmp(W*H);
 for(int k=0;k<4;k++){
 int step=k%2?W:1,len=k%2?H:W,r=S*.024;
 for(int line=0;line<(k%2?W:H);line++){
 int p=k%2?line:line*W;
 auto at=[&](int i){return bg[p+clamp(i,0,len-1)*step];};
 V sum={};for(int i=-r;i<=r;i++)sum=sum+at(i);
 for(int i=0;i<len;i++){tmp[p+i*step]=sum*(1.f/(2*r+1));sum=sum+at(i+r+1)-at(i-r);}
 }swap(bg,tmp);}
 for(int i=0;i<W*H;i++)buf[i]={bg[i],-10};
}
void actor(float look,float up,float smile,float blink,float lean,float cupping,float surprise){
 int cream=0xffe1af,dark=0x301624;
 float breath=sin(T*2.8)*.022;
 origin={lean*.38f,breath,0};
 oval({0,-1.77,0},.682,1.39,.52,place==1?0xc57825:0x1a4855,FELT);
 for(int k=0;k<3;k++)oval({0,-1.11f-.23f*k,.525},.056,.057,.035,0xc88c41,METAL);
 for(int s:{-1,1}){
 oval({s*.51f,-1.22f,.31},.215,.52,.258,place==1?0xd5902c:0x215365,FELT,s*.22);
 }
 oval({-.39,-1,.554},.153,.511,.079,scarf,FELT,-.34);
 for(int k=0;k<3;k++)oval({-.495f-.025f*k,-1.25f-k*.068f,.616},.151,.023,.028,k==1?scarf:cream,FELT,-.34);
 for(int k=0;k<3;k++)oval({0,-.765f+k*.085f,.08},.75-k*.02,.177,.57,scarf,FELT,.10-k*.092);
 origin={lean,.132f+breath+.07f*surprise,0};
 roll=-lean*.59+sin(T*1.9)*.039;pitch=-up*.27+.03;yaw=look*.44;
 float wide=.868+.035*sin(seed),tall=.792+.033*cos(seed);
 if(kind==3){
 // A radial crown grown from paired attachment points on the skull.
 for(int s:{-1,1}){
 int count=3+seed%4;
 for(int i=0;i<count;i++){
 float a=.23+1.58*i/(count-1)+.083*sin(T*3-i*.72);
 float h=.18+.24*rnd(seed+i+7);
 V root={s*.84f*sinf(a),.78f*cosf(a),-.17f};
 oval(root,.143,h,.123,i%2?coat:scarf,FELT,-s*a);
 oval(root+V{0,0,.096},.065,h*.77,.054,0xffb65a,METAL,-s*a);
 }
 }
 wide=.819+.067*rnd(seed+44);tall=.722+.12*rnd(seed+921);
 }
 if(kind!=3)for(int s:{-1,1}){
 float h=kind==0?.43:kind==1?.58:.302,ang=-s*(kind==0?.39:kind==1?.20:.06)+.086*sin(T*3+s)+s*.22*surprise;
 V root={s*(kind==1?.34f:.57f),kind==1?.81f:.598f,-.07};
 oval(root,kind==1?.208:.298,h,.18,coat,FUR,ang);
 oval(root+V{0,.021,.102},kind==1?.134:.192,h*.77,.096,0x8e4140,FELT,ang);
 oval(root+V{0,.009,.154},kind==1?.09:.143,h*.55,.064,0xf59575,FUR,ang);
 }
 oval({},wide,tall,.717,coat,FUR);
 for(int s:{-1,1}){
 oval({s*.465f,-.284,.156},.427,.326,.472,kind==0?cream:coat,FUR,.24*s);
 }
 if(kind==3){
 for(int k=-2;k<=2;k++){
 float r=.059-abs(k)*.012;
 oval({.114f*k,.466f-.035f*abs(k),.553f},r,r*1.36,.052,0xffc352,METAL,-k*.39);
 }
 }else for(int k=0;k<3;k++)oval({-.18f+k*.102f,.689f+.025f*k,.217},.098,.213,.103,coat,FUR,-.93+.19*k+.1*sin(4*T));
 for(int s:{-1,1}){
 float x=s*.367f;
 if(kind==2)oval({x,.03,.555},.277,.297,.122,0x65362d,FUR,.35*s);
 float o=(1-blink)*(.95+.12*surprise);
 float a=.16+.012*cos(seed);
 oval({x,.012,.637},a+.028,.222*o+.014,.102,dark,MAT,-s*.074);
 if(o>.09){
 oval({x,.003,.66},a+.012,.203*o,.106,0xffe9c7);
 V iris={x+.055f*look,.006f+.05f*up,.721};
 oval(iris,.145,.188*o,.092,0x361f20,EYE);
 oval(iris+V{0,-.029f*o,.034},.122,.144*o,.067,place==1?0x39858a:0xac5520,EYE);
 oval(iris+V{0,.018f*o,.065},.102,.148*o,.054,0x0e0a19,EYE);
 oval(iris+V{-.045f,.075f*o,.113},.036,.039*o,.013,0xfffdf2,GLOW);
 oval(iris+V{.068f,-.067f*o,.098},.015,.014*o,.008,0xffdfb9,GLOW);
 }
 oval({x,.287f+.073f*surprise+.031f*s*lean,.621},.114,.032,.044,dark,FELT,s*(smile*.19-.26+.15*surprise));
 oval({s*.562f,-.199,.614},.117,.055,.036,0xe78164,FELT,.21*s);
 for(int k=0;k<3;k++)oval({s*(.52f+k*.043f),-.194f+.027f*(k%2),.65},.012,.012,.009,cream);
 }
 oval({0,-.273,.648},.308,.224,.172,cream,FUR);
 oval({0,-.115,.842},.106,.072,.066,0x381521,EYE);
 if(surprise>.42)oval({0,-.317,.827},.046,.071*surprise,.021,dark);
 else for(int i=-10;i<=10;i++){float x=i*.011;oval({x,-.311f+smile*x*x*4,.825f-x*x},.013,.016,.014,dark);}
 reset();
 for(int s:{-1,1}){
 V paw={s*(.54f-.307f*cupping)+.10f*look,-1.32f+.302f*cupping,.77};
 V elbow={s*.585f,-1.48f,.39};
 V mid=mix(elbow,paw,.52);
 oval(mid,.212,.354,.259,place==1?0xdd9228:0x235564,FELT,s*(.18+.43*cupping));
 oval(mix(elbow,paw,.74),.206,.145,.205,scarf,FELT,s*(.05+.49*cupping));
 oval(paw,.185,.229,.184,coat,FUR,-s*.61);
 for(int i=-1;i<=1;i++)oval(paw+V{i*.085f,.101f-.043f*abs(i),.108},.067,.114,.073,cream,FUR,-s*.39);
 }
}
void friendProp(float flap,float size,float tilt,float sleep){
 origin=lamp;roll=tilt;yaw=sin(T*2)*.4;
 if(prop==0||prop==2){
 for(int s:{-1,1}){
 float a=.96*flap;
 for(int k=0;k<2;k++){
 float r=(k?.135:.19)*size;
 V p={s*r*cosf(a),(k?-.078f:.064f)*size,r*sinf(a)};
 oval(p,r*1.09,r*.674,.024,prop==0?(k?0xff6925:0xffca4e):(k?0x207594:0x4ae3ed),GLOW,s*(k?-.56:.52),-s*a);
 oval(p+V{0,0,.022},r*.77,r*.48,.012,prop==0?0xfff2a8:0xcefff7,GLOW,s*(k?-.56:.52),-s*a);
 }
 stroke({0,.04,0},{s*.072f,.173,.018},.009,0xffb839,GLOW);
 }
 oval({},.043,.147,.046,0xffaa33,METAL);
 }else{
 oval({},.281*size,.279*size,.26*size,0xffc54e,GLOW);
 for(int s:{-1,1}){
 oval(V{s*.107f,.01,.244}*size,.026,.059*(1-sleep)+.009,.018,0x402032,EYE,s*.15);
 oval(V{s*.16f,-.05,.208}*size,.042,.023,.02,0xff7e4b);
 }
 oval(V{0,-.049,.259}*size,.026,.019,.012,0x772f1c);
 oval(V{-.045,.233,.014}*size,.237,.107,.239,0x387086,FELT,-.24);
 oval(V{.117,.308,.01}*size,.139,.077,.101,0x346581,FELT,-.48);
 oval(V{.224,.248,.079}*size,.066,.064,.063,0xffecc3,FUR);
 }
 reset();
}
void frame(float t){
 T=t*15;auto curve=[&](float a,float b){return smooth(a,b,T);};
 if(temper==2)T=15*(t+.044*sin(6.283185*t));
 float approach=curve(.38,3.5),release=curve(7,10),back=curve(10.8,13.8);
 float catchIt=approach-release+back;
 float pulse=sin(T*(temper?5:2.7)),sign=(seed%2?1:-1);
 float x=sign*((1-catchIt)*(.95+.105*sin(T*2.56))+.11*sin(T*1.8));
 float y=-.72+(1.72+.31*sin(T*1.92))*(1-approach)+(2.04+.29*sin(T*1.6))*(release-back)+pulse*.029;
 float jump=curve(5,5.2)-curve(5.2,5.8);
 y+=jump*.125;
 if(temper==2){
 // A shy visitor tests the water twice before landing.
 float attempt=curve(.45,2.7)-curve(3.1,4.8)+curve(5.1,7.3)-curve(7.7,9.35)+curve(10.4,13.4);
 x=sign*((1-attempt)*.98+.09*sin(T*2));
 y=1.24-1.97*attempt+.076*sin(T*4.1);
 catchIt=attempt;
 }else if(prop==1){
 // Sleeping visitor wakes briefly and floats upward before settling.
 float wake=curve(5.5,7.8),settle=curve(9.5,13.6);
 x=sign*(.935*(1-approach)+.08*sin(T*1.55)+.91*(wake-settle));
 y=-.77+1.78*(1-approach)+2.18*(wake-settle)+.043*sin(T*2.7);
 catchIt=approach-wake+settle;
 }
 if(temper==3){
 // Alternate sides above the crown before choosing a landing paw.
 float leaps=1+seed%3,phase=smooth(.55,10.9,T)*leaps*3.14159265;
 catchIt=curve(10.7,14.25);
 sign=sign*(cos(phase)>0?1:-1);
 x=(seed%2?1:-1)*1.03*cos(phase)*(1-catchIt);
 y=(.49+1.03*abs(sin(phase))+.08*sin(T*4))*(1-catchIt)-.73*catchIt;
 }
 // Move around the face on a curved approach.
 float side=smooth(-.69,-.15,y)*(1-smooth(.54,1.02,y));
 if(temper==3&&T<10.7)side=0;
 x=mix(V{x,0,0},V{sign*1.01f,0,0},side).x;
 lamp={x,y,1.18f};
 float zoom=curve(0,3)*.09+(curve(3.9,4.7)-curve(6,7))*.182-(curve(7,9)-curve(11,14))*.084;
 if(temper==3)zoom=-.03+.118*curve(11,14.9);
 if(temper==2)zoom=.10*curve(11.6,14);
 S=W*(.349+zoom*smooth(.32,.96,catchIt)-(kind==1?.025:0));
 CX=x*.245;CY=.045+y*.24+(kind==1?.148:0);
 float blink=0;
 for(float k:{1.7f,3.6f,6.4f,9.7f,12.3f,14.4f})blink+=smooth(.115,0,abs(T-k));
 if(temper==1)blink=max(blink,curve(13.85,14.25));
 float surprise=.82*(1-catchIt)+jump;
 scenery();
 actor(x*.93,y*.65,catchIt*1.31-.28,blink,-x*.27+.033*pulse,.13+.87*catchIt,surprise);
 if(place==0 && prop!=1 && T>11.6){
 V hero=lamp;
 for(int s:{-1,1}){
 lamp={s*(2.18f-1.48f*curve(11.6,14.6)),.92f+.14f*sinf(T*3+s),1.23f};
 friendProp(sin(T*14+s),.64,s*.31,0);
 }
 lamp=hero;
 }
 friendProp(sin(T*(catchIt* -10+19)),.91+.06*pulse,.28*sin(T*2),curve(2,4)-curve(4.9,5.15)+curve(13,14));
}
void out(unsigned char* data){
 int offsets[16];
 for(int k=0;k<16;k++){float r=S*(k<8?.033:.107);offsets[k]=int(r*sin(k*2.37))*W+int(r*cos(k*2.37));}
 for(int i=0;i<W*H;i++){
 auto p=buf[i];int x=i%W,y=i/W;float u=float(x)/W-.5,v=float(y)/H-.5;
 float a=0;
 if(p.z>-5&&x>S*.11&&x<W-S*.11&&y>S*.11&&y<H-S*.11)
 for(int k=0;k<16;k++){float dz=buf[i+offsets[k]].z-p.z;if(dz>.014&&dz<.55)a+=min(1.f,dz*12);}
 float dx=(x-X(lamp.x))/S,dy=(y-Y(lamp.y))/S;
 float light=.035f/(.118f+dx*dx+dy*dy);
 V filtered=p.c;
 if(i>W&&i<W*H-W-1&&p.z>-3)filtered=p.c*.44f+(buf[i-1].c+buf[i+1].c+buf[i-W].c+buf[i+W].c)*.14f;
 V c=filtered*(1-.018*a)+ (prop==2?V{9,60,77}:V{83,42,5})*light;
 c=c*(1.04-.54*(u*u+v*v));
 data[i*3]=clamp(c.x,0.f,255.f);data[i*3+1]=clamp(c.y,0.f,255.f);data[i*3+2]=clamp(c.z,0.f,255.f);
 }
}
int main(int argc,char**argv){
 if(argc!=12)return 2;
 W=atoi(argv[1]);H=W*16/9;seed=atoi(argv[2]);kind=atoi(argv[3]);place=atoi(argv[4]);prop=atoi(argv[5]);coat=strtol(argv[6],0,16);scarf=strtol(argv[7],0,16);temper=atoi(argv[8]);
 buf.resize(W*H);bg.resize(W*H);vector<unsigned char> data(W*H*3);
 for(int k=atoi(argv[9]);k<atoi(argv[10]);k++){
 frame(float(k)/atoi(argv[11]));out(data.data());fwrite(data.data(),1,data.size(),stdout);
 }
}
