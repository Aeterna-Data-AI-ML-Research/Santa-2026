import subprocess, sys, glob, os, time
from concurrent.futures import ThreadPoolExecutor
K=glob.glob(os.path.expanduser('~/Library/Python/*/bin/kaggle'))[0]
out=sys.argv[1]
ds="""ishankarnick/santa-2026-frontier-programs prvsiyan/santa-is-not-happy-programs boruikang/santa-2026-leaderboard-and-baseline-intel ghazarosbarseghyan91/santa-2026-kg-state leoprovorov/santa-2026-ice-and-fire-programs goodpjw2008/santa-2026-dag-lns-programs ozertuu/santa-2026-sota-portfolio-programs alexchilton/santa-2026-rudolph-programs sefacicek46/santa-2026-hyperwalk-programs-127988 ghazarosbarseghyan91/santa-2026-program-pool georgymamarin/santa-2026-two-program-lineages lucifer19/elf-calculator-x-ray-programs viktorbarbarich/santa-2026-best-programs-explained viktorbarbarich/santa-2026-value-graph-lns-programs evgendvorkin/santa-2026-arithmetic-program-atlas aristophanivan/santa-2026-slowcool-124153 royalacecat/santa-2026-fusion-frontier-data coltondowning/santa-2026-public-frontier-bank sonamwangzerlepcha/santa-2026-program-pool mikhail84/santa-2026-exact fleongg/santa-2026-slow-cooling-engine-and-programs zacplischka/santa-2026-puzzle-improvement-history""".split()
ks="""katsudonchan/124-120-santa-verified-public-lab alexchilton/rudolph-the-red-nosed-register-allocator ozertuu/santa-2026-public-frontier-lb-124-130 prvsiyan/santa-is-not-happy farshidamira/opprime-six-public-programs-in-1-place boruikang/santa-2026-live-intel-frontier-lb-124-130 gamerdsinghvi/santa-2026-triwalk-live-annealing-lb-124-130 omralinovtllama/santa-2026-20-dead-ends-measured-lb-124-130 avazaku/elf-calc-register-pressure-search goodpjw2008/santa-2026-gap-guided-gpu-rebuild-lb-124-130 dennis6886/santa-2026-elf-calculator-public-merge ghazarosbarseghyan91/santa-2026-verified-merge ghazarosbarseghyan91/santa-2026-error-chunk-merge leoprovorov/engine-race-triwalk-vs-value-set-lns leoprovorov/cut-regrow-value-set-search-santa-2026 danielwycoff/santa-2026-solver-progression-v6-124-147 sefacicek46/santa-2026-beam-dict-open-frontier-lb-124-130 sefacicek46/santa-2026-hyperwalk-pollard-rho-lb-124-130 viktorbarbarich/search-animated-in-3blue1brown-style-124-134 lucifer19/santa-2026-the-elf-calculator-x-ray""".split()
def go(j):
    kind,ref=j; d=os.path.join(out,kind+'_'+ref.replace('/','__')); os.makedirs(d,exist_ok=True)
    cmd=[K,'datasets','download',ref,'-p',d,'--unzip','-q'] if kind=='ds' else [K,'kernels','output',ref,'-p',d]
    t=time.time()
    try: r=subprocess.run(cmd,capture_output=True,text=True,timeout=100); rc=r.returncode; e=(r.stderr or r.stdout)[-120:] if rc else ''
    except subprocess.TimeoutExpired: rc='timeout'; e=''
    n=sum(len(f) for _,_,f in os.walk(d))
    return f"{rc} {time.time()-t:4.0f}s files={n} {kind} {ref} {e!r}"
with ThreadPoolExecutor(12) as ex:
    for l in ex.map(go,[('ds',x) for x in ds]+[('k',x) for x in ks]): print(l,flush=True)
