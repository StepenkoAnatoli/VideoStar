#version 330
uniform vec3 gift;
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
 float mist=smoothstep(.04,.63,P.y);
 if(place<.5){
    float nl=max(0.,n.x);
    float m=sin(47.*L.z+4.*sin(61.*L.x))+sin(96.*L.y+2.*cos(120.*L.z))+cos(125.*L.x);
    float maria=smoothstep(.35,1.8,m+sin(330.*L.y)*.3);
    float grain=fract(sin(dot(floor(L*2660.),vec3(2.,8.,25.)))*145.1);
    c=B*(vec3(.023,.039,.087)+vec3(1.44,1.29,1.18)*pow(nl,.68)*(.86+.24*grain-.36*maria))+B*M.z;
 }else if(place<1.5){
    c*=vec3(1.06,1.00,.93);
    c+=vec3(.31,.75,.84)*pow(max(0.,dot(n,normalize(vec3(.41,.6,.11)))),4.);
    c+=B*vec3(.065,.135,.135);
 }else{
    c*=vec3(.51,.64,.92);
    c=mix(c,vec3(.024,.087,.164),mist*.72);
    vec3 d=gift-P;
    c+=B*vec3(1.56,.79,.123)*.002*max(0.,dot(n,normalize(d)))/(.00038+dot(d,d));
    c+=vec3(.24,.34,.81)*pow(max(0.,dot(n,normalize(vec3(-.43,.8,.11)))),5.);
    if(M.z>1.)c+=vec3(1.7,.64,.15);
    if(place>2.1){
       float pulse=max(max(0.,1.-abs(time-8.42)*5.),max(0.,1.-abs(time-9.08)*5.));
       float answer=max(max(0.,1.-abs(time-9.99)*5.),max(0.,1.-abs(time-10.53)*5.));
       c*=mix(vec3(.52,.59,.72),vec3(.88,.9,1.),smoothstep(0.,.081,P.z));
       c+=vec3(1.,.58,.16)*pulse*.0012/(.00019+dot(d,d));
       c+=vec3(1.,.60,.22)*answer*smoothstep(.06,.18,P.x)*.32;
       float fuzz=fract(sin(dot(floor(L*3800.),vec3(2.,8.,25.)))*145.1);
       if(M.y>.32)c*=.945+.105*fuzz;
    }
    c*=.95+.05*sin(time*3.);
 }
 c=c*(2.51*c+.03)/(c*(2.43*c+.59)+.14);
 frag=vec4(pow(clamp(c,0.,1.),vec3(.4545)),place<.5?0.:smoothstep(.032,.195,abs(distance(P,eye)-focus)));
}
