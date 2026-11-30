"""Run from this directory: python3 experiments.py. Saves all individual timings."""
import argparse
import csv
import json
import os
import platform
import random
import statistics
import subprocess
import sys
from pathlib import Path
from time import perf_counter, perf_counter_ns
from algorithms import exact_cover, greedy_cover, is_cover


def graph(n, family, p, seed):
    rng = random.Random(seed)
    if family == 'random':
        edges = [(u,v) for u in range(n) for v in range(u+1,n) if rng.random()<p]
    elif family == 'path':
        edges = [(u,u+1) for u in range(n-1)]
    elif family == 'cycle':
        edges = [(u,u+1) for u in range(n-1)] + [(0,n-1)]
    elif family == 'complete':
        edges = [(u,v) for u in range(n) for v in range(u+1,n)]
    elif family == 'bipartite':
        edges = [(u,v) for u in range(n//2) for v in range(n//2,n) if rng.random()<.3]
    rng.shuffle(edges)  # Edge order is seeded and shared by both algorithms.
    return edges


def run(timeout, repeats):
    Path('results').mkdir(exist_ok=True)
    metadata = dict(python=sys.version, platform=platform.platform(), machine=platform.machine(),
                    processor=platform.processor(), logical_cpus=os.cpu_count(),
                    timer=str(__import__('time').get_clock_info('perf_counter')),
                    timeout_seconds=timeout, repetitions=repeats, seeds=[5405,5406,5407],
                    greedy_target_batch_seconds=.01)
    if sys.platform == 'darwin':
        cpu = subprocess.check_output(['sysctl','-n','machdep.cpu.brand_string'], text=True).strip()
        mem = int(subprocess.check_output(['sysctl','-n','hw.memsize'], text=True))
        metadata['hardware'] = f'{cpu}, {mem / 2**30:g} GiB memory'
    Path('results/environment.json').write_text(json.dumps(metadata, indent=2))
    fields = ['id','family','n','m','p','seed','algorithm','repeat','seconds','batch','cover_size','optimal','nodes','pruned']
    with open('results/raw.csv','w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=fields); writer.writeheader()
        cases = [(n,'random',p,s) for p in [.1,.3,.5,.8] for n in [8,12,16,20,24,28,32] for s in [5405,5406,5407]]
        cases += [(n,f,0,s) for f in ['path','cycle','complete','bipartite'] for n in [8,16,24,32] for s in [5405,5406,5407]]
        cases += [(n,'random',p,5405) for p in [.001,.01] for n in [100,300,1000,3000]]
        for index,(n,family,p,seed) in enumerate(cases):
            edges = graph(n,family,p,seed)
            base = dict(id=f'{family}-{n}-{p}-{seed}',family=family,n=n,m=len(edges),p=p,seed=seed)
            greedy_cover(n,edges) # untimed warm-up
            batch = 1
            while True:
                start = perf_counter()
                for _ in range(batch): greedy_cover(n,edges)
                if perf_counter()-start >= .01: break
                batch *= 2
            gs = None
            # Alternate measurement order to reduce a fixed ordering bias.
            order = ['exact','greedy'] if index % 2 else ['greedy','exact']
            es = None
            for algorithm in order:
                if algorithm == 'greedy':
                    for rep in range(repeats):
                        start=perf_counter_ns()
                        for _ in range(batch): result=greedy_cover(n,edges)
                        elapsed=(perf_counter_ns()-start)/1e9/batch
                        assert is_cover(n,edges,result)
                        gs=len(result)
                        writer.writerow(dict(base,algorithm='greedy',repeat=rep,seconds=elapsed,batch=batch,cover_size=gs,optimal='',nodes='',pruned=''))
                elif n <= 32:
                    exact_cover(n,edges,timeout) # untimed warm-up, same cap
                    for rep in range(repeats):
                        start=perf_counter_ns(); result=exact_cover(n,edges,timeout)
                        elapsed=(perf_counter_ns()-start)/1e9
                        assert is_cover(n,edges,result.cover)
                        if result.optimal: es=len(result.cover)
                        writer.writerow(dict(base,algorithm='exact',repeat=rep,seconds=elapsed,batch=1,cover_size=len(result.cover),optimal=result.optimal,nodes=result.nodes,pruned=result.pruned))
                        if not result.optimal: break
            if es is not None: assert es <= gs <= 2*es
            f.flush()
            if index % 20 == 0: print(f'{index+1}/{len(cases)} cases',flush=True)
    print('Saved results/raw.csv',flush=True)

if __name__ == '__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--timeout',type=float,default=2.0); parser.add_argument('--repeats',type=int,default=5)
    args=parser.parse_args()
    if args.timeout <= 0 or args.repeats < 1: parser.error('Use positive timeout and repetitions')
    run(args.timeout,args.repeats)
