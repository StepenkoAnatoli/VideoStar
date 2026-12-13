#version 330
uniform mat4 M;
in vec3 pos,normal,base,params,local;
out vec3 P,N,C,F,V;
void main(){P=pos;N=normal;C=base;F=params;V=local;gl_Position=M*vec4(pos,1);}
