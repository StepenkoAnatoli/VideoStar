#version 330
in vec2 uv;out vec4 col;uniform float time;
float hash(vec2 v){vec3 a=fract(v.xyx*vec3(.1031,.103,.0973));a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
void main(){
 float x=uv.x+time*.013;
 float a=sin(29.*x+uv.y)*.5+.5;
 vec3 rgb=mix(vec3(.017,.019,.062),vec3(.021,.27,.32),uv.y*.7+.3*a);
 rgb+=vec3(.48,.216,.087)*exp(-length(uv-vec2(.08,.68))*3.);
 for(int i=0;i<4;i++){
  vec2 q=vec2(x+.008*time*float(i),uv.y-.012*time)*vec2(1,1.25)*(5.+3.*float(i));
  vec2 tile=floor(q);
  float u=hash(tile+float(i));
  vec2 p=fract(q)-.25-.5*vec2(hash(tile.xx+tile.y*.45),hash(tile*3.81));
  float d=length(p)*(.8+.6*u);
  rgb+=mix(vec3(.21,.47,.65),vec3(1.,.64,.22),smoothstep(.62,.78,u))*max(0.,u-.68)*(1.-smoothstep(.17,.25,length(p)))*(.38*exp(-d*d*7.)+.57*(1.-smoothstep(.09,.24,d)));
 }
 col=vec4(rgb,1);
}
