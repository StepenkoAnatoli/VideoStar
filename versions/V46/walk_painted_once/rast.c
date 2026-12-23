// z-buffer: nearest triangle and its weights for every sample
#include <math.h>
void rast(const float*P,int nv,const int*T,int nt,int w,int h,float*z,int*id,float*b0,float*b1){ // P: x,y pixels, depth
 for(int t=0;t<nt;t++){const float*A=P+3*T[3*t],*B=P+3*T[3*t+1],*C=P+3*T[3*t+2]; if(A[2]<.05f||B[2]<.05f||C[2]<.05f)continue;
  float d=(B[0]-A[0])*(C[1]-A[1])-(C[0]-A[0])*(B[1]-A[1]); if(fabsf(d)<1e-6f)continue; float q=1/d;
  int x0=fmaxf(0,floorf(fminf(A[0],fminf(B[0],C[0])))),x1=fminf(w-1,ceilf(fmaxf(A[0],fmaxf(B[0],C[0])))),y0=fmaxf(0,floorf(fminf(A[1],fminf(B[1],C[1])))),y1=fminf(h-1,ceilf(fmaxf(A[1],fmaxf(B[1],C[1]))));
  float ia=1/A[2],ib=1/B[2],ic=1/C[2];
  for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){float px=x+.5f,py=y+.5f; float u=((B[0]-px)*(C[1]-py)-(C[0]-px)*(B[1]-py))*q,v=((C[0]-px)*(A[1]-py)-(A[0]-px)*(C[1]-py))*q,s=1-u-v; if(u<0||v<0||s<0)continue;
   float iz=u*ia+v*ib+s*ic,Z=1/iz; int k=y*w+x; if(Z<z[k]){z[k]=Z;id[k]=t;b0[k]=u*ia*Z;b1[k]=v*ib*Z;}}}}
