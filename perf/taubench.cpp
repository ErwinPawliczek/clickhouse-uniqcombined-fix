#include <cmath>
#include <cstdio>
#include <chrono>
static double tau(double x){ if(x==0.0||x==1.0) return 0.0; double y=1,z=1-x,zp; int it=0; do{x=std::sqrt(x);zp=z;y*=0.5;z-=(1-x)*(1-x)*y;++it;}while(z!=zp); return z/3;}
static int tau_it(double x){ if(x==0.0||x==1.0) return 0; double y=1,z=1-x,zp; int it=0; do{x=std::sqrt(x);zp=z;y*=0.5;z-=(1-x)*(1-x)*y;++it;}while(z!=zp); return it;}
static double sigma(double x){ if(x==1.0) return INFINITY; double y=1,z=x,zp; do{x*=x;zp=z;z+=x*y;y+=y;}while(z!=zp); return z;}
static int sigma_it(double x){ double y=1,z=x,zp; int it=0; do{x*=x;zp=z;z+=x*y;y+=y;++it;}while(z!=zp); return it;}
int main(){ double m=131072; double xs[]={1-1/m,1-10/m,1-1000/m,0.5,0.02,1/m};
 for(double x:xs){ volatile double s=0; auto t0=std::chrono::steady_clock::now(); for(int i=0;i<1000000;i++){ s+=tau(x+ (i&1)*1e-300);} auto t1=std::chrono::steady_clock::now();
  volatile double s2=0; for(int i=0;i<1000000;i++){ s2+=sigma(x*0.999+(i&1)*1e-300);} auto t2=std::chrono::steady_clock::now();
  printf("x=%.8f tau %d it %.1f ns | sigma(%.6f) %d it %.1f ns\n",x,tau_it(x),std::chrono::duration<double,std::nano>(t1-t0).count()/1e6,x*0.999,sigma_it(x*0.999),std::chrono::duration<double,std::nano>(t2-t1).count()/1e6);}
}
