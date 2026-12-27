// Every light is one number. Two poses per light, blended with its own delay; added up in linear light.
#include <math.h>
#include <stdint.h>
#include <string.h>
#include <omp.h>
static inline uint32_t h32(uint32_t x){x^=x>>16;x*=0x7feb352dU;x^=x>>15;x*=0x846ca68bU;x^=x>>16;return x;}
static inline float u01(uint32_t h){return (h>>8)*(1.f/16777216.f);}
// A,B: n*3 positions. CA,CB: n*4 colour + group. GA,GB: gain of each group. cam: right,up,back,pos rows
void lights(long n0,long n1,const float*A,const float*B,const uint8_t*CA,const uint8_t*CB,const float*GA,const float*GB,float t,float spread,float swirl,float time,
            const float*cam,float f,int w,int h,float focus,float aper,float maxr,float power,float*out){
 #pragma omp parallel
 {int T=omp_get_thread_num();float*O=out+(long)T*w*h*3;
 #pragma omp for schedule(static)
 for(long i=n0;i<n1;i++){uint32_t H=h32((uint32_t)i+77u);float r1=u01(H),r2=u01(h32(H+1)),r3=u01(h32(H+2));
  float e=0; if(t>0){e=(t-r1*spread)/(1.f-spread);e=e<0?0:e>1?1:e;e=e*e*e*(e*(e*6-15)+10);}
  float p[3];for(int k=0;k<3;k++)p[k]=A[3*i+k]*(1-e)+B[3*i+k]*e;
  if(swirl>0){float b=4*e*(1-e)*swirl;if(b>1e-3f){float x=p[0]*.55f,y=p[1]*.55f,z=p[2]*.55f;p[0]+=b*(sinf(z*1.3f+time+r2*1.2f)+.5f*sinf(y*2.7f+time*1.7f));p[1]+=b*(sinf(x*1.1f+time*.8f+r3*1.2f)+.5f*sinf(z*2.3f-time));p[2]+=b*.6f*(sinf(x*1.7f-time*1.1f+r2)+.5f*sinf(y*2.1f+time));}}
  float d[3]={p[0]-cam[9],p[1]-cam[10],p[2]-cam[11]};float Z=-(d[0]*cam[6]+d[1]*cam[7]+d[2]*cam[8]);if(Z<.12f)continue;
  float X=d[0]*cam[0]+d[1]*cam[1]+d[2]*cam[2],Y=d[0]*cam[3]+d[1]*cam[4]+d[2]*cam[5],k=f*h/Z,x=X*k+w*.5f,y=h*.5f-Y*k;
  float c=aper*fabsf(Z-focus)/Z/focus*h;if(c>maxr)c=maxr;if(c>.35f){float a=6.2831853f*r2,q=c*sqrtf(r3);x+=q*cosf(a);y+=q*sinf(a);}
  if(x<0||y<0||x>=w-1||y>=h-1)continue;
  const uint8_t*ca=CA+4*i,*cb=CB+4*i;float ga=GA[ca[3]]*(1-e),gb=GB[cb[3]]*e,tw=.75f+.5f*u01(h32(H+(uint32_t)(time*7+r1*9)));float g=power*(1.f/255.f)*tw*(Z<1.2f?Z/1.2f:1.f);
  float R=(ca[0]*ga+cb[0]*gb)*g,G=(ca[1]*ga+cb[1]*gb)*g,Bl=(ca[2]*ga+cb[2]*gb)*g;if(R+G+Bl<=0)continue;
  int xi=x,yi=y;float a=x-xi,b=y-yi;float*o=O+3*((long)yi*w+xi);float w0=(1-a)*(1-b),w1=a*(1-b),w2=(1-a)*b,w3=a*b;long W=3L*w;
  o[0]+=R*w0;o[1]+=G*w0;o[2]+=Bl*w0;o[3]+=R*w1;o[4]+=G*w1;o[5]+=Bl*w1;o[W]+=R*w2;o[W+1]+=G*w2;o[W+2]+=Bl*w2;o[W+3]+=R*w3;o[W+4]+=G*w3;o[W+5]+=Bl*w3;}}
}
