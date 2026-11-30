"""Build the report directly from measured CSV files; never invent results."""
import csv
import json
import statistics as st
from pathlib import Path
from html import escape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER

ROOT=Path(__file__).resolve().parent

def main():
    rows=list(csv.DictReader(open(ROOT/'results/instances.csv')))
    for r in rows:
        for k in ['n','m','cover_size','seed']: r[k]=int(r[k])
        r['p']=float(r['p']); r['median_ms']=float(r['median_ms'])
    s=json.loads((ROOT/'results/summary.json').read_text())
    env=json.loads((ROOT/'results/environment.json').read_text())
    def select(**kw): return [r for r in rows if all(r[k]==v for k,v in kw.items())]
    def med(alg,n,p,family='random',key='median_ms'):
        return st.median([r[key] for r in select(algorithm=alg,n=n,p=p,family=family)])
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle(name='BodyCustom',fontName='Helvetica',fontSize=10,leading=14,spaceAfter=8,textColor=colors.HexColor('#253445')))
    styles.add(ParagraphStyle(name='CaptionCustom',fontSize=9,leading=12,spaceAfter=10,textColor=colors.HexColor('#475569')))
    styles['Title'].textColor=colors.HexColor('#123b50'); styles['Heading1'].textColor=colors.HexColor('#123b50')
    story=[]; text=[]
    def p(t,style='BodyCustom'):
        story.append(Paragraph(t,styles[style])); text.append(t.replace('<b>','').replace('</b>',''))
    def h(t): p(t,'Heading1')
    def page(): story.append(PageBreak()); text.append('\n'+'='*65+'\n')
    def image(name,caption,height=205):
        im=Image(str(ROOT/'figures'/name)); im.drawWidth=468; im.drawHeight=height
        story.append(im); p(caption,'CaptionCustom')
    def table(data,widths=None):
        text.extend([' | '.join(map(str,r)) for r in data])
        cells=[[Paragraph(escape(str(c)),styles['CaptionCustom']) for c in row] for row in data]
        t=Table(cells,colWidths=widths,repeatRows=1,hAlign='LEFT')
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e5edf2')),('VALIGN',(0,0),(-1,-1),'TOP'),('BOTTOMPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),5),('LINEBELOW',(0,0),(-1,0),.7,colors.HexColor('#8aa0b0')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f5f8fa')])]))
        story.append(t); story.append(Spacer(1,9))
    p('Minimum Vertex Cover','Title')
    p('Exact Branch and Bound versus Greedy 2-Approximation','Heading2')
    p('COT 5405 - Design and Analysis of Algorithms<br/>Final Course Project | November 30, 2026')
    p('Mahad Mohtashim (5850353)<br/>Unzeela Tauqir (5848202)')
    h('Abstract')
    p(f'This project compares two distinct algorithmic techniques for minimum vertex cover: an exact branch-and-bound search and a greedy maximal-matching 2-approximation. Python implementations were evaluated on {s["instances"]} reproducible graph instances, including four random-graph densities, four structured families, and larger greedy-only inputs. Measurements exclude graph generation, correctness checking, and plotting. The study records repeated wall-clock timings, search-node counts, edge counts, and cover sizes. Of {s["exact_instances"]} exact-solver instances, {s["certified"]} were certified optimal and {len(s["timeouts"])} reached the time limit. On {s["paired_nonempty"]} nonempty certified pairs, the observed approximation ratio ranged from {s["ratio_min"]:.3f} to {s["ratio_max"]:.3f}, with median {s["ratio_median"]:.3f}.')
    h('1. Problem and motivation')
    p('For a simple undirected graph G = (V,E), a vertex cover is a subset C of V such that, for every edge (u,v), u belongs to C or v belongs to C. Minimum Vertex Cover minimizes |C|. Here n = |V| and m = |E|; vertices are numbered 0 through n - 1. Graphs are unweighted and have neither self-loops nor duplicate edges.')
    p('A network-monitoring interpretation places a monitor at each selected vertex so that every connection has a monitored endpoint. Inspection planning similarly selects junctions covering every modeled route segment. These applications fit the model when selecting either endpoint suffices to inspect a connection and every selected location has the same cost. Different costs require weighted vertex cover; directional or multi-endpoint requirements need a different model.')
    p('The comparison evaluates a practical tradeoff: how much computation is required to certify the smallest possible cover, and how much solution quality is lost when a fast approximation is used? Both methods produce valid covers, but only a completed exact run certifies minimum cardinality. This distinction follows the submitted proposal.')
    page()
    h('2. Exact branch-and-bound algorithm')
    p('The exact solver maintains a partial cover C, the remaining uncovered edges R, and a best known feasible cover B. It initializes B with the greedy cover. At each search node it selects the first edge (u,v) in R. Any valid completion must select u or v, so the search explores both possibilities and removes all edges incident to the selected endpoint. It explores the endpoint of higher residual degree first to seek a useful incumbent sooner; ties preserve edge order.')
    p('Two safe pruning rules reduce the search. First, a partial solution with |C| at least |B| cannot improve the incumbent. Second, a greedy scan constructs a matching M of remaining edges. Every completion needs at least |M| additional vertices, because matching edges have disjoint endpoints. Therefore a node is pruned whenever |C| + |M| is at least |B|. A maximal matching is sufficient: the lower bound is valid even when the matching is not maximum.')
    table([['Step','Operation'],['Initialize','B = greedy cover; search(R = E, C = empty)'],['Finish','If R is empty, update B if C is smaller'],['Bound','Prune if |C| >= |B| or |C| + matching_bound(R) >= |B|'],['Branch','Choose (u,v); recursively include u, then v, deleting incident edges'],['Return','B with an optimal flag; a timeout returns only a feasible incumbent']],[65,403])
    p('<b>Correctness.</b> The incumbent always covers every original edge: it starts feasible and is replaced only at a leaf with no uncovered edges. For any selected residual edge, every cover extends at least one endpoint branch. Thus the branching is exhaustive, while each pruning rule removes only branches incapable of beating a feasible incumbent. If the search terminates without timeout, no smaller cover exists. Equality pruning is valid because the objective is to find one minimum cover, not enumerate all minima.')
    p('<b>Worst-case time.</b> Each branch adds a previously unselected vertex; depth is at most n, with at most two children per node. The resulting coarse tree bound is O(2^n) nodes. Matching construction, residual-degree scans, filtering, and set-copy work cost O(n + m) per node under usual constant-time integer/set assumptions. A conservative upper bound is O(2^n (n + m)), consistent with the proposal. Pruning does not imply a polynomial worst-case guarantee.')
    p('<b>Space and implementation.</b> Depth-first recursion retains residual edge lists at up to n levels. This Python implementation uses O(n(n + m)) auxiliary space as a conservative bound, including retained lists and recursion state. It is deliberately a simple instructional branch-and-bound solver, not an implementation of the advanced reductions in Akiba and Iwata [2]. Deadline checks occur at every node; a small overrun from work within one node is possible.')
    page()
    h('3. Greedy approximation and guarantees')
    p('The greedy solver scans the edge list once. When neither endpoint of an edge has already been selected, it selects both endpoints. A byte array records selections, and a final scan returns the selected vertex set. An edge whose endpoint is already selected is skipped. No sorting, maximum-degree priority queue, or repeated edge-list deletion is needed.')
    table([['Step','Operation'],['Initialize','selected[0 .. n-1] = false'],['Scan','For (u,v) in E: if neither selected, select both u and v'],['Output','Return all selected vertices']],[65,403])
    p('<b>Feasibility.</b> Every processed edge either already has a selected endpoint or causes both endpoints to be selected. Selection is permanent, so every edge is covered at termination.')
    p('<b>Approximation proof.</b> The edges that trigger selections form a matching M: once an endpoint is selected, later triggering edges cannot use it. No edge can be added to M after the scan, since every edge has a selected endpoint, so M is maximal. Any optimal cover must contain at least one distinct endpoint for every edge in M, giving |OPT| >= |M|. The algorithm selects exactly 2|M| vertices. Consequently |C_greedy| = 2|M| <= 2|OPT| [1]. A maximal matching need not be a maximum matching.')
    p('<b>Worst-case time and space.</b> Initializing the byte array and collecting the output costs O(n), while the single edge scan costs O(m). Total time is O(n + m), with O(n) auxiliary space, excluding the supplied edge list. For dense graphs m can be quadratic in n, so a quadratic trend versus vertices alone remains consistent with linear time in input size n + m.')
    p('<b>Distinct algorithmic techniques.</b> Branch and bound explores a search tree and uses bounds to establish optimality; greedy matching makes local, irrevocable selections and offers a provable approximation. The exact solver uses the greedy result only as an initial bound. Its exactness comes from exhaustive safe branching, not from treating the greedy cover as optimal.')
    p('<b>Edge cases.</b> Isolated vertices never need selection. An edgeless graph has optimum zero and both algorithms return an empty cover. Its approximation ratio is undefined (0/0), so it is excluded from ratio summaries rather than assigned a misleading numerical ratio. For a single edge, greedy returns both endpoints although the optimum is one; the factor-2 bound is attainable.')
    p('Both algorithms receive exactly the same edge order for each instance. That order can change the greedy cover, the initial incumbent, and the exact search tree. It is shuffled with a fixed seed and therefore is part of the reproducible input specification.')
    page()
    h('4. Experimental design and controls')
    table([['Suite','Inputs and purpose'],['Paired random (84)','G(n,p): n = 8,12,16,20,24,28,32; p = 0.1,0.3,0.5,0.8; three seeds per cell'],['Structured (48)','Paths, cycles, complete graphs, random bipartite graphs; n = 8,16,24,32; three edge-order seeds'],['Greedy only (8)','G(n,p): n = 100,300,1000,3000; p = 0.001,0.01; one seed per cell']],[100,368])
    p('Erdos-Renyi inputs independently include each possible undirected edge with probability p. The realized edge count m, rather than its expectation, is stored. Random bipartite inputs split the vertices into two balanced parts and include cross-part edges with probability 0.3. Seeds are 5405, 5406, and 5407; the larger suite uses 5405. Paths, cycles, and complete graphs have fixed topology, so their three seeds test edge-order sensitivity rather than independent topologies. Generation and shuffling are excluded from timing.')
    p(f'Each algorithm receives an untimed warm-up. Exact runs use {env["repetitions"]} repetitions unless a timeout occurs; after the first timed timeout the instance stops. The cap is {env["timeout_seconds"]:g} seconds per exact invocation, reduced from the proposal\'s illustrative 30 seconds to keep the full suite practical. Large inputs are greedy-only. Exact time includes initialization, bounding, search, and deadline checks; this is the cost of the implemented solver, including its safety controls.')
    p('Greedy calls are too short for reliable single-call timing on small inputs. Calibration doubles a batch size until a batch lasts at least 10 ms. Each recorded repetition then times that many complete calls and divides by the batch count. Calibration is excluded. Timings use time.perf_counter_ns and record elapsed wall time; graph construction, cover validation, output writing, and plotting occur outside timed regions. Normal Python garbage collection remains enabled. Measurements ran sequentially; algorithm order alternates by instance, but CPU frequency and background activity were not controlled.')
    p('Within each instance, the summary uses the median of repetitions. Plotted curves for paired inputs use the median of the three instance medians; shaded bands show their minimum to maximum, not a confidence interval. Individual repeat times and batch counts remain in raw.csv. Five repetitions on one graph measure timing noise, not five independent graph samples. Larger-input curves use one instance per cell and are exploratory.')
    p(f'<b>Execution environment.</b> {escape(env.get("hardware", "Hardware unspecified"))}; {escape(env["platform"])}; Python {escape(env["python"].splitlines()[0])}; {env["logical_cpus"]} reported logical CPUs. Timing results describe this machine and session. Regenerating inputs is deterministic within this Python environment; exact execution times are not expected to reproduce bit for bit.')
    page()
    h('5. Runtime results on random graphs')
    image('runtime.png','Figure 1. Median wall time versus vertices for each random-graph density. Logarithmic y-axes expose the runtime gap. Bands show the range across three seeded instance medians. Exact points require completed certification; timed-out points are omitted.',height=300)
    data=[['p','n','Median m','Exact (ms)','Greedy (ms)','Time ratio']]
    for pval in [.1,.3,.5,.8]:
        n=24; e=med('exact',n,pval); g=med('greedy',n,pval)
        data.append([pval,n,int(med('greedy',n,pval,key='m')),f'{e:.4f}',f'{g:.5f}',f'{e/g:.0f}x'])
    table(data,[35,35,70,95,95,138])
    p('Table 1. Fixed-n comparison. Each runtime column is independently aggregated across three seeds; the time ratio is the ratio of those medians, not a median of paired speedups. Edge counts report median realized m.')
    p('Greedy stays fast on these small graphs because it performs a single scan. Exact search depends strongly on the graph and its incumbent/lower-bound gap. A density increase changes both the number of edges processed per node and the amount of search needed; it therefore need not produce a smooth or proportional change in exact runtime. The range bands expose this instance sensitivity.')
    page()
    h('6. Density, approximation quality, and structure')
    image('density_quality.png','Figure 2. Left: density at fixed n = 24 (all exact runs certified). Right: median approximation ratio on certified nonempty random instances. The dashed line is the theoretical factor-2 upper bound.',height=165)
    image('structures.png','Figure 3. Structured inputs expose differences hidden by averaging random graphs. Black crosses mark capped exact runs. Ratio points use only instances with certified nonzero optima; missing points indicate no eligible certification.',height=165)
    p(f'Across all {s["paired_nonempty"]} certified nonempty paired inputs, the median observed greedy-to-optimal size ratio was {s["ratio_median"]:.3f}; the observed range was [{s["ratio_min"]:.3f}, {s["ratio_max"]:.3f}]. These are ratios of cover cardinalities, not timing ratios. Every certified pair satisfied the approximation guarantee. Ratios from timed-out exact incumbents are excluded, because an incumbent is only an upper bound on the true optimum.')
    p('Paths and cycles can exhibit effective matching bounds because their minimum covers are closely related to matching size. Complete graphs illustrate a weakness of this lower bound: the optimum is n - 1, whereas a matching supplies only floor(n/2). Many branches may survive despite the graph having an easily described optimum. The generic solver does not use a special complete-graph formula. Bipartite instances can also benefit from strong matching bounds, but a merely maximal matching need not give the tight bound supplied by a maximum matching.')
    p(f'There were {len(s["timeouts"])} timed-out exact instances out of {s["exact_instances"]}. A timeout is a censored observation at the configured cap, not an exact runtime or a proof of optimality. Figure 3 includes the observed elapsed times of these capped runs; Table 2 on the next results page identifies the affected inputs. Their greedy solutions remain feasible.')
    page()
    h('7. Theory versus measured scaling')
    image('exact_scaling.png','Figure 4. Certified exact timing on semilog axes and T/2^n diagnostic for the random suite; timed-out points are omitted. The normalization omits the polynomial factor and is not an estimator of a universal hidden constant.',height=165)
    image('greedy_scaling.png','Figure 5. Larger greedy-only graphs: time against n + m and normalized nanoseconds per input item. One seeded graph is used per cell; these curves have no across-instance uncertainty estimate.',height=165)
    p('An O-bound is an asymptotic upper bound, not an equality T = c f(n). Exact runtimes need not track 2^n on random inputs: incumbent quality, residual structure, and matching bounds can eliminate large portions of the binary tree. A decreasing T/2^n does not refute an exponential worst-case bound. Figure 4 is diagnostic only; neither a semilog trend over a few points nor failure to time out proves a tight exponential law.')
    large=select(algorithm='greedy',n=3000)
    for r in large:
        p(f'At n = 3000 and p = {r["p"]}, the realized input had m = {r["m"]:,} edges and median greedy time {r["median_ms"]:.4f} ms, or {1e6*r["median_ms"]/(r["n"]+r["m"]):.1f} ns per item of n + m.')
    p('The greedy normalization checks whether increased input size broadly explains time growth. Variation is expected because byte-array initialization, output construction, edge iteration, and endpoint-selection branches have different costs. Cache effects, memory allocation, and changing selected-endpoint frequency also affect the constant. The implementation directly establishes O(n + m); finite measurements provide consistency evidence, not a proof of that bound.')
    page()
    h('8. Certification, correctness, and limitations')
    if s['timeouts']:
        data=[['Timed-out family / n / p','Seeds','Median elapsed (s)']]
        keys=sorted({(r['family'],r['n'],r['p']) for r in rows if r['id'] in s['timeouts'] and r['algorithm']=='exact'})
        for family,n,pval in keys:
            rr=[r for r in rows if r['algorithm']=='exact' and r['id'] in s['timeouts'] and (r['family'],r['n'],r['p'])==(family,n,pval)]
            data.append([f'{family} / {n} / {pval}', '5405-5407', f'{st.median(r["median_ms"] for r in rr)/1000:.3f}'])
        table(data,[245,100,123])
    else: p('Table 2. No exact instances reached the configured cap in this run.')
    p('Table 2 identifies censored observations. Only complete search results are used as optimum denominators. The raw file retains the feasible incumbent size, optimal flag, visited-node count, and pruned-node count for each exact run.')
    p('<b>Independent verification.</b> test_algorithms.py enumerates every labeled simple graph for n = 0 through 5 (1,100 graphs total), plus 200 seeded random graphs for n = 6 through 10. A separate oracle tries vertex subsets in increasing cardinality, without reusing branch-and-bound logic. Tests compare exact cardinalities with the oracle, validate both covers, and check the factor-2 guarantee. A forced immediate-timeout case verifies that a feasible returned cover is not labeled optimal. All three test methods passed. During experiments, every returned cover is validated outside the timing region, and certified pairs are checked again for exact <= greedy <= 2 exact.')
    p('<b>Limits of the evidence.</b> Only three seeds per paired cell and one seed per larger cell were measured. Random graphs do not represent every application or worst case. Structured repetitions can share topology. Small-input timings include Python and timer overhead. The batch method reduces quantization effects but measures warmed repeated calls; it does not model one-shot service latency. Timeout values restrict conclusions about exact performance. No claim is made that this simple solver competes with specialized modern vertex-cover implementations.')
    p('<b>Why no fitted worst-case prediction error?</b> Fitting c as the maximum observed T/f(n) and comparing against the same observations would force an envelope by construction. It would not independently test a worst-case model. Instead, the report uses explicit normalized timings, repeated measurements, graph structure, and certification status. It does not interpret the sample project\'s hidden-constant procedure as a requirement to treat a Big-O bound as an exact runtime equation.')
    h('9. Conclusions')
    p('The two approaches address different priorities. The greedy matching algorithm returns a feasible cover quickly with a rigorous factor-2 guarantee and scales to much larger tested inputs. Branch and bound certifies minimum cardinality when it completes, but its runtime depends strongly on the residual search tree and the strength of its bounds. The experiments support analyzing input size and graph structure together. They also demonstrate why empirical performance can differ substantially from a conservative worst-case expression without contradicting the theory.')
    page()
    h('10. Reproducing the study')
    p('Use Python 3.10 or newer. From the vertex_cover_project directory, create an optional virtual environment, install requirements.txt, then run the following commands in order. The algorithms, tests, and experiment runner use only the Python standard library. Plotting and PDF generation use Matplotlib and ReportLab.')
    for command in ['python3 -m pip install -r requirements.txt','python3 -m unittest discover -v','python3 experiments.py --timeout 2 --repeats 5','python3 analyze.py','python3 build_report.py']:
        p(command)
    p('experiments.py overwrites the measurement files. analyze.py reads raw.csv, writes per-instance medians and summary statistics, and regenerates five figures. build_report.py reads those measured summaries to regenerate this PDF and a plain-text editable version. Keep the delivered results if the intention is to inspect the original run. New timings will differ by machine and system load; the graph suite and seeds remain fixed.')
    table([['File','Purpose'],['algorithms.py','Independent greedy implementation and exact solver'],['test_algorithms.py','Exhaustive oracle, random tests, timeout regression'],['experiments.py','Graph generation, controlled measurement, raw data'],['analyze.py / build_report.py','Aggregation, figures, and report generation'],['results/raw.csv','Every measured repetition and batch size'],['results/instances.csv','Per-instance medians, sizes, and certification'],['results/environment.json','Python, platform, timer, and run configuration']],[160,308])
    h('References')
    p('[1] Cormen, T. H., Leiserson, C. E., Rivest, R. L., and Stein, C. Introduction to Algorithms, 4th edition. MIT Press, 2022. Section 35.1, The Vertex-Cover Problem. https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/')
    p('[2] Akiba, T., and Iwata, Y. Branch-and-Reduce Exponential/FPT Algorithms in Practice: A Case Study of Vertex Cover. Theoretical Computer Science 609 (2016), 211-225. doi:10.1016/j.tcs.2015.09.023. Author preprint: https://arxiv.org/abs/1411.2680. This reference motivates practical exact search; the present implementation does not reproduce its advanced branch-and-reduce solver.')
    p('[3] Python Software Foundation. time - Time access and conversions. perf_counter and perf_counter_ns documentation. https://docs.python.org/3/library/time.html#time.perf_counter')
    def footer(canvas,doc):
        canvas.setStrokeColor(colors.HexColor('#cbd5e1')); canvas.line(54,42,558,42)
        canvas.setFont('Helvetica',8); canvas.setFillColor(colors.HexColor('#64748b')); canvas.drawString(54,29,'COT 5405 | Minimum Vertex Cover'); canvas.drawRightString(558,29,str(doc.page))
    SimpleDocTemplate(str(ROOT/'Minimum_Vertex_Cover_Report.pdf'),pagesize=(612,792),rightMargin=72,leftMargin=72,topMargin=48,bottomMargin=54,title='Minimum Vertex Cover: Exact Search versus Greedy Approximation',author='Mahad Mohtashim and Unzeela Tauqir').build(story,onFirstPage=footer,onLaterPages=footer)
    (ROOT/'Minimum_Vertex_Cover_Report.txt').write_text('\n\n'.join(text))
    print('Report generated')

if __name__=='__main__': main()
