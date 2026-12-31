import os,sys
D='/Volumes/pics/kaggle/santa/elfsearch/cpp/farm/'
def patch(fn,pairs):
    t=open(D+fn).read()
    for a,b in pairs:
        assert t.count(a)==1,(fn,a[:60],t.count(a)); t=t.replace(a,b)
    open(D+fn+'.new','w').write(t); os.replace(D+fn+'.new',D+fn)
patch('farm_master.py',[
 ("'cut_rank':int(n*.05),'cut':int(sc[int(n*.05)-1]),",
  "'cut_rank':int(n*.05),'cut':int(sc[int(n*.05)-1]),'bronze_rank':int(n*.10),'bronze':int(sc[int(n*.10)-1]),'gold_rank':10+int(n*.002),'gold':int(sc[10+int(n*.002)-1]),"),   # Kaggle medals with 1,000+ teams: gold = top 10 + 0.2 %, silver = top 5 %, bronze = top 10 %
 ("for k in ('t','teams','cut_rank','cut','top3','top2')}","for k in ('t','teams','cut_rank','cut','bronze_rank','bronze','gold_rank','gold','top3','top2')}"),
 ("'lb_hist':[[x['t'],x['cut']] for x in lb],","'lb_hist':[[x['t'],x['cut']] for x in lb],'lb_bronze':[[x['t'],x['bronze']] for x in lb],"),
])
patch('dash.html',[
 (".key.dash{border-top:1.5px dashed var(--ink2)}",".key.dash{border-top:1.5px dashed var(--ink2)}\n.key.dots{border-top:2px dotted var(--ink2)}"),
 ('<h2>Our score against the top 5% cutoff</h2><div class="note">Lower is better. We are inside the top 5% while our line is below the cutoff.</div>',
  '<h2>Our score against the medal lines</h2><div class="note">Lower is better. Silver is the top 5% of teams (the cutoff shown before), bronze the top 10%. We hold a medal while our line is below its line.</div>'),
 ('<span><i class="key dash"></i>Top 5% cutoff</span></div><div id="c_score">',
  '<span><i class="key dash"></i>Silver medal line (top 5%)</span><span><i class="key dots" style="border-color:var(--s2)"></i>Bronze medal line (top 10%)</span></div><div id="c_score">'),
 # tooltip keys: dashed or dotted like the line
 ("if(r.dash)k.classList.add('dash');s.appendChild(k)}","if(r.dash){k.classList.add(r.dash==='dots'?'dots':'dash');k.style.borderColor=r.color}s.appendChild(k)}"),
 # rank chip and margin tile
 ("let chip=null;if(lb.rank){const inside=lb.rank<=lb.cut_rank;chip=h('span','chip '+(inside?'good':'bad'),(inside?'✓ Inside top 5%':'✕ Outside top 5%'))}",
  "let chip=null;if(lb.rank){const silver=lb.rank<=lb.cut_rank,bronze=lb.bronze_rank&&lb.rank<=lb.bronze_rank;chip=h('span','chip '+(silver?'good':bronze?'warn':'bad'),silver?'✓ Silver zone (top 5%)':bronze?'▲ Bronze zone (top 10%)':'✕ Outside the medals')}"),
 ("add('Margin to the cutoff',m==null?'–':(m>=0?m+' steps':'−'+(-m)+' steps'),lb.cut?'cutoff '+fmt(lb.cut)+' at rank '+fmt(lb.cut_rank):'');",
  "const mb=lb.bronze&&sub?lb.bronze-sub:null,sg=v=>v>=0?v+' steps':'−'+(-v)+' steps';\n  add('Margin to the silver line',m==null?'–':sg(m),mb==null?(lb.cut?'silver '+fmt(lb.cut)+' at rank '+fmt(lb.cut_rank):''):'bronze line: '+sg(mb)+' behind us'.replace(mb<0?' behind us':'\\u0000',' (we are outside)'));"),
 # line chart: dash pattern per series and a name at the right end
 ("'stroke-dasharray':s.dash?'6 4':''}));","'stroke-dasharray':s.dash==='dots'?'1 5':s.dash?'6 4':''}));"),
 ("const last=p[p.length-1];svg.appendChild(el('circle',{cx:s.extend?x(opt.t1):x(last[0]),cy:y(last[1]),r:4,fill:s.color,stroke:css('--surface'),'stroke-width':2}))}",
  "const last=p[p.length-1];svg.appendChild(el('circle',{cx:s.extend?x(opt.t1):x(last[0]),cy:y(last[1]),r:4,fill:s.color,stroke:css('--surface'),'stroke-width':2}));\n    if(s.tag){const ty=y(last[1])+(s.tagBelow?16:-8);svg.appendChild(el('text',{x:W-m.r-10,y:Math.min(H-m.b-4,Math.max(m.t+10,ty)),'text-anchor':'end',class:'strong'},s.tag+' '+opt.yfmt(last[1])))}}"),
 ("function scoreChart(d){const node=$('c_score'),sp=d.score_hist,lb=d.lb_hist;if(","function scoreChart(d){const node=$('c_score'),sp=d.score_hist,lb=d.lb_hist,br=d.lb_bronze||[];if("),
 ("const vis=sp.filter(p=>p[0]>=t0).concat(lb.filter(p=>p[0]>=t0)).map(p=>p[1]);","const vis=sp.filter(p=>p[0]>=t0).concat(lb.filter(p=>p[0]>=t0),br.filter(p=>p[0]>=t0)).map(p=>p[1]);"),
 ("series:[{name:'Top 5% cutoff',color:css('--ink2'),dash:true,pts:lb,extend:true},{name:'Our submitted score',color:css('--s1'),step:true,extend:true,pts:ours}]})}",
  "series:[{name:'Bronze medal line (top 10%)',tag:'Bronze',color:css('--s2'),dash:'dots',pts:br,extend:true},{name:'Silver medal line (top 5%)',tag:'Silver',color:css('--ink2'),dash:true,pts:lb,extend:true},{name:'Our submitted score',tag:'Us',tagBelow:true,color:css('--s1'),step:true,extend:true,pts:ours}]})}"),
])
print('patched')
