S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
p=S+'gr_tail.cpp'; a=open(p).read()
if '#include <map>' not in a: a=a.replace('#include <set>\n','#include <set>\n#include <map>\n#include <cstring>\n',1); open(p,'w').write(a)
t=open(S+'farm/eng/el1.cpp').read(); assert t.count('int main(int c,char**v){')==1
t=t.replace('int main(int c,char**v){','static int engine_main(int c,char**v){')
t=t.rstrip(); assert t.endswith('}'); t=t[:-1]+'return 0;}\n'      # main may end without a return, an ordinary function may not (gcc runs off its end)
open(S+'gr1.cpp','w').write('#if !defined(WW)\n#define WW 5\n#elif WW<5\n#undef WW\n#define WW 5\n#endif\n'+t+'\n'+a)
