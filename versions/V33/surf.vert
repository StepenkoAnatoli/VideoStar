#version 330
in vec3 pos,normal,pigment,finish;
uniform mat4 model,view,light;
out vec3 N,P,C,F,S,V;
void main(){
    vec4 p=model*vec4(pos,1.);
    gl_Position=view*p;
    V=pos;P=p.xyz;N=transpose(inverse(mat3(model)))*normal;
    C=pigment;F=finish;S=(light*p).xyz*.5+.5;
}
