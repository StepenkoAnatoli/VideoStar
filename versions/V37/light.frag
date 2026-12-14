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
uniform vec3 fire;
in vec3 P,N,C,F,V;out vec4 color;
float bell(float x){return exp(-x*x);}
float hash(vec2 p){vec3 u=fract(p.xyx*vec3(.133,.177,.189));u+=dot(u,u.zxy+31.);return fract(u.x*u.z+u.y);}
void main(){
 vec3 n=normalize(N),v=normalize(eye-P);
 if(dot(n,v)<0.)n=-n;
 vec3 l=normalize(vec3(4,6,5));
 float nv=max(dot(n,v),.0),nl=dot(n,l);
 float k=visibility(P,nl);
 vec3 c=C;float m=F.x,r=F.y;int id=int(F.z+.5);
 float x=abs(V.x), y=V.y,z=V.z;
 float grit=hash(floor(V.xy*500.));
 if(id==1){
 float seam=y+1.402+.36*x*x;
 if(y< -1.41-.14*min(x,1.) && !(x>3.75&&z>.48)){
 float u=y+1.47+.14*min(1.,x);
 c=vec3(.003,.031,.047)*(.72+.23*grit+.08*sin(62.*u+4.*sin(17.*V.x)));
 if(abs(u)<.025||abs(u+.084)<.008||abs(z-.416)<.032&&x>3.75){m=.8;r=.28;c=vec3(1.,.52,.1);}
 float motif=abs(u+.28+.36*abs(sin(2.9*V.x)));if(z>-.9&&x<1.09&&(motif<.012||abs(motif-.055)<.006)){c=vec3(.83,.38,.104);m=.72;} if(m<.5)r=.84;id=6;
 }else if(z>0.&&y> -1.){
 float a=bell((x-.348)*5.5)*bell((y+.2)*7.);
 c=mix(c,vec3(.8,.124,.081),.38*a);
 float b=bell((x-.31)*6.)*bell((y-.05)*12.);
 c=mix(c,vec3(.19,.04,.05),.82*b);
 float upper=-.513-.053*pow(x/.22,2.)+.017*bell((x-.074)*26.);
 float lower=-.642+.077*pow(x/.22,2.);
 float lips=smoothstep(-.012,.008,min(upper-y,y-lower));
 c=mix(c,vec3(.45,.036,.044)*(.69+.36*(1.-smoothstep(-.59,-.57,y))),lips);
 r-=.11*lips;c*=.975+.045*grit;
 }
 }
 if(id==1&&V.x< -4.45){
 float nails=min(length((V-vec3(-4.529,-5.996,1.756))*vec3(27,20,20)),length((V-vec3(-4.776,-6.25,1.559))*vec3(29,19,23)));
 c=mix(c,vec3(.74,.31,.22),.77*(1.-smoothstep(.74,1.,nails)));if(nails<.92)r=.28;
 }
 if(id==2){
 float d=length(V.xy);
 float rad=atan(V.x,V.y);
 vec3 iris=vec3(.028,.31,.284)*(.61-.46*sin(rad)+.15*sin(51.*rad));
 c=mix(iris,c,smoothstep(.055,.061,d));
 if(d<.029||d>.05&&d<.058)c=vec3(.008,.011,.015);
 }
 float rim=pow(1.-nv,3.);
 vec3 col=c*(vec3(.159,.121,.18)+.15*n.y+vec3(.075,.15,.23)*max(-n.x,0.));
 col+=direct(c,m,r,n,v,l)*vec3(4.,3.54,3.21)*(.15+.85*k);
 col+=direct(c,m,r,n,v,normalize(vec3(-.86,.29,-.61)))*vec3(5.,2.7,1.);
 if(id==1)col+=vec3(.088,.019,.012)*bell(nl*2.);
 col+=vec3(.43,.75,1.)*rim*(.08+.34*max(n.x,0.));
 vec3 delta=fire-P;
 col+=c*vec3(1.32,.489,.096)*(.22+max(0.,dot(n,normalize(delta))))/(.18+dot(delta,delta));
 if(id==1&&V.x< -4.45){
 float nails=min(length((V-vec3(-4.529,-5.996,1.756))*vec3(27,20,20)),length((V-vec3(-4.776,-6.25,1.559))*vec3(29,19,23)));
 c=mix(c,vec3(.74,.31,.22),.77*(1.-smoothstep(.74,1.,nails)));if(nails<.92)r=.28;
 }
 if(id==2){
 col+=vec3(3.)*bell(length(V.xy-vec2(.012,.01))/.011);
 col+=vec3(.7)*bell(length(V.xy+vec2(.022,.017))/.005);
 }
 if(id==4){
 float u=V.x,h=V.y;
 float edge=min(1.-u,(1.-abs(h))*.46);
 float vein=abs(sin((h+.16*sin(5.*u))*11.));
 col=mix(vec3(3.,1.45,.14),vec3(1.86,.27,.013),u);
 col*=.37+.63*smoothstep(.0,.21,vein);
 if(edge<.105)col=mix(vec3(.056,.014,.009),vec3(3.7,2.,.48),smoothstep(.76,.9,sin(32.*h))*bell((edge-.061)*48.));
 if(edge<.016)col=vec3(.86,.36,.08);
 }
 color=vec4(pow(col/(col+.73),vec3(.4545)),1.);
}
