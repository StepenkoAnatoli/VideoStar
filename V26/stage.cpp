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
int W,H,seed,place; float view, elevation, power;
float T,S,CX,CY,yaw,roll,pitch;
V origin,lamp;
struct P{V c;float z;};
vector<P> buf;
vector<V> bg;
V axis(V a){return a.tilt(roll).nod(pitch).turn(yaw).turn(view).nod(elevation);}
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
 float warm=power*sat(n.dot(ray.unit()))/(.22f+ray.dot(ray));
 float rim=edge*edge*sat(.3f+n.y+(place==1?-n.x:n.x));
 V c=color*(.34f+.79f*key)+V{9,14,30}*(1-key)+V{132,94,57}*rim+V{59,32,8}*warm;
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
 if(z<-1)c=mix(c,place==1?V{190,89,92}:V{58,78,94},sat((-z-1)*.39));
 p={c,z};
 }}
 if(mat!=FUR&&mat!=FELT)return;
 // Object-space grooming. Each follicle belongs to the moving surface.
 int count=int((a*b+b*d+a*d)*(mat==FUR?57000:8500));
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
// Background planes use different camera offsets for parallax.
void landscape(float cx,float cy,float span,float mood){
 V top[]={rgb(0x071629),rgb(0x633761),rgb(0x1887a2)};
 V low[]={rgb(0xf09542),rgb(0xffc078),rgb(0x090e30)};
 V mist[]={rgb(0x344244),rgb(0x96465a),rgb(0x152752)};
 bool sea=place==2;
 for(int x=0;x<W;x++){
 float a=(x-W*.5f)/S,wx=a+cx*.24-view*2;
 float ridge[4];
 for(int k=0;k<4;k++){
 float u=a+cx*(.19+.112*k)-view*(2-.37*k)+seed*.26;
 float crest=.38*sin(u*1.6+k)+.13*sin(u*4.6)+.09*sin(8*u+k);
 ridge[k]=1.26-k*.45+crest;
 if(place==0)ridge[k]+=.7*powf(abs(cos(u*1.67+k)),16);
 if(sea)ridge[k]=.06-.36*k+.56*cos(u*.81+k)+.41*powf(abs(sin(u*2.1+k)),6);
 }
 float sunx=wx-1.64;
 float rays=powf(sat(.5+.5*sin(wx*5+T*.4)),4);
 for(int y=0;y<H;y++){
 float h=(H*.5f-y)/S+cy*.35+elevation;
 V c=mix(low[place],top[place],sat((h+.55)*.26));
 float r=sunx*sunx+(h-1.72)*(h-1.72);
 if(!sea)c=c+V{86,62,18}*(.65f/(r+.32f)+smooth(.35,.33,r));
 else c=c+V{25,89,99}*(sat((h+.66f)*.33f)*(.56f+rays*.38f));
 for(int k=0;k<4;k++)c=mix(c,mist[place]*(1.34-.215*k),smooth(ridge[k]+.085,ridge[k]-.085,h)*.71);
 float ground=(H*.5f-y)/S+cy;
 if(!sea&&ground<.02){
 float depth=-ground;
 float sand=.027*sin(ground*170+sin(wx*3))+.032*sin(ground*21+wx*4);
 c=mix(c,mist[place]*(1.1+sat(depth)*.56+sand)+V{40,16,4},smooth(.02,-.04,ground));
 }
 buf[y*W+x]={c*(.74+.26*mood),-10};
 }}
}
void finish(unsigned char* data,float fade,float mood){
 int offsets[12];
 for(int k=0;k<12;k++){float r=S*(k<6?.027:.088);offsets[k]=int(r*sin(k*2.4))*W+int(r*cos(k*2.4));}
 for(int i=0;i<W*H;i++){
 auto p=buf[i];int x=i%W,y=i/W;float u=float(x)/W-.5,v=float(y)/H-.5;
 float a=0;
 if(p.z>-5&&x>S*.095&&x<W-S*.095&&y>S*.095&&y<H-S*.095)
 for(int k=0;k<12;k++){float dz=buf[i+offsets[k]].z-p.z;if(dz>.012&&dz<.48)a+=min(1.f,dz*16);}
 float dx=(x-X(lamp.x))/S,dy=(y-Y(lamp.y))/S;
 float light=power*.053f/(.102f+dx*dx+dy*dy);
 V filtered=p.c;
 if(i>W&&i<W*H-W-1&&p.z>-3)filtered=p.c*.44f+(buf[i-1].c+buf[i+1].c+buf[i-W].c+buf[i+W].c)*.14f;
 V c=filtered*(1-.024*a)+(place==2?V{32,145,195}:V{194,111,26})*light;
 c=c*(1.09-.84*(u*u+v*v))*fade+V{3,4,10}*(1-mood);
 data[i*3]=clamp(c.x,0.f,255.f);data[i*3+1]=clamp(c.y,0.f,255.f);data[i*3+2]=clamp(c.z,0.f,255.f);
 }
}
int main(int argc,char**argv){
 if(argc!=3)return 2;
 W=atoi(argv[1]);H=W*9/16;seed=atoi(argv[2]);buf.resize(W*H);
 vector<unsigned char> data(W*H*3);
 float f[14];
 while(fread(f,4,14,stdin)==14){
 T=f[0];place=f[1];CX=CY=0;S=W/f[4];view=f[5];elevation=f[6];
 V eye={f[2],f[3],0};
 auto cam=[&](V v){return (v-eye).turn(view).nod(elevation);};
 lamp=cam({f[7],f[8],f[9]});power=f[10];
 landscape(eye.x,eye.y,f[4],f[11]);
 for(int i=0;i<int(f[13]);i++){
 float q[15];if(fread(q,4,15,stdin)!=15)return 3;
 origin=cam({q[0],q[1],q[2]});yaw=q[3];roll=q[4];pitch=q[5];
 V o={q[6],q[7],q[8]};
 if(q[13]<0){
 V pt=pos(o);int r=S*q[9],h=S*q[10];
 for(int y=max(0,int(Y(pt.y))-h);y<min(H,int(Y(pt.y))+h);y++)
 for(int x=max(0,int(X(pt.x))-r);x<min(W,int(X(pt.x))+r);x++){
 float u=(x-X(pt.x))/r,v=(y-Y(pt.y))/h;
 auto &p=buf[y*W+x];if(p.z<-5)p.c=p.c*(1-.82f*sat(1-u*u-v*v));}
 }else oval(o,q[9],q[10],q[11],int(q[12]),int(q[13]),q[14]);
 }
 finish(data.data(),f[12],f[11]);fwrite(data.data(),1,data.size(),stdout);
 }
}
