#version 330
uniform mat4 sun;
uniform vec3 eye;
uniform float focus;
uniform float night;
uniform samplerCube studio;
uniform sampler2DShadow shadow;
in vec3 P,N,B,M,L;
out vec4 frag;
vec3 light(vec3 l,vec3 v,vec3 n,vec3 f0,vec3 power){
 vec3 h=normalize(l+v);
 float nv=max(.001,dot(n,v)),nl=max(0.,dot(n,l)),nh=max(0.,dot(n,h)),vh=max(0.,dot(v,h));
 float a=pow(M.y,4.),k=pow(M.y+1.,2.)*.125;
 float d=a/(3.14159*pow(nh*nh*(a-1.)+1.,2.));
 vec3 F=f0+(1.-f0)*pow(1.-vh,5.);
 return power*nl*((1.-M.x)*B*(1.-F)/3.14159+F*d/(4.*mix(nv,1.,k)*mix(nl,1.,k)));
}
void main(){
 vec3 n=normalize(N),v=normalize(eye-P),f=mix(vec3(.04),B,M.x);
 vec3 q=(sun*vec4(P+n*.00048,1.)).xyz*.5+.5;
 float sh=0.;
 for(int i=-1;i<=1;i+=2)for(int j=-1;j<=1;j+=2)sh+=.25*texture(shadow,q+vec3(float(i)*.00047,float(j)*.00047,-.00036));
 vec3 c=light(normalize(vec3(-5,-6,8)),v,n,f,vec3(3.95,2.87,1.96)*(.16+.84*sh));
 c+=light(normalize(vec3(5,-3,5)),v,n,f,vec3(.39,.8,1.52));
 c+=light(normalize(vec3(2,5,6)),v,n,f,vec3(4.,1.9,.52));
 c+=B*(.12+.07*n.z)*(1.-M.x)+B*M.z;
 c+=textureLod(studio,reflect(-v,n),M.y*8.).rgb*(f+(1.-f)*pow(1.-max(0.,dot(n,v)),5.));
 // Brush marks, dyed woven wool and sinuous grain in object coordinates.
 vec3 a=L*1000.;
 float hair=sin(a.z*2.7+sin(a.x*.18));
 if(M.x>.5) c*=.94+.06*hair;
 if(M.y>.6)c*=.90+.08*sin(a.x*2.)*cos(a.z*2.)+.22*pow(1.-abs(dot(n,v)),3.);
 if(M.y>.49 && M.y<.6)c*=.83+.14*sin(a.x*.73+3.*sin(a.y*.041)+1.4*sin(a.x*.31))+.03*hair;
 if(night>.5){
  vec3 delta=vec3(sign(P.x)*.1675,.09,.227)-P;
  c+=light(normalize(delta),v,n,f,vec3(1.,.45,.11)*.009/(.004+dot(delta,delta)));
  c+=B*(1.-M.x)*textureLod(studio,n,7.).rgb*.22;
  c*=mix(vec3(.91,.96,1.04),vec3(.38,.57,.79),smoothstep(.06,.27,P.y));
  if(P.z<.001){vec2 d=vec2(abs(P.x+.0585)-.0225,P.y+.008);c*=1.-.71*exp(-dot(d,d)*1850.);}
 }
 float mist=smoothstep(.04,.44,P.y);
 c=mix(c,vec3(.024,.061,.105),.62*mist);
 c=c*(2.51*c+.03)/(c*(2.43*c+.59)+.14);
 frag=vec4(pow(clamp(c,0.,1.),vec3(.4545)),smoothstep(.038,.215,abs(distance(P,eye)-focus)));
}
