#version 330
uniform mat4 sun;
uniform vec3 eye;
uniform float focus;
uniform float place;
uniform float time;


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
 float mist=smoothstep(.04,.44,P.y);
 if(place<.5){
    c*=vec3(1.1,.94,.84);
    c=mix(c,vec3(.18,.045,.029),.29*mist);
 }else if(place<1.5){
    float lit=smoothstep(11.72,13.91,time);
    float sparks=.5+.5*sin(19.*P.x+8.*P.z+time*1.8+sin(P.x*24.-time));
    c*=mix(vec3(.51,.69,1.),vec3(.97,.94,.84),lit);
    c=mix(c,vec3(.009,.036,.078),mist*.47);
    c+=B*vec3(.66,.36,.061)*lit*sparks;
    c+=vec3(.36,.66,.7)*pow(max(0.,dot(n,normalize(vec3(.28,.8,.21)))),3.);
    if(M.z>1.)c+=vec3(2.,1.,.04);
    if(place>1.1 && P.z<.31)c+=vec3(.23,.105,.022)*lit*max(0.,n.z);
    if(place>1.1)c*=.66+.34*lit;
 }else{
    c*=vec3(.86,.77,1.03);
    c+=vec3(.56,.16,.58)*pow(max(0.,dot(n,normalize(vec3(.3,.8,.25)))),3.);
    c=mix(c,vec3(.041,.022,.15),mist*.39);
 }
 c=c*(2.51*c+.03)/(c*(2.43*c+.59)+.14);
 frag=vec4(pow(clamp(c,0.,1.),vec3(.4545)),smoothstep(.038,.215,abs(distance(P,eye)-focus)));
}
