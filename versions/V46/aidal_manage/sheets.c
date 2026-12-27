// Bent sheets of paper in space, drawn over a picture with depth, soft edges, blur from movement and from focus.
// Each sheet is a grid of N x N points already placed on the screen: x,y,z(depth),shade. The picture is float rgba (premultiplied).
#include <math.h>
#include <string.h>
typedef unsigned char u8;
static void tri(float*im,float*zb,int w,int h,const float*A,const float*B,const float*C,const u8*tx,int tw,int th,float al){
 float x0=fminf(A[0],fminf(B[0],C[0])),x1=fmaxf(A[0],fmaxf(B[0],C[0])),y0=fminf(A[1],fminf(B[1],C[1])),y1=fmaxf(A[1],fmaxf(B[1],C[1]));
 int X0=(int)fmaxf(0,floorf(x0)),X1=(int)fminf(w-1,ceilf(x1)),Y0=(int)fmaxf(0,floorf(y0)),Y1=(int)fminf(h-1,ceilf(y1));
 float D=(B[0]-A[0])*(C[1]-A[1])-(C[0]-A[0])*(B[1]-A[1]);if(fabsf(D)<1e-6f)return;D=1/D;
 for(int y=Y0;y<=Y1;y++)for(int x=X0;x<=X1;x++){float px=x+.5f,py=y+.5f;
  float b=((px-A[0])*(C[1]-A[1])-(C[0]-A[0])*(py-A[1]))*D,c=((B[0]-A[0])*(py-A[1])-(px-A[0])*(B[1]-A[1]))*D,a=1-b-c;
  if(a<0||b<0||c<0)continue;float iz=a/A[2]+b/B[2]+c/C[2],z=1/iz;int i=y*w+x;if(z>=zb[i])continue;
  float u=(a*A[4]/A[2]+b*B[4]/B[2]+c*C[4]/C[2])*z*(tw-1),v=(a*A[5]/A[2]+b*B[5]/B[2]+c*C[5]/C[2])*z*(th-1),s=(a*A[3]/A[2]+b*B[3]/B[2]+c*C[3]/C[2])*z;
  int ui=(int)u,vi=(int)v;if(ui<0)ui=0;if(vi<0)vi=0;if(ui>tw-2)ui=tw-2;if(vi>th-2)vi=th-2;float fu=u-ui,fv=v-vi;const u8*p=tx+4*(vi*tw+ui);float t[4];
  for(int k=0;k<4;k++)t[k]=(p[k]*(1-fu)+p[4+k]*fu)*(1-fv)+(p[4*tw+k]*(1-fu)+p[4*tw+4+k]*fu)*fv;
  if(t[3]<128)continue;zb[i]=z;float*o=im+4*i;for(int k=0;k<3;k++)o[k]=t[k]*s;o[3]=255;}}
void sheet(float*im,float*zb,int w,int h,const float*P,int n,const u8*tx,int tw,int th){
 for(int j=0;j<n-1;j++)for(int i=0;i<n-1;i++){const float*a=P+6*(j*n+i),*b=a+6,*c=a+6*n,*d=c+6;
  if(a[2]<.15f||b[2]<.15f||c[2]<.15f||d[2]<.15f)continue;tri(im,zb,w,h,a,b,c,tx,tw,th,1);tri(im,zb,w,h,b,d,c,tx,tw,th,1);}}
void add(float*acc,const float*im,int n,float k){for(int i=0;i<n;i++)acc[i]+=im[i]*k;}
