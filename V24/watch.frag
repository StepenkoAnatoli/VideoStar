#version 330
uniform float t;
uniform vec2 size;
out vec4 color;
const vec3 gold=vec3(1,.523,.19),steel=vec3(.57,.69,.77),ink=vec3(.008,.032,.044);
const float pi=3.14159265;
float ramp(float a,float b){return smoothstep(a,b,t);}
mat2 rot(float a){return mat2(cos(a),sin(a),-sin(a),cos(a));}
float stripe(float x,float c,float w){return exp(-pow(abs((x-c)/w),4.));}
vec3 env(vec3 d){
 d.xz=rot(t*.38)*d.xz;
 return vec3(.004,.011,.019)+vec3(.68,.89,1.)*(.12*max(d.y,0.)+7.*stripe(d.x,.42,.103)*smoothstep(-.4,.4,d.y)+2.*stripe(d.y,.65,.13))
 +vec3(1.,.76,.44)*(5.*stripe(d.x,-.59,.085)+1.8*stripe(d.y,-.35,.039))+.42*stripe(d.x,.82,.13);
}
vec3 o,d,col;float best;
vec3 metal(vec3 n,vec3 c){
 vec3 r=reflect(d,n);float f=pow(clamp(1.+dot(n,d),0.,1.),5.);
 return mix(c,vec3(.91),f)*(.17+.32*max(0.,dot(n,normalize(vec3(-2,3,1))))+env(r));
}
// Nearest positive intersection with planes and walls of coaxial annuli.
void rim(float z,float h,float a,float b,vec3 c){
 float u=(z-o.z)/d.z;
 vec2 p=o.xy+d.xy*u;float r=length(p);
 if(u>0.&&u<best&&r>=a&&r<=b){
 float v=clamp((r-b+.009)/.009,0.,1.)-clamp((a+.009-r)/.009,0.,1.);
 col=metal(normalize(vec3(v*p/max(r,.0001),1.-.8*abs(v))),c)*(.93+.07*sin(1570.*r));best=u;}
 float k=dot(d.xy,d.xy),m=dot(o.xy,d.xy);
 for(int j=0;j<2;j++){
 float R=j==0?b:a;float det=m*m-k*(dot(o.xy,o.xy)-R*R);
 if(det<=0.||R==0.)continue;
 float f=j==0?1.:-1.;
 u=(-m-f*sqrt(det))/k;float w=o.z+d.z*u;
 if(u>0.&&u<best&&w<=z&&w>=z-h){
 vec2 l=normalize(o.xy+d.xy*u);float A=atan(l.y,l.x);
 col=metal(normalize(vec3(f*l+vec2(-l.y,l.x)*.19*sin(A*150.),.015)),c)*(.84+.16*sin(w*590.));best=u;}
 }}
void hand(float z,float a,float len,float w,vec3 c){
 float u=(z-o.z)/d.z;if(u>=best||u<0.)return;
 vec2 q=rot(a)*(o.xy+u*d.xy);
 if(q.y<-.16||q.y>len||abs(q.x)>w*min(1.,(len-q.y)*14.))return;
 col=metal(normalize(vec3(rot(-a)*vec2(sign(q.x)*.48,0),1)),c);
 if(q.y>.16&&q.y<len-.10&&abs(q.x)<.55*w&&w>.02)col=vec3(.68,.95,.83);
 best=u;
}
void wheel(vec2 center,float R,float z,float a){
 float u=(z-o.z)/d.z;if(u>=best||u<0.)return;
 vec2 p=(o.xy+u*d.xy-center)/R;
 float r=length(p),v=atan(p.y,p.x)+a;
 float tooth=cos(28.*v);if(r>.925+.075*smoothstep(-.25,.25,tooth))return;
 if(r<.74&&r>.24&&abs(sin(3.*v))>.136/r)return;
 col=metal(normalize(vec3(p*(.26+.35*sin(r*61.)),1.)),gold)*(.85+.15*cos(r*245.));
 if(r<.16)col=vec3(.55,.008,.05)+.45*env(reflect(d,normalize(vec3(p*6.,1.))));
 best=u;
}
vec3 world(vec3 v){
 float f=pow(max(0.,1.-length(v.xy-vec2(.26,.29))),4.);
 return vec3(.001,.005,.009)+vec3(.09,.28,.36)*f;
}
void link(vec3 center,vec3 rad,vec3 c,float bend){
 vec3 v=o-center,r=d;v.yz=rot(bend)*v.yz;r.yz=rot(bend)*r.yz;
 vec3 t1=(-rad-v)/r,t2=(rad-v)/r,lo=min(t1,t2),hi=max(t1,t2);
 float k=max(max(lo.x,lo.y),lo.z);
 if(k>0.&&k<best&&k<min(min(hi.x,hi.y),hi.z)){
 vec3 q=v+k*r;vec3 n=normalize(q-clamp(q,-rad+.014,rad-.014));n.yz=rot(-bend)*n.yz;
 col=metal(n,c)*(.86+.075*cos(q.y*500.));best=k;
 }}
void main(){
 vec2 uv=(gl_FragCoord.xy-.5*size)/size.x;
 float a=-.6+.34*t;float span=3.52;vec3 target=vec3(0);
 if(t<3.){span=4.7-1.24*ramp(0.,3.);a=-.44+.26*t;}
 else if(t<6.5){span=.88+.36*ramp(3.,6.5);target=vec3(-.31+.17*(t-3.),-.14,.28);a=.73-.38*ramp(3.,6.5);}
 else if(t<10.){span=2.99-.62*ramp(6.5,10.);a=-1.19+.45*ramp(6.5,10.);target.z=.45;}
 else if(t<13.){span=.87;target=vec3(.55,.35-.18*(t-10.),.19);a=.57+.14*(t-10.);}
 else if(t<16.){span=1.34+.57*ramp(13.,16.);a=-.52+.48*ramp(13.,16.);}
 else{span=2.66+.49*ramp(16.,20.);a=.38-.48*ramp(16.,20.);target.y=-.15;}
 float roll=.18*sin(t*.43);
 o=vec3(0,0,5.5);d=normalize(vec3(rot(roll)*uv*span,-5.5));
 o.yz=rot(.24)*o.yz;d.yz=rot(.24)*d.yz;
 o.xz=rot(a)*o.xz;d.xz=rot(a)*d.xz;o+=target;
 vec3 bg=world(normalize(vec3(uv,-1.)));col=bg;best=100.;
 float R=1.57+.035*sin(t*3.)+ramp(14.,16.)*6.;
 float b=dot(o,d),disc=b*b-dot(o,o)+R*R;
 vec3 sheen=vec3(0);float fac=0.;
 if(disc>0.&&t<15.99){
 o+=d*(-b-sqrt(disc));vec3 n=normalize(o);
 fac=(.019+.94*pow(1.+dot(d,n),5.))*(1.-ramp(14.,15.9));
 sheen=env(reflect(d,n));d=refract(d,n,mix(1./1.333,1.,ramp(14.,15.9)));
 vec3 outN=normalize(o-d*2.*dot(o,d));
 col=world(refract(d,-outN,1.333))+.045*env(reflect(d,outN));
 }
 float down=.87*(1.-ramp(2.,5.));
 rim(-.175-down,.16,0.,1.,steel);rim(-.10-down,.08,.91,1.014,gold);
 float face=.025+.72*(1.-ramp(5.9,8.8));
 float z=(face-o.z)/d.z;vec2 p=o.xy+z*d.xy;
 float r=length(p),ang=atan(p.y,p.x);
 if(z>0.&&z<best&&r<.926&&t>5.9&&r>.62*(1.-ramp(6.,8.8))){
 float rays=cos(ang*320.+r*9.);
 col=ink*(.94+.21*rays+.13*cos(r*265.)+2.8*pow(abs(sin(ang+.5*t)),6.));
 if((r>.835&&cos(ang*60.)>.93)||abs(r-.818)<.003||abs(r-.87)<.004)col=gold*.9;
 float mark=mod(ang+pi/12.,pi/6.)-pi/12.;
 if(r>.674&&r<.811&&abs(mark)<.034)col=abs(mark)<.016&&r<.785&&r>.698?vec3(.84,1.,.87):metal(normalize(vec3(-p.y,p.x,sign(mark)*.45)),gold);
 if(abs(p.x)<.097&&abs(abs(p.x)+abs(p.y-.49)-.081)<.012)col=gold;
 best=z;}
 for(int j=0;j<6;j++){
 float q=float(j)*pi/3.;vec2 c=rot(q)*vec2(.55,0);
 wheel(c,.285,-.056+.91*(1.-ramp(1.3+float(j)*.41,3.8+float(j)*.41)),(j%2==0?-t:t)*.52);}
 wheel(vec2(0),.31,-.023+.48*(1.-ramp(3.5,5.8)),-t*.64);
 float bezel=.144+1.*(1.-ramp(7.6,10.9));
 rim(bezel,.24,.88,1.,steel);rim(bezel+.014,.027,.902,.971,gold);rim(bezel+.019,.026,.872,.891,steel);
 if(t>9.8){
 float h=.067+.77*(1.-ramp(9.8,12.7));
 hand(h,-1.04,.553,.048,gold);hand(h+.023,1.04,.79,.035,gold);
 hand(h+.043,3.63+.105*floor(max(0.,t-12.)*5.)/5.,.84,.009,vec3(1,.18,.035));
 rim(h+.058,.04,0.,.062,gold);rim(h+.063,.01,0.,.031,steel);
 if(t>12.7&&best<90.)col+=.035*env(reflect(d,normalize(vec3(p*.10,1.))));
 }
 if(t>=14.){
 float near=1.-ramp(14.,16.85);
 for(int i=-1;i<=1;i+=2){
 float side=float(i);
 for(int j=0;j<9;j++){
 float f=float(j),b=.13*f;
 float y=.945+near*2.8+1.45*sin(b);
 float depth=-.116-1.45*(1.-cos(b));
 link(vec3(0,side*y,depth),vec3(.217,.089,.084),j==0?steel:gold,side*b);
 for(int l=-1;l<=1;l+=2)link(vec3(.327*float(l),side*y,depth),vec3(.102,.091,.092),steel,side*b);
 }}
 vec3 h=o-vec3(1.006+near,0.,-.04);float u=-dot(h,d);vec3 delta=h+d*u;
 if(dot(delta,delta)<.0144){
 u-=sqrt(.0144-dot(delta,delta));if(u<best){vec3 n=normalize(h+d*u);
 col=metal(n,gold)*(.75+.25*cos(atan(n.y,n.z)*32.));best=u;}}
 }
 col=mix(col,sheen,fac);
 color=vec4(pow(max(vec3(0),1.-exp(-1.37*col)),vec3(.4545)),1);
}
