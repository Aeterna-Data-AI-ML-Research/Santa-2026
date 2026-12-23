#define main main_
#include "vsj.cpp"
#undef main
int main(){rng.s=88172645463325252ull;long bad=0,n=0,hit=0;for(int bits=10;bits<=61;bits++){L=(1ull<<bits)-1-rng(1u<<9);for(int r=0;r<60000;r++){int a=1+rng(bits),b=1+rng(bits);u64 y=1+rng.n()%((1ull<<a)-1),w=1+rng.n()%((1ull<<b)-1);
  if(r%3==0&&(u128)y*w<=L)w=y*w;if(r%7==0)swap(w,y);if(w>L||y>L)continue;int s=0;val[s]=y;vd[s]=(double)(int64_t)y;vi[s]=1.0/vd[s];double wd=(double)(int64_t)w,wi=1.0/wd;vector<u64> A,B;rels(w,y,[&](u64 z){A.push_back(z);});relv(w,wd,wi,s,[&](u64 z){B.push_back(z);});n++;hit+=A.size()>2;if(A!=B)bad++;}}
  printf("pairs %ld with product or quotient %ld mismatches %ld\n",n,hit,bad);}
