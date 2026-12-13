#version 330
in vec3 pos,normal,pigment,finish;
uniform mat4 model,view;
uniform float jaw,time;
out vec3 N,P,C,F,V;
void main(){
 vec3 q=pos;
 if(finish.z< -2.5 && finish.z> -3.5){
 float a=(1.-smoothstep(-.737,-.664,q.y))*smoothstep(-.45,.22,q.z);
 q.y-=jaw*.098*a;q.z-=jaw*.016*a;
 float b=exp(-pow(abs((q.y-.15)*8.),2.))*smoothstep(-.15,.12,q.z);
 q.y+=b*.015*sin(time*3.+q.x*4.)+.042*b*exp(-pow(abs(time-10.12)*2.3,2.));
 }
 vec4 p=model*vec4(q,1.);
 gl_Position=view*p;V=pos;P=p.xyz;N=transpose(inverse(mat3(model)))*normal;
 C=pigment;F=finish;
}
