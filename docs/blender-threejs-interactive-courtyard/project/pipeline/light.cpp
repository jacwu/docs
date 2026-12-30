// Offline daylight transport for Limonaia. Static diffuse bounces are traced
// in author coordinates, independent of view. Direct sun is evaluated at runtime.
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <cstring>
#include <algorithm>
#include <vector>
#include <cstdint>
#include <atomic>
#include <thread>
#include <chrono>
#include <stdexcept>
using namespace std;
using U=uint32_t;
constexpr float PI=3.14159265358979323846f;
struct V {float x=0,y=0,z=0;
 V operator+(V o)const{return{x+o.x,y+o.y,z+o.z};}
 V operator-(V o)const{return{x-o.x,y-o.y,z-o.z};}
 V operator*(V o)const{return{x*o.x,y*o.y,z*o.z};}
 V operator*(float s)const{return{x*s,y*s,z*s};}
 V operator/(float s)const{return *this*(1/s);}
};
inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
inline V norm(V a){return a*(1.f/sqrtf(max(dot(a,a),1e-25f)));}
inline V softcap(V a,float cap){return a*min(1.f,cap/max({a.x,a.y,a.z,1e-12f}));}
inline bool leaf(int m){return m==42||m==43||m==47||(m>=48&&m<=52)||m==79||m==101||m==102||m==104||m==110||m==114||m==118||m==123||m==177;}
inline bool pass(int m){return m==30||m==31||m==39||m==64||m==117||m==121||(m>=127&&m<=129)||(m>=165&&m<=167)||m==173||m==174||m==78;}
struct T {U a,b,c;};
struct Vertex{V p,n;float u,v;V tint;float mat,s,t;};
struct Sample{V p,n;};
static_assert(sizeof(Vertex)==56);
// Minimal C ABI declarations, using the existing Embree 4 shared library
// distributed with Blender. Extra room for the library's instance-ID stack.
struct alignas(16) Ray {V p;float near;V d;float time,t;U mask,id,flags;};
struct alignas(16) Hit {V n;float u,v;U prim,geom,inst[33];};
struct RayHit{Ray r;Hit h;};
static_assert(sizeof(Ray)==48);
extern "C" {
 void* rtcNewDevice(const char*);
 int rtcGetDeviceError(void*);
 void* rtcNewScene(void*);
 void* rtcNewGeometry(void*,int);
 void rtcSetSharedGeometryBuffer(void*,int,U,int,const void*,size_t,size_t,size_t);
 void rtcCommitGeometry(void*);U rtcAttachGeometry(void*,void*);
 void rtcReleaseGeometry(void*);void rtcReleaseDevice(void*);
 void rtcCommitScene(void*);void rtcReleaseScene(void*);
 void rtcIntersect1(void*,RayHit*,void*);void rtcOccluded1(void*,Ray*,void*);
}
vector<Vertex> verts;
vector<T> faces,opaque;
vector<V> env,albedo;
void* scene;
const V sun=norm({.46459,.75076,.47004});
const V sunlight={4.55f/PI,4.55f*.87f/PI,4.55f*.685f/PI};
template<class A>vector<A> load(const char*name,size_t n){
 FILE* f=fopen(name,"rb");if(!f)throw runtime_error(name);vector<A>d(n);if(fread(d.data(),sizeof(A),n,f)!=n)throw runtime_error("wrong file size");fclose(f);return d;}
template<class A>void save(const char*name,const vector<A>&d){
 FILE* f=fopen(name,"wb");if(!f||fwrite(d.data(),sizeof(A),d.size(),f)!=d.size())throw runtime_error("Failed to save lighting");fclose(f);}
inline U hash32(U a){a^=a>>16;a*=0x7feb352d;a^=a>>15;a*=0x846ca68b;a^=a>>16;return a;}
struct Rand { U x; float sample(){x^=x<<13;x^=x>>17;x^=x<<5;return (x>>8)*(1.f/16777216.f);} };
inline V sky(V d){
 float u=.5f+(atan2f(d.x,d.y)+.07479f)/(2*PI);
 float v=.5f-asinf(clamp(d.z,-1.f,1.f))/PI;
 return env[(int(u*512)&511)+clamp(int(v*256),0,255)*512];
}
inline V diffuse(const T&tri,float u,float v,int m){
 auto&a=verts[tri.a];auto&b=verts[tri.b];auto&c=verts[tri.c];
 float w=1-u-v;
 float s=a.u*w+b.u*u+c.u*v,t=a.v*w+b.v*u+c.v*v;
 V tint=a.tint*w+b.tint*u+c.tint*v;
 return softcap(albedo[(m*64+(int(floorf(t*64))&63))*64+(int(floorf(s*64))&63)]*tint,.88f);
}
inline V scatter(V n,float a,float b){
 V t=norm(fabs(n.z)<.999?V{-n.y,n.x,0}:V{0,-n.z,n.y});
 float r=sqrtf(a),phi=2*PI*b;
 return n*sqrtf(1-a)+(t*cosf(phi)+cross(n,t)*sinf(phi))*r;
}
inline float direct(V p,V n){
 float ndl=dot(n,sun);
 if(ndl<=0)return 0;
 Ray r={p,.00075f,sun,0,90,~0u,0,0};
 rtcOccluded1(scene,&r,nullptr);
 return r.t>0?ndl:0;
}
inline V path(V p,V d,Rand& rng,int depth){
 V throughput={1,1,1},L={};
 for(int i=0;i<depth;i++){
   RayHit h;
   h.r={p,.00055f,d,0,90,~0u,0,0};h.h.geom=~0u;
   rtcIntersect1(scene,&h,nullptr);
   if(h.h.geom==~0u)return L+throughput*sky(d);
   auto&tri=opaque[h.h.prim];
   int m=int(verts[tri.a].mat);
   V n=norm(h.h.n); if(dot(n,d)>0)n=n*(-1.f);
   p=p+d*h.r.t+n*.00047f;
   V refl=diffuse(tri,h.h.u,h.h.v,m);
   throughput=throughput*refl;
   if(leaf(m)){
     V light={.22f,.23f,.215f};
     V facing=dot(n,sun)>0?n:n*(-1.f);
     auto from=p+(facing-n)*.00095f;
     return L+throughput*(light+sunlight*(direct(from,facing)*.62f));
   }
   L=L+throughput*(sunlight*direct(p,n));
   if(max({throughput.x,throughput.y,throughput.z})<.007f)return L;
   if(i+1>=depth){
     bool indoors=p.y<0&&fabs(p.x)<5.12f&&p.z<3.8;
     return L+throughput*(indoors?V{.025f,.022f,.018f}:V{.13f,.12f,.11f});
   }
   d=scatter(n,rng.sample(),rng.sample());
 }
 return L;
}
// Three large diffuse emitters follow the warm east window, the entrance
// and the stairwell. Evaluate visibility per receiver rather than brightening
// even the creases under a cup or the part of the table below the book.
inline V roomLight(V p,V n,Rand& rng,int count){
 if(p.y>.35f||abs(p.x)>5.08f||p.z>3.78f||p.z<-.045f)return {};
 V sum={};
 V origin=p+n*.00135f;
 const float a=rng.sample(),b=rng.sample();
 const bool hall=p.y<-7.15f;
 for(int i=0;i<count;i++){
   const bool east=(i%2==0);
   float u=(i/2+a)/(count/2)-.5f,v=fmodf((i/2)*.61803399f+b,1.f)-.5f;
   V c=east ? V{4.76f,-4.21f+1.62f*u,2.16f+1.77f*v}
            : V{2.30f*u,-1.13f,2.42f+1.91f*v};
   if(hall&&east)c=V{3.321f,-10.299f+.86f*u,2.31f+1.19f*v};
   V d=c-origin;
   float e=dot(d,d);
   float dist=sqrtf(e);
   V l=d/max(.001f,dist);
   float t=dot(n,l);
   if(t<=0)continue;
   float intensity=east?.074f:.059f;
   if(hall&&east)intensity=.23f;
   Ray r={origin,.0006f,l,0,dist-.002f,~0u,0,0};
   rtcOccluded1(scene,&r,nullptr);
   if(r.t>0)sum=sum+(east?V{1.f,.957f,.857f}:V{.947f,.949f,1.f})*(t*intensity/(1.15f+e));
 }
 return sum*(2.f/count);
}
inline V radiance(V p,V n,U seed,int spp,int depth,bool two=false){
 Rand rng={hash32(seed+47)|1};
 V sum={};const float shift=rng.sample(),rotation=rng.sample();
 n=norm(n);
 if(dot(n,n)<.5f)n={0,0,1};
 for(int i=0;i<spp;i++){
    V dirN=two&&i%2==1?n*(-1.f):n;
    float l=float(i)*.61803398875f+rotation;
    auto d=scatter(dirN,(i+shift)/spp,l-floorf(l));
    sum=sum+path(p+dirN*.0013f,d,rng,depth);
 }
 return sum/(float)spp+roomLight(p,n,rng,64);
}
template<class Fn>void parallel(size_t count,Fn fn,const char*label){
 auto start=chrono::steady_clock::now();
 vector<thread>ts;atomic<size_t> pos=0;
 const unsigned n=min(10u,max(2u,thread::hardware_concurrency()-1));
 for(U j=0;j<n;j++)ts.emplace_back([&]{
  while(true){
   size_t i=pos.fetch_add(256);if(i>=count)break;
   for(size_t k=i;k<min(count,i+256);k++)fn(k);
   if(i%1048576==0) {fprintf(stderr,"%s %zu/%zu • %.1fs\n",label,i,count,chrono::duration<double>(chrono::steady_clock::now()-start).count());}
  }
 });
 for(auto&t:ts)t.join();
 fprintf(stderr,"%s done, %.2fs\n",label,chrono::duration<double>(chrono::steady_clock::now()-start).count());
}
int main(int argc,char**argv){
 int spp=argc>1?atoi(argv[1]):24;
 int vspp=argc>2?atoi(argv[2]):10;
 int depth=argc>3?atoi(argv[3]):3;
 auto meta=load<U>("build/world.meta",5);
 int W=meta[2],H=meta[3];
 verts=load<Vertex>("build/world.f32",meta[0]);faces=load<T>("build/world.u32",meta[1]);
 env=load<V>("build/env.f32",512*256);albedo=load<V>("build/albedo.f32",meta[4]*64*64);
 const bool patchWest=argc>4&&!strcmp(argv[4],"west");
 // Keep the west olive outside, including when tracing indirect light.
 auto intrudes=[](V p){return p.x>-5.12f&&p.x<-3.95f&&p.y<-.07f&&p.y>-7.53f&&p.z<3.8f;};
 for(auto tri:faces){
    int m=int(verts[tri.a].mat);
    if(pass(m))continue;
    if((m==79||m==18||m==19)&&(intrudes(verts[tri.a].p)||intrudes(verts[tri.b].p)||intrudes(verts[tri.c].p)))continue;
    opaque.push_back(tri);
 }
 auto device=rtcNewDevice("threads=8");
 if(!device)return 2;
 scene=rtcNewScene(device);
 auto geo=rtcNewGeometry(device,0);
 rtcSetSharedGeometryBuffer(geo,1,0,0x9003,verts.data(),0,sizeof(Vertex),verts.size());
 rtcSetSharedGeometryBuffer(geo,0,0,0x5003,opaque.data(),0,sizeof(T),opaque.size());
 rtcCommitGeometry(geo);rtcAttachGeometry(scene,geo);rtcReleaseGeometry(geo);rtcCommitScene(scene);
 int err=rtcGetDeviceError(device);if(err){fprintf(stderr,"Cannot build geometry: %d\n",err);return 3;}
 V a=radiance({.17,6,-.381},{0,0,1},23,200,depth),b=radiance({1.4,-3,.34},{0,0,1},890,200,depth);
 fprintf(stderr,"scene ready. daylight %.4f %.4f %.4f interior %.4f %.4f %.4f\n",a.x,a.y,a.z,b.x,b.y,b.z);
 if(vspp){
  vector<V> va(verts.size());
  parallel(verts.size(),[&](size_t i){
   auto v=verts[i];int m=int(v.mat);
   if(v.s>0)return;
   bool two=leaf(m)||m==78;
   bool inside=v.p.y<.1&&fabs(v.p.x)<5;
   int count=two?max(6,vspp/2):inside?vspp*4:vspp;
   va[i]=radiance(v.p,v.n,U(i*7),count,two?2:depth,two);
  },"vertices");
  save("build/lit.f32",va);
 }
 if(spp){
  vector<Sample> pos(W*H);
  for(auto t:faces){
   auto&a=verts[t.a];if(a.s==0)continue;
   auto&b=verts[t.b];auto&c=verts[t.c];
   float u=b.s-a.s,v=b.t-a.t,w=c.s-a.s,q=c.t-a.t;
   float det=u*q-v*w;if(abs(det)<1e-8f)continue;
   for(int y=max(0,int(min({a.t,b.t,c.t})));y<=min(H-1,int(max({a.t,b.t,c.t})));y++)
    for(int x=max(0,int(min({a.s,b.s,c.s})));x<=min(W-1,int(max({a.s,b.s,c.s})));x++){
     float dx=x+.5f-a.s,dy=y+.5f-a.t;
     float j=(dx*q-dy*w)/det,k=(dy*u-dx*v)/det,i=1-j-k;
     if(min(i,min(j,k))<-.0001f)continue;
     V p=a.p*i+b.p*j+c.p*k,n=norm(a.n*i+b.n*j+c.n*k);
     // Pull boundary samples inward to mitigate self-contact on box edges.
     auto center=(a.p+b.p+c.p)/3;
     pos[y*W+x]={p+norm(center-p)*.0009f,n};
    }
  }
  vector<V> out=patchWest?load<V>("build/lighting.f32",W*H):vector<V>(W*H,V{-1,-1,-1});
  parallel(out.size(),[&](size_t idx){
   auto&v=pos[idx];if(dot(v.n,v.n)<.05f)return;
   if(patchWest&&(v.p.x< -4.89f||v.p.x> -4.85f||v.p.y>=-.4f||v.p.z>3.78f||v.n.x<.95f))return;
   bool inside=v.p.y<.05&&fabs(v.p.x)<5.15&&v.p.z<3.8;
   int samples=inside?spp*2:spp;
   if(v.p.z<-.53||v.p.z>7.73||v.p.y<-7.48)samples=max(4,spp/4);
   if(v.p.y<-.01&&v.p.z<-.055)samples=8;
   if(v.p.y<-.01&&v.p.z>4.2f)samples=12;
   out[idx]=radiance(v.p,v.n,idx,samples,depth);
  },"atlas");
  save("build/lighting.f32",out);
 }
 rtcReleaseScene(scene);rtcReleaseDevice(device);
}
