#version 330
uniform vec3 eye,source;
uniform samplerCube env;
uniform sampler2D timber,baseRGB,surfaceMR;
uniform sampler2DShadow shadow;
uniform float glow,time,ambient;
in vec3 N,P,C,F,S;
out vec4 color;
vec3 film(vec3 x){
    x=max(vec3(0),x);
    return sqrt(clamp(x*(2.51*x+.03)/(x*(2.43*x+.59)+.14),0.,1.));
}
void main(){
    vec3 n=normalize(N),v=normalize(eye-P);
    if(dot(n,v)<0.) n=-n;
    float nv=dot(n,v);
    vec3 r=reflect(-v,n);
    float metal=F.x, rough=F.y;
    vec3 albedo=C;
    if(F.z<-4.){
        albedo=texture(baseRGB,C.xy).rgb;
        albedo*=albedo;
        vec3 mr=texture(surfaceMR,C.xy).rgb;
        rough=mr.g;metal=mr.b;
    }else if(F.z<-.5){
        vec3 w=texture(timber,P.xz*.21+vec2(.11,.3)).rgb;
        albedo*=w*w*2.8;
    }
    vec3 l=normalize(vec3(-3.,5.,2.7));
    float depth=S.z-.00165;
    float scene=texture(shadow,vec3(S.xy,depth));
    float ground=dot(P.xz,P.xz);
    if(F.z<0. && F.z>-4.){
        vec2 d=vec2(.0029,.0018);
        scene=.2*(scene+texture(shadow,vec3(S.xy+d,depth))+
        texture(shadow,vec3(S.xy-d,depth))+texture(shadow,vec3(S.xy+vec2(-d.y,d.x),depth))+texture(shadow,vec3(S.xy+vec2(d.y,-d.x),depth)));
        scene=mix(scene,1.,smoothstep(4.,10.,ground));
    }
    float ao=1.-.58*exp(-max(P.y,0.)*5.-dot(P.xz,P.xz)*.45);
    float key=scene*max(0.,dot(l,n));
    vec3 lit=vec3(.21,.245,.31)*(.58+.42*n.y)+key*vec3(.95,.79,.63)+vec3(.32,.44,.55)*max(0.,dot(n,vec3(.6,.45,-.62)));
    vec3 L=source-P;
    float bulb=glow*max(.0,.25+.75*dot(n,normalize(L)))/(.13+dot(L,L));
    lit+=vec3(1.,.42,.105)*bulb;
    vec3 spec=textureLod(env,r,rough*5.6).rgb;
    float strip=dot(r,normalize(vec3(1.,.6,-.8)));
    spec+=vec3(2.1,2.75,3.5)*smoothstep(.88,.985,strip);
    spec*=.42+.58*scene;
    vec3 fres=mix(vec3(.036),albedo,metal);
    fres+=pow(1.-clamp(nv,0.,1.),5.)*(1.-fres)*.61;
    vec3 x=ao*(albedo*(1.-metal)*lit+fres*spec*.81);
    if(F.z>3.4 && F.z<3.6) x+=albedo*vec3(.66,.29,.065)*glow/(.36+dot(L,L));
    else x+=albedo*max(0.,F.z)*(F.z>4.?glow:.8);
    x*=ambient;
    if(F.z<0. && F.z>-4.) x*=.45*exp(-.087*ground)*(.46+.54*smoothstep(.05,.96,ground));
    if(F.z>4.) x+=vec3(.25,.075,.01)*glow;
    color=vec4(film(x),1.);
}
