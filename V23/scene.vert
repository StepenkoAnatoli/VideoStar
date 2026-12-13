#version 330
uniform mat4 vp;
uniform sampler2D transforms;
in vec3 pos,norm,base,params;
in float idx;
out vec3 P,N,B,M,L;
void main(){
 int i=int(idx);
 mat4 model=transpose(mat4(texelFetch(transforms,ivec2(0,i),0),texelFetch(transforms,ivec2(1,i),0),texelFetch(transforms,ivec2(2,i),0),texelFetch(transforms,ivec2(3,i),0)));
 vec4 w=model*vec4(pos,1);L=pos;P=w.xyz;N=transpose(inverse(mat3(model)))*norm;B=base;M=params;
 gl_Position=vp*w;
}
