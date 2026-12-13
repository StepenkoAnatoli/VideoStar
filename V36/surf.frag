#version 330
uniform vec3 eye;
uniform mat4 light;
uniform sampler2DShadow shadow;
float visibility(vec3 p,float nl){
 vec3 q=(light*vec4(p,1.)).xyz*.5+.5;
 if(any(greaterThan(abs(q-.5),vec3(.498))))return 1.;
 float sum=0.;
 for(int x=-1;x<2;x++)for(int y=-1;y<2;y++)
 sum+=texture(shadow,vec3(q.xy+vec2(x,y)*.00112,q.z-.00055-.0011*(1.-nl)));
 return sum/9.;
}
vec3 direct(vec3 base,float metal,float rough,vec3 n,vec3 v,vec3 l){
 vec3 h=normalize(v+l);
 float nl=max(dot(n,l),.0001),nv=max(dot(n,v),.0001);
 float nh=max(dot(n,h),0.),vh=clamp(dot(v,h),0.,1.);
 float a2=rough*rough*rough*rough;
 float f=nh*nh*(a2-1.)+1.;
 float D=a2/(3.14159*f*f);
 float G=.5/(nl*sqrt(nv*nv*(1.-a2)+a2)+nv*sqrt(nl*nl*(1.-a2)+a2));
 vec3 f0=mix(vec3(.018),base,metal);
 vec3 F=f0+(1.-f0)*pow(1.-vh,5.);
 return nl*((1.-F)*(1.-metal)*base/3.14159+D*G*F);
}
uniform samplerCube env;
uniform sampler2D screen;
uniform int style;
uniform float time;
in vec3 N,P,C,F,V;
out vec4 color;
float hash(vec2 x){vec3 a=fract(x.xyx*vec3(.1031,.103,.0973));a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
float bell(float x){return exp(-x*x);}
void main(){
 if(F.z< -6.5){
   vec2 uv=vec2(.5+.5*V.x,.5-.5*V.y);
   vec3 rgb=texture(screen,uv).rgb;
   float glint=bell((uv.x-.15-.056*time-.04*uv.y)*21.);
   color=vec4(rgb*(.973+.027*sin(uv.y*3100.))+.025*glint+.009,1.);return;
 }
 vec3 n=normalize(N),v=normalize(eye-P);
 if(dot(n,v)<0.)n=-n;
 float nv=clamp(dot(v,n),0.,1.);
 if(style==2 && F.z< -1.8 && F.z> -2.2){float fog=nv*.29*clamp((5.64-P.y)*.53,0.,1.);if(hash(gl_FragCoord.xy)>fog)discard;}
 float grit=hash(floor((V.xy+V.z*.48)*419.));
 vec3 c=C;
 float rim=pow(1.-nv,3.);
 vec3 l=normalize(vec3(-.84,.48,.64));
 float k=dot(l,n);
 vec3 h=normalize(l+v);
 if(style==1){
 if(F.z< -3.){float u=smoothstep(-3.8,5.,P.y);color=vec4(mix(vec3(1.,.71,.39),vec3(.37,.21,.59),u),1.);return;}
 vec3 x=c*(k>.25?vec3(1.12,1.,1.):k>-.27?vec3(.79,.52,.72):vec3(.32,.16,.36));
 if(F.z>=0.){x+=vec3(.2,.56,.91)*step(nv,.29)*step(.1,n.x);if(nv<.102)x*=.064;}
 if(F.z<-.5)x=c;
 if(F.z>0.)x+=c*F.z;
 color=vec4(sqrt(x),1.);return;
 }
 bool skin=F.z< -2.5 && F.z> -3.5;
 float spec=pow(max(0.,dot(h,n)),skin?42.:70.);
 if(skin){
 float lips=bell((V.y+.691)*24.)*bell(V.x*4.7)*smoothstep(.22,.315,V.z);
 c=mix(c,vec3(.34,.057,.047),lips*.87);
 float beard=smoothstep(.69,.82,-V.y+abs(V.x)*.33)*smoothstep(-.76,-.22,V.z);
 c*=1.-beard*(.36+.26*step(.67,grit));
 c*=.89+.22*grit;
 c*=1.-.59*bell((abs(V.x)-.31)*5.6)*bell(V.y*6.);
 c*=1.-.47*bell((V.y+.445)*30.)*bell(V.x*6.);
 }
 vec3 envcol=textureLod(env,reflect(-v,n),F.y*5.8).rgb;
 float m=F.x,r=clamp(F.y+.046*(grit-.5)+(skin?.31:0.),.235,.94);
 float vis=.18+.82*visibility(P,max(k,0.));
 vec3 mainLight=style==0?vec3(1.48,3.36,4.45):vec3(6.3,4.5,2.76);
 vec3 side=style==0?vec3(1.34,.48,.25):vec3(1.22,2.74,4.71);
 vec3 x=direct(c,m,r,n,v,l)*mainLight*vis;
 x+=direct(c,m,r,n,v,normalize(vec3(.92,.26,-.54)))*side;
 vec3 f0=mix(vec3(.017),c,m);
 x+=envcol*(f0+(max(vec3(1.-r),f0)-f0)*pow(1.-nv,5.))*(.27+.48*vis);
 x+=c*(1.-m)*(style==0?vec3(.06,.097,.16):vec3(.13,.137,.21));
 if(skin)x+=vec3(.16,.068,.048)*c*max(.0,.6-k)*max(0.,n.x);
 if(style==0 && F.y>.6)x*=.32;
 if(F.z>0.)x+=c*F.z;
 if(skin)x*=.47+.53*smoothstep(-1.21,-.14,V.y);
 if(style==2 && abs(F.z+1.)<.01)x*=.058+.49*nv;
 if(F.z< -4.5)x=c;
 x=max(vec3(0.),x);
 color=vec4(sqrt(clamp(x*(2.51*x+.03)/(x*(2.43*x+.59)+.14),0.,1.)),1.);
}
