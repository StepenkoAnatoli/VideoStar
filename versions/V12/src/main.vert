#version 330
in vec3 pos,norm,center,size,rot;in vec2 mat;
uniform mat4 vp;
out vec3 N,P,Q;flat out vec2 M;
void main(){
 vec3 c=cos(rot),s=sin(rot);
 mat3 R=mat3(c.z,s.z,0,-s.z,c.z,0,0,0,1)*mat3(c.y,0,-s.y,0,1,0,s.y,0,c.y)*mat3(1,0,0,0,c.x,s.x,0,-s.x,c.x);
 Q=pos;P=center+R*(size*pos);N=R*(norm/size);M=mat;gl_Position=vp*vec4(P,1);
}
