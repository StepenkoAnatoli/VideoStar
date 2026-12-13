#version 330
uniform vec3 eye,source,fog;
uniform samplerCube env;
uniform sampler2D timber;
uniform sampler2DShadow shadow;
uniform float kindle,glow,ambient;uniform vec4 feet;
in vec3 N,P,C,F,S,V;
out vec4 color;
void main(){
 vec3 n=normalize(N),v=normalize(eye-P);
 if(dot(n,v)<0.) n=-n;
 float nv=max(0.,dot(v,n));
 vec3 c=C;
 if(F.z<-.5){vec3 wood=texture(timber,P.xz*.19+P.y*.06).rgb;c*=wood*wood*3.;}
 float vis=0.;for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)vis+=texture(shadow,vec3(S.xy+vec2(x,y)*.00135,S.z-.002))/9.;
 vec3 l=normalize(vec3(-3,5,2.7));
 float key=max(dot(l,n),0.)*vis;
 float rim=pow(max(0.,1.-nv),2.)*max(0.,dot(n,vec3(.8,.63,-.52)));
 vec3 d=source-P;
 float light=glow*(.32+.68*max(0.,dot(n,normalize(d))))/(.075+dot(d,d));
 vec3 radiance=vec3(.21,.28,.41)*(.8+.4*n.y)+vec3(1.12,.91,.69)*key+vec3(1.,.43,.09)*light;
 float ao=1.-.78*exp(-max(P.y,0.)*4.-dot(P.xz,P.xz)*1.75);
 vec3 result=c*radiance*(1.-F.x)*ao;
 vec3 reflection=textureLod(env,reflect(-v,n),F.y*5.9).rgb;
 vec3 f0=mix(vec3(.026),c,F.x);result+=(f0+(1.-f0)*pow(1.-nv,5.))*reflection*(.22+.58*vis)*(1.-.63*F.y); result+=vec3(.17,.29,.51)*pow(1.-nv,3.)*F.y;
 result+=vec3(.97,.63,.34)*rim*(.45+F.y);
 if(kindle>=0. && F.z>3.45)result=mix(vec3(.43,.14,.02),vec3(4.2,2.9,.67),kindle);else result+=c*max(F.z,0.);
 if(kindle>=0.)result+=kindle*vec3(.47,.195,.031)*exp(-3.9*dot(d,d));
 if(F.y>.65 && P.y>.08 && P.z> -1.8){
   float nap=sin(360.*(V.y+V.x*.44))*sin(318.*(V.x+V.z-.27*V.y));
   result*=.95+.095*nap;
 }
 float mist=smoothstep(1.2,10.,-P.z);
 result=mix(result,fog*(1.+.32*n.y),mist*.76);
 if(P.z< -1.) result*=mix(1.,.39,smoothstep(1.,2.4,-P.z));
 if(P.y<.026){
  vec2 a=P.xz-feet.xy,b=P.xz-feet.zw;
  result*=1.-.89*exp(-min(dot(a,a),dot(b,b))*6.);
 }
 vec3 x=max(result*ambient,vec3(0.));
 color=vec4(sqrt(clamp(x*(2.51*x+.03)/(x*(2.43*x+.59)+.14),0.,1.)),1.);
}
