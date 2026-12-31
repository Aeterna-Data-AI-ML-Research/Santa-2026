"""patch_kick.py : bw/vbw.cpp -> bw/vkick.cpp with a BASE KICK before the annealing loop (VSA_KICK=n): n shared values (VSA_ED or more targets on them) are replaced
one after the other, each with its private support, by plans that may cost up to VSA_KD values more (the value itself may not come back in these plans).
The run then cools as usual, so a kick is a reheat aimed at the shared base. Prints KK lines per kick and a KE summary."""
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
t=open(S+'bw/vbw.cpp').read()
a="""bool tst=getenv("VSA_INC")!=0;
  flushOld(1l<<60);for(;;ev++){"""
assert t.count(a)==1
k=r"""bool tst=getenv("VSA_INC")!=0;
  if(getenv("VSA_KICK")){const int KN=atoi(getenv("VSA_KICK")),KD=getenv("VSA_KD")?atoi(getenv("VSA_KD")):2,DMIN=getenv("VSA_ED")?atoi(getenv("VSA_ED")):2,DMAX=getenv("VSA_EX")?atoi(getenv("VSA_EX")):1<<30;const double tk=now();int done=0,tries=0;vector<u64> kq;
    vector<pair<u64,bool>> S4;auto snap=[&](){S4.clear();for(int i=0;i<na;i++)if(!isS[act[i]])S4.push_back({val[act[i]],isT[act[i]]});sort(S4.begin(),S4.end());};
    auto sync=[&](){vector<u64> cur;for(int i=0;i<na;i++)if(!isS[act[i]])cur.push_back(val[act[i]]);for(u64 q:cur)if(!binary_search(S4.begin(),S4.end(),make_pair(q,false))&&!binary_search(S4.begin(),S4.end(),make_pair(q,true)))remV(look(q));for(auto&q:S4){int z=look(q.first);if(z<0)addV(q.first,false,q.second);else isT[z]=q.second;}flushOld(1l<<60);removable();slAge=1<<30;};
    flushOld(1l<<60);removable();while(!R.empty()){remV(R[rng(R.size())]);removable();}snap();const int size0=na-nst;
    while(done<KN&&tries<KN*60&&now()-tk<90){tries++;vector<u64> vs;for(auto&q:S4)if(!q.second)vs.push_back(q.first);if(vs.empty())break;u64 vq=vs[rng(vs.size())];int v=look(vq);if(v<0||isT[v]||binary_search(eTabu.begin(),eTabu.end(),vq))continue;
      int d=0;for(int i=0;i<na;i++){int u=act[i];if(isT[u]&&!isS[u]&&u!=v)d+=N[u].w[v>>6]>>(v&63)&1;}if(d<DMIN||d>DMAX)continue;
      flushOld(1l<<60);closure();vector<pair<u64,int>> pos;for(int i=0;i<no;i++)pos.push_back({val[ord[i]],i});sort(pos.begin(),pos.end());
      int K=1;for(;;){removable(v);if(R.empty()||K>12)break;remV(R[rng(R.size())]);K++;flushOld(1l<<60);}
      eNeed.clear();eNeedT.clear();eAdd.clear();remV(v);flushOld(1l<<60);
      if(closure()!=na){vector<pair<int,int>> D;for(int i=0;i<na;i++)if(!got[act[i]]){auto it=lower_bound(pos.begin(),pos.end(),make_pair(val[act[i]],0));D.push_back({it->second,act[i]});}sort(D.begin(),D.end());for(auto&q:D){eNeed.push_back(val[q.second]);eNeedT.push_back(isT[q.second]);}for(auto&q:D)remV(q.second);flushOld(1l<<60);}
      bool ok=false;const size_t nd=eNeed.size();if(nd&&nd<=40){eEnd=now()+3;eBan=vq;ok=esolve(K+KD,0);eBan=0;}
      if(ok){flushOld(1l<<60);removable();while(!R.empty()){remV(R[rng(R.size())]);removable();}ok=closure()==na;}
      if(ok){done++;kq.push_back(vq);eTabu=kq;sort(eTabu.begin(),eTabu.end());snap();printf("KK %s kick %d: %d-bit value with %d targets on it out, %d values freed, %zu values rebuilt, size %d\n",id.c_str(),done,64-__builtin_clzll(vq),d,K,nd,na-nst);}else sync();}
    eTabu.clear();removable();printf("KE %s kicks %d in %d tries, size %d -> %d, %.1f s\n",id.c_str(),done,tries,size0,na-nst,now()-tk);fflush(stdout);t0=now();}
  flushOld(1l<<60);for(;;ev++){"""
open(S+'bw/vkick.cpp','w').write(t.replace(a,k)); print('ok')
