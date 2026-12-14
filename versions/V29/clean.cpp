// Edge-aware, dilated filtering guided by the two auxiliary Cycles passes.
#include <algorithm>
#include <cmath>
#include <vector>
using namespace std;
struct C {
    float r,g,b;
    C operator+(C x)const{return {r+x.r,g+x.g,b+x.b};}
    C operator-(C x)const{return {r-x.r,g-x.g,b-x.b};}
    C operator*(float x)const{return {x*r,x*g,x*b};}
    float norm()const{return r*r+g*g+b*b;}
};
extern "C" void smooth(int width,int height,C* image,C* norm,C* alb){
    int count=width*height;
    vector<C> tmp(count);
    for(int pass=0;pass<5;pass++){
        int step=1<<pass;
        float lim[]={145,71,36,22,14};
        float inv=1/(3*lim[pass]*lim[pass]);
        #pragma omp parallel for num_threads(4)
        for(int y=0;y<height;y++)for(int x=0;x<width;x++){
            int i=y*width+x;
            C sum={};float wt=0;
            for(int r=-2;r<=2;r++)for(int k=-2;k<=2;k++){
                int col=x+k*step,row=y+r*step;
                if(col<0||row<0||col>=width||row>=height)continue;
                int j=row*width+col;
                float weights[]={6,4,1};
                float e=(image[i]-image[j]).norm()*inv
                        +(norm[i]-norm[j]).norm()*.00052f
                        +(alb[i]-alb[j]).norm()*.00047f;
                float f=1/(1+e);
                float w=weights[abs(k)]*weights[abs(r)]*f*f;
                wt+=w;sum=sum+image[j]*w;
            }
            tmp[i]=sum*(1/wt);
        }
        copy(tmp.begin(),tmp.end(),image);
    }
}
