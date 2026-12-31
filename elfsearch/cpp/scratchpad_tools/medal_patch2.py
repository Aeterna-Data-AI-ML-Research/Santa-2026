import os
p='/Volumes/pics/kaggle/santa/elfsearch/cpp/farm/dash.html'; t=open(p).read()
i=t.index("add('Margin to the silver line'"); j=t.index('\n',i)
new="add('Margin to the silver line',m==null?'–':sg(m),mb==null?(lb.cut?'silver '+fmt(lb.cut)+' at rank '+fmt(lb.cut_rank):''):mb>=0?'bronze line is '+mb+' steps behind us':'bronze line is '+(-mb)+' steps ahead of us');"
t=t[:i]+new+t[j:]; open(p+'.new','w').write(t); os.replace(p+'.new',p); print(t[i-140:i+len(new)])
