#version 330
uniform vec3 eye;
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
 float grit=hash(floor((V.xy+V.z*.48)*419.));
 vec3 c=C;
 float rim=pow(1.-nv,3.);
 vec3 l=normalize(vec3(-.84,.48,.64));
 float k=dot(l,n);
 vec3 h=normalize(l+v);
 if(style==1){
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
 vec3 fill=style==0?vec3(.035,.048,.079):vec3(.13,.16,.17);
 vec3 light=style==0?vec3(.31,.78,1.01):vec3(1.75,1.14,.68);
 vec3 bounce=style==0?vec3(1.,.21,.046):vec3(.21,.52,.74);
 float side=max(0.,dot(n,normalize(vec3(.91,.24,-.5))));
 vec3 x=c*(fill+light*max(0.,(k+.14)/1.14)+bounce*side*1.6)*(1.-F.x);
 x+=mix(vec3(.009),c,F.x)*envcol*(.37+grit*.24)+bounce*rim*side*.93;
 x+=spec*light*(skin?.045:.14)*(1.-F.y)*(.55+.6*grit);
 if(style==0)x+=vec3(.06,.24,.39)*pow(1.-nv,2.)*max(0.,-n.x);
 if(F.z>0.)x+=c*F.z;
 if(skin){x*=.34+.62*smoothstep(-.65,.2,V.z); x*=.43+.57*smoothstep(.01,.18,abs(V.y-.07-.15*V.x));x*=.37+.63*smoothstep(-1.2,-.28,V.y);x*=1.-.47*smoothstep(.23,.56,V.y);}else if(style==0 && F.y>.59)x*=.19;
 if(F.z< -4.5)x=c;
 x=max(vec3(0.),x);
 color=vec4(sqrt(clamp(x*(2.51*x+.03)/(x*(2.43*x+.59)+.14),0.,1.)),1.);
}
