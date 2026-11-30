"""Aggregate genuine measurements, render figures, and write numerical summaries."""
import csv
import json
import statistics as st
from collections import defaultdict
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':150})
COLORS = {'exact':'#b34b39','greedy':'#176d88'}

def main():
    Path('figures').mkdir(exist_ok=True)
    raw=list(csv.DictReader(open('results/raw.csv')))
    groups=defaultdict(list)
    for r in raw: groups[(r['id'],r['algorithm'])].append(r)
    instances=[]
    for (iid,algorithm), rows in groups.items():
        r=rows[0]; times=[float(x['seconds']) for x in rows]
        instances.append(dict(id=iid,algorithm=algorithm,family=r['family'],n=int(r['n']),m=int(r['m']),p=float(r['p']),seed=int(r['seed']),median_ms=1000*st.median(times),min_ms=1000*min(times),max_ms=1000*max(times),cover_size=int(r['cover_size']),optimal=all(x['optimal']=='True' for x in rows) if algorithm=='exact' else None,nodes=st.median([int(x['nodes']) for x in rows]) if algorithm=='exact' else None,repetitions=len(rows)))
    with open('results/instances.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=instances[0].keys()); w.writeheader(); w.writerows(instances)
    def select(**kw): return [r for r in instances if all(r[k]==v for k,v in kw.items())]
    def curve(ax, rows, algorithm, xkey='n', norm=False):
        rows=[r for r in rows if algorithm != 'exact' or r['optimal']]
        xs=sorted({r[xkey] for r in rows}); ys=[]; low=[]; high=[]
        for x in xs:
            values=[r['median_ms']/(r['n']+r['m']) if norm else r['median_ms'] for r in rows if r[xkey]==x]
            ys.append(st.median(values)); low.append(min(values)); high.append(max(values))
        ax.plot(xs,ys,'o-',label=algorithm,color=COLORS[algorithm],markersize=4)
        ax.fill_between(xs,low,high,color=COLORS[algorithm],alpha=.14)
        ax.grid(alpha=.2)
    fig,axs=plt.subplots(2,2,figsize=(9,6),layout='constrained')
    for ax,p in zip(axs.flat,[.1,.3,.5,.8]):
        for alg in COLORS: curve(ax,[r for r in select(family='random',p=p,algorithm=alg) if r['n']<=32],alg)
        ax.set(title=f'G(n,p), p = {p}',xlabel='Vertices n',ylabel='Median time (ms)',yscale='log'); ax.legend()
    fig.savefig('figures/runtime.png'); plt.close(fig)
    fig,axs=plt.subplots(1,2,figsize=(9,3.4),layout='constrained')
    for alg in COLORS: curve(axs[0],select(family='random',n=24,algorithm=alg),alg,'p')
    axs[0].set(xlabel='Edge probability p (n = 24)',ylabel='Median time (ms)',yscale='log'); axs[0].legend()
    exact={r['id']:r for r in select(algorithm='exact') if r['optimal']}
    ratios=[]
    for p in [.1,.3,.5,.8]:
        xs=[]; ys=[]
        for n in [8,12,16,20,24,28,32]:
            values=[r['cover_size']/exact[r['id']]['cover_size'] for r in select(family='random',p=p,n=n,algorithm='greedy') if r['id'] in exact and exact[r['id']]['cover_size']>0]
            if values: xs.append(n); ys.append(st.median(values))
        axs[1].plot(xs,ys,'o-',label=f'p={p}',markersize=4)
    axs[1].axhline(2,color='gray',ls='--',label='Guarantee: 2'); axs[1].set(xlabel='Vertices n',ylabel='Greedy / optimal cover size',ylim=(.95,2.08)); axs[1].legend(fontsize=8,ncol=2)
    for ax in axs: ax.grid(alpha=.2)
    fig.savefig('figures/density_quality.png'); plt.close(fig)
    fig,axs=plt.subplots(1,2,figsize=(9,3.5),layout='constrained')
    for p in [.001,.01]:
        rows=select(family='random',algorithm='greedy',p=p)
        axs[0].plot([r['n']+r['m'] for r in rows],[r['median_ms'] for r in rows],'o-',label=f'p={p}')
        axs[1].plot([r['n'] for r in rows],[1e6*r['median_ms']/(r['n']+r['m']) for r in rows],'o-',label=f'p={p}')
    axs[0].set(xlabel='Input size n + m',ylabel='Median time (ms)'); axs[1].set(xlabel='Vertices n',ylabel='T / (n + m) (ns per input item)')
    for ax in axs: ax.legend(); ax.grid(alpha=.2)
    fig.savefig('figures/greedy_scaling.png'); plt.close(fig)
    fig,axs=plt.subplots(1,2,figsize=(9,3.5),layout='constrained')
    for p in [.1,.3,.5,.8]:
        rows=[r for r in select(family='random',algorithm='exact',p=p) if r['optimal']]
        xs=sorted({r['n'] for r in rows})
        axs[0].plot(xs,[st.median([r['median_ms'] for r in rows if r['n']==n]) for n in xs],'o-',label=f'p={p}')
        axs[1].plot(xs,[st.median([r['median_ms']/2**n for r in rows if r['n']==n]) for n in xs],'o-',label=f'p={p}')
    axs[0].set(xlabel='Vertices n',ylabel='Median exact time (ms)',yscale='log'); axs[1].set(xlabel='Vertices n',ylabel='T / 2^n (ms)',yscale='log')
    for ax in axs: ax.legend(fontsize=8); ax.grid(alpha=.2)
    fig.savefig('figures/exact_scaling.png'); plt.close(fig)
    fig,axs=plt.subplots(1,2,figsize=(9,3.5),layout='constrained')
    for family in ['path','cycle','complete','bipartite']:
        rows=select(algorithm='exact',family=family)
        xs=sorted({r['n'] for r in rows})
        axs[0].plot(xs,[st.median([r['median_ms'] for r in rows if r['n']==n]) for n in xs],'o-',label=family)
        ys=[]
        for n in xs:
            vals=[r['cover_size']/exact[r['id']]['cover_size'] for r in select(algorithm='greedy',family=family,n=n) if r['id'] in exact and exact[r['id']]['cover_size']]
            ys.append(st.median(vals) if vals else float('nan'))
        axs[1].plot(xs,ys,'o-',label=family)
    censored=[r for r in select(algorithm='exact') if not r['optimal']]
    if censored:
        axs[0].scatter([r['n'] for r in censored if r['family']!='random'],[r['median_ms'] for r in censored if r['family']!='random'],marker='x',s=70,color='black',label='Timeout (censored)',zorder=5)
    axs[0].set(xlabel='Vertices n',ylabel='Median exact time (ms)',yscale='log'); axs[1].set(xlabel='Vertices n',ylabel='Greedy / optimal cover size',ylim=(.95,2.08))
    for ax in axs: ax.legend(fontsize=8); ax.grid(alpha=.2)
    fig.savefig('figures/structures.png'); plt.close(fig)
    for r in select(algorithm='greedy'):
        if r['id'] in exact and exact[r['id']]['cover_size']:
            ratios.append(r['cover_size']/exact[r['id']]['cover_size'])
    summary=dict(instances=len({r['id'] for r in instances}),timing_rows=len(raw),exact_instances=len(select(algorithm='exact')),certified=len(exact),timeouts=[r['id'] for r in select(algorithm='exact') if not r['optimal']],ratio_min=min(ratios),ratio_median=st.median(ratios),ratio_max=max(ratios),paired_nonempty=len(ratios))
    Path('results/summary.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary,indent=2))

if __name__=='__main__': main()
