import subprocess,re,glob,os
for r in ('moranzavdi/santa-2026-o-engine-log','moranzavdi/santa-2026-own-value-set-annealer','moranzavdi/vqcc-33-66603-public-lb-carry-reuse-explained','moranzavdi/no-such-notebook-xyz'):
    h=subprocess.run(['curl','-s','-w','HTTP%{http_code}','https://www.kaggle.com/code/'+r],capture_output=True,text=True).stdout
    print(r,h[-7:],len(h),re.findall('<title>([^<]*)',h)[:1])
K=glob.glob(os.path.expanduser('~/Library/Python/*/bin/kaggle'))[0]
o=''.join(subprocess.run([K,'kernels','list','--competition','santa-2026','--sort-by','dateRun','--page-size','100','-p',str(p)],capture_output=True,text=True).stdout for p in (1,2))
print('competition list rows',o.count('\n'),'ours listed','santa-2026-o-engine-log' in o,'known-private listed','own-value-set-annealer' in o)
