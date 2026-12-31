"""patch_bm.py : bw/vkb.cpp -> bw/vbm.cpp (VSA_BL / VSA_BC: cooling of the base temperature in cycles) : BASE METROPOLIS WALK (polish mode, VSA_POLISH4 + VSA_BM=temperature).
State = a program whose leaves are at their floor. Move: take one shared value out (with what only it needs), rebuild everything that depended on it with the
cheapest plan set found (budget from one value fewer up to VSA_BD more), then rebuild every value strictly shorter where possible. The move is kept when the
program is no longer, or with probability exp(-growth/BM) while the size stays within VSA_BX of the start. Values taken out are banned for VSA_BT moves.
Shorter programs print P4 and V lines; states at or below the start size print BS lines (every VSA_BG kept moves)."""
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
t=open(S+'bw/vkb.cpp').read()
def rep(a,b):
    global t
    assert t.count(a)==1,(t.count(a),a[:70]); t=t.replace(a,b)
rep("long nv=0,ntry=0,nw=0,kSum=0,neq=0,nw5=0,nacc=0;",
    "long nv=0,ntry=0,nw=0,kSum=0,neq=0,nw5=0,nacc=0,nrej=0,nfail=0,lastBS=-1000,nbs=0,bmD[6]={0,0,0,0,0,0};const double BM=getenv(\"VSA_BM\")?atof(getenv(\"VSA_BM\")):0;const double BL=getenv(\"VSA_BL\")?atof(getenv(\"VSA_BL\")):0,BC=getenv(\"VSA_BC\")?atof(getenv(\"VSA_BC\")):1; /* BL: the base temperature falls from BM to BL in each of BC cycles */const int BD=getenv(\"VSA_BD\")?atoi(getenv(\"VSA_BD\")):2,BX=getenv(\"VSA_BX\")?atoi(getenv(\"VSA_BX\")):4,BG=getenv(\"VSA_BG\")?atoi(getenv(\"VSA_BG\")):25;int bm0=0,bmBest=0;")
rep("if(K<2){removable();continue;}nv++;","if(K<2&&!(BM>0)){removable();continue;}nv++;")
a="bool ok=false;if(eNeed.empty())ok=true;else if((int)eNeed.size()<=NEEDMAX){ntry++;kSum+=K;"
bm=r"""if(BM>0){if(!bm0){bm0=size0;bmBest=size0;}bool ok2=eNeed.empty();if(!ok2&&(int)eNeed.size()<=NEEDMAX){ntry++;kSum+=K;eBan=vq;for(int b=max(0,K-1);b<=K+BD&&!ok2;b++){eEnd=now()+tv;ok2=esolve(b,0);}eBan=0;}
            if(ok2){flushOld(1l<<60);removable();if(!R.empty())purge();ok2=closure()==na;}
            if(ok2){for(int ps=0;ps<3;ps++){const int s0=na-nst;vector<u64> ys;for(int i=0;i<na;i++)if(!isS[act[i]])ys.push_back(val[act[i]]);slAge=1<<30;for(u64 y:ys){if(look(y)<0)continue;gFX=y;reroute();}flushOld(1l<<60);removable();if(!R.empty())purge();if(na-nst>=s0)break;}ok2=closure()==na;}
            if(ok2){const int s2=na-nst,dl=s2-size0;const bool acc=dl<=0||(s2<=bm0+BX&&rng.u()<exp(-dl/(BL>0?BM*pow(BL/BM,fmod((now()-tp)/tmax*BC,1.0)):BM)));
              if(acc){nacc++;bmD[min(max(dl+2,0),5)]++;bwq.push_back(vq);if((int)bwq.size()>BT)bwq.erase(bwq.begin());eTabu=bwq;sort(eTabu.begin(),eTabu.end());gBan=eTabu;removable();
                if(s2<bmBest){bmBest=s2;printf("P4 %s %d -> %d (base walk, kept move %ld, %.0f s)\n",id.c_str(),bm0,s2,nacc,now()-tp);check();}
                snap();size0=s2;
                if(s2<=bm0&&nacc-lastBS>=BG&&nbs<60){nbs++;lastBS=nacc;printf("BS %s %d",id.c_str(),s2);for(int i=0;i<na;i++)if(!isS[act[i]])printf(" %llu",(unsigned long long)val[act[i]]);printf("\n");}
                if(nacc%100==0){printf("BW %s kept %ld refused %ld failed %ld size %d (start %d best %d) time %.0f s\n",id.c_str(),nacc,nrej,nfail,s2,bm0,bmBest,now()-tp);fflush(stdout);}}
              else{nrej++;sync();}}
            else{nfail++;sync();}
            continue;}
          """
assert t.count(a)==1; t=t.replace(a,bm+a)
rep("printf(\"PH %s eliminations:","if(BM>0)printf(\"BM %s base walk: kept %ld (by size change -2 or less %ld, -1 %ld, 0 %ld, +1 %ld, +2 %ld, more %ld), refused %ld, no plan %ld, start %d, end %d, best %d, time %.0f s\\n\",id.c_str(),nacc,bmD[0],bmD[1],bmD[2],bmD[3],bmD[4],bmD[5],nrej,nfail,bm0,na-nst,bmBest,now()-tp);printf(\"PH %s eliminations:")
open(S+'bw/vbm.cpp','w').write(t); print('ok')
