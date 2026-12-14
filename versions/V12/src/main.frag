#version 330
uniform samplerCube studio;uniform sampler2D noiseMap;
uniform vec3 cam;uniform float time,distanceToHero;uniform int world;
in vec3 N,P,Q;flat in vec2 M;out vec4 frag;
float sat(float a){return clamp(a,0.,1.);}
float band(float a,float w){return 1.-smoothstep(w,w+max(.001,fwidth(a)),abs(a));}
void main(){
 vec3 n=normalize(N),v=normalize(cam-P),r=reflect(-v,n);
 int k=int(M.x);float g=texture(noiseMap,Q.xy*.23).r-.5,grain=texture(noiseMap,Q.xy*vec2(.08,1.2)).r-.5;
 vec3 base=vec3(.022,.041,.052);float rough=3.7;
 if(k==1){base=vec3(.16,.223,.24);rough=3.;}
 if(k==2){base=vec3(.85,.346,.124);rough=2.55;}
 if(k==3){base=vec3(.61,.42,.21);rough=2.;}
 if(k==7)base=vec3(.008,.06,.074);
 if(k==8)base=vec3(.58,.22,.15);
 if(k==9)base=vec3(.93,.5,.29);
 if(k==10)base=vec3(.38,.036,.084);
 if(k==11)base=vec3(.48,.28,.116);
 float f=pow(1.-sat(dot(v,n)),4.);
 vec3 env=textureLod(studio,r+vec3(g*.02,grain*.025,.0),rough+grain*.65).rgb;
 float key=max(0.,dot(n,normalize(vec3(-.42,-.24,.84))));
 vec3 color=base*(.105+.36*key)+mix(base,vec3(.94),f*.5+.025)*env*.39;
 color*=1.+.065*g+.18*grain;
 if(k>=4&&k<=6){
 vec3 tint=k==4?vec3(.045,.74,.85):k==5?vec3(1.,.36,.07):vec3(1.,.014,.005);
 color=mix(vec3(.012,.023,.025),tint*(1.06+.54*max(0.,n.z)),M.y);
 }
 if(k==7){
 vec2 q=abs(Q.xy);float outer=max(q.x,q.y),line=band(fract((q.x+q.y)*12.)-.5,.09);
 float tracks=step(.56,outer)*line*step(outer,.92);
 float frame=band(outer-.5,.012)+band(outer-.93,.005);
 vec2 tile=fract(q*10.)-.5;
 float grid=step(outer,.45)*(1.-smoothstep(.4,.46,max(abs(tile.x),abs(tile.y))));
 color+=vec3(.18,.89,1.)*(.42*grid+.48*tracks+1.4*frame)*(.7+.23*sin(time*3.+Q.x*4.));
 color+=vec3(.1,.62,.81)*exp(-outer*outer*2.);
 }
 if(world==0){
 float rad=length(P.xy);
 color*=.36+.52*smoothstep(-1.3,.2,P.z);
 if(P.z<.19)color*=.24+.76*smoothstep(1.24,2.39,rad);
 color+=vec3(.045,.36,.45)*exp(-1.26*rad)*smoothstep(.05,.56,P.z);
 float ring=exp(-abs(rad-2.8)*2.2);
 color+=ring*vec3(.9,.08,.012)*smoothstep(12.6,14.,time)*(.26+.17*sin(time*5.));
 if(time>16.54&&k!=6)color*=.33+.33*smoothstep(16.55,17.8,time);
 }else if(world==1&&k>=8){
 color*=.6+.4*smoothstep(-1.1,1.5,P.z);color+=vec3(.44,.084,.028)*pow(1.-abs(dot(n,v)),2.);
 }
 float far=smoothstep(distanceToHero+1.,distanceToHero+14.,distance(cam,P));
 color=mix(color,world==0?vec3(.009,.026,.045):vec3(1.07,.54,.23),far*.57);
 color=clamp((color*(2.51*color+.03))/(color*(2.43*color+.59)+.14),0.,1.);
 float shift=world==0&&time>3.75&&time<7.2?-.88*(1.-smoothstep(4.,6.,time)):0.;float coc=smoothstep(.64,3.8,abs(distance(cam,P)-distanceToHero-shift));frag=vec4(pow(color,vec3(.4545)),coc);
}
