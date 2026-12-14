#version 330
in vec3 P,N,B,M,L;
out vec4 frag;
void main(){
 if(P.z<.0004)discard;
 vec3 n=normalize(N);
 vec3 c=B*(.22+max(0.,dot(n,normalize(vec3(-.4,-.7,.62))))*vec3(1.13,.92,.7)+M.z*1.85);
 frag=vec4(c/(c+.73),1.);
}
