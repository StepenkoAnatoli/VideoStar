// Street of boxes on a ground plane. mode 0: ids and world points; mode 1: textured from painted views.
#include <math.h>
#include <string.h>
typedef struct{float m[12];float h;}Box; typedef struct{float m[12];float f;int w,h;const unsigned char*img;const float*wt;}View;
static inline float hit(const Box*b,int n,const float*o,const float*d,int*id,float tmax){float best=tmax;*id=-1;
 if(d[2]<-1e-6f){float t=-o[2]/d[2];if(t>1e-4f&&t<best){best=t;*id=0;}}
 for(int i=0;i<n;i++){const float*m=b[i].m;float h=b[i].h,t0=1e-4f,t1=best;int ok=1;
  for(int k=0;k<3;k++){float O=m[4*k]*o[0]+m[4*k+1]*o[1]+m[4*k+2]*o[2]+m[4*k+3],D=m[4*k]*d[0]+m[4*k+1]*d[1]+m[4*k+2]*d[2];
   if(fabsf(D)<1e-9f){if(fabsf(O)>h){ok=0;break;}continue;}
   float a=(-h-O)/D,c=(h-O)/D;if(a>c){float q=a;a=c;c=q;}if(a>t0)t0=a;if(c<t1)t1=c;if(t0>t1){ok=0;break;}}
  if(ok&&t0>1e-3f&&t0<best){best=t0;*id=i+1;}}
 return best;}
static inline void ray(const float*m,float f,int w,int h,float x,float y,float*d){float X=(x-w*.5f)/h/f,Y=-(y-h*.5f)/h/f;for(int k=0;k<3;k++)d[k]=m[4*k]*X+m[4*k+1]*Y-m[4*k+2];}
void ids(const Box*b,int n,const float*m,float f,int w,int h,unsigned char*out,float*z){float o[3]={m[3],m[7],m[11]};
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){float d[3];int id;ray(m,f,w,h,x+.5f,y+.5f,d);float t=hit(b,n,o,d,&id,1e4f);out[y*w+x]=id<0?255:id;z[y*w+x]=id<0?1e4f:t;}}
// out: float rgb premultiplied by coverage + alpha
void shade(const Box*b,int n,const float*m,float f,int w,int h,int ss,const View*v,int nv,float*out){float o[3]={m[3],m[7],m[11]};memset(out,0,sizeof(float)*w*h*4);float q=1.f/(ss*ss);
 #pragma omp parallel for schedule(dynamic,8)
 for(int y=0;y<h;y++)for(int x=0;x<w;x++)for(int s=0;s<ss*ss;s++){float d[3];int id;ray(m,f,w,h,x+(s%ss+.5f)/ss,y+(s/ss+.5f)/ss,d);float t=hit(b,n,o,d,&id,1e4f);
  float p[3];for(int k=0;k<3;k++)p[k]=o[k]+d[k]*t;float left=1,r=0,g=0,bl=0;
  for(int i=0;i<nv&&left>.004f;i++){const float*c=v[i].m;float e[3];for(int k=0;k<3;k++)e[k]=id<0?d[k]:p[k]-c[4*k+3];
   float X=c[0]*e[0]+c[4]*e[1]+c[8]*e[2],Y=c[1]*e[0]+c[5]*e[1]+c[9]*e[2],Z=-(c[2]*e[0]+c[6]*e[1]+c[10]*e[2]);if(Z<=1e-3f)continue;
   float u=X/Z*v[i].f*v[i].h+v[i].w*.5f-.5f,vv=-Y/Z*v[i].f*v[i].h+v[i].h*.5f-.5f;if(u<0||vv<0||u>v[i].w-1.001f||vv>v[i].h-1.001f)continue;
   float co[3]={c[3],c[7],c[11]};int id2;
   float T=hit(b,n,co,e,&id2,1e4f); if(id<0){if(id2>=0)continue;}else if(id2!=id||T<.985f)continue;
   int xi=u,yi=vv;float a=u-xi,bb=vv-yi;const unsigned char*I=v[i].img+3*(yi*v[i].w+xi);int W=3*v[i].w;float wt=v[i].wt[yi*v[i].w+xi];if(wt<=0)continue;
   float k=left*wt,c0=(1-a)*(1-bb),c1=a*(1-bb),c2=(1-a)*bb,c3=a*bb;
   r+=k*(c0*I[0]+c1*I[3]+c2*I[W]+c3*I[W+3]);g+=k*(c0*I[1]+c1*I[4]+c2*I[W+1]+c3*I[W+4]);bl+=k*(c0*I[2]+c1*I[5]+c2*I[W+2]+c3*I[W+5]);left-=k;}
  float*O=out+4*(y*w+x);O[0]+=q*r;O[1]+=q*g;O[2]+=q*bl;O[3]+=q*(1-left);}}
