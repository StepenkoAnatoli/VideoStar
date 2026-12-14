#version 330
uniform sampler2D rgb;
uniform sampler2D depth;
in vec2 uv;
out vec4 frag;
float z(vec2 u){return .012/(2.001-2.*texture(depth,u).r);}
void main(){
 vec4 base=texture(rgb,uv);
 float d=z(uv);
 vec3 bounce=vec3(0.);
 float occ=0.;
 for(int i=0;i<8;i++){
    float a=float(i)*2.39996;
    vec2 h=vec2(cos(a),sin(a)*.5625)*(.004+.005*float(i));
    float dz=d-z(uv+h);
    float opposite=d-z(uv-h);
    float v=smoothstep(.0003,.004,dz+opposite)*exp(-abs(dz)*53.);
    occ+=v;
    bounce+=texture(rgb,uv+h).rgb*v;
 }
 frag=vec4(base.rgb*(1.-.045*occ)+bounce*base.rgb*.023,base.a);
}
