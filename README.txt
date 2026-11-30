COT 5405: Minimum Vertex Cover
Mahad Mohtashim and Unzeela Tauqir

Compare exact edge-branching branch and bound with greedy maximal-matching
2-approximation. No algorithm library implements either solver for us.

REPRODUCE (Python 3.10+; run commands from this directory)
  python3 -m pip install -r requirements.txt
  python3 -m unittest discover -v
  python3 experiments.py --timeout 2 --repeats 5
  python3 analyze.py
  python3 build_report.py

The complete experiment may take several minutes. --timeout controls EACH exact
call, including its untimed warm-up. After the first timed timeout for an
instance, later exact repetitions are skipped. Only optimal=True certifies a
minimum cover; otherwise cover_size is a feasible incumbent, not an optimum.
The deadline is checked at each node, so work inside one node can overrun it.

Re-running overwrites existing results. Delivered data are actual local timings.
Absolute runtime is machine-dependent. Exact input generation is specified by
experiments.py, Python's random.Random, fixed seeds, and seeded edge shuffling.
raw.csv records EVERY timing repetition; seconds is per algorithm invocation,
even for batched greedy measurements. Graph creation, validation, calibration,
CSV writing, and plotting are excluded. Five repetitions are the default.
instances.csv aggregates repetitions for each graph/algorithm. Curves aggregate
three per-instance medians except for the large suite (one seed per cell).
Shaded ranges are NOT confidence intervals. See report for details and limits.

FILES
algorithms.py        Implementations and feasibility validator
experiments.py       Fixed suite, batch calibration, runtime capture
test_algorithms.py   Independent exhaustive oracle and regression checks
analyze.py           Aggregated data and five figures
build_report.py      Rebuild PDF and editable plain-text report from data
results/             Raw CSV, instance CSV, run metadata and summary
figures/             Report graphs (PNG)
Minimum_Vertex_Cover_Report.pdf   Submission report
Minimum_Vertex_Cover_Report.txt   Editable text companion

ALGORITHM USAGE
  from algorithms import exact_cover, greedy_cover
  edges = [(0,1), (1,2), (0,2)]
  greedy = greedy_cover(3, edges)
  exact = exact_cover(3, edges, timeout=2)
  print(greedy, exact.cover, exact.optimal)

Precondition: n >= 0; simple undirected edges with integer vertices in [0,n).
The timed functions assume valid inputs. An empty graph's approximation ratio
is undefined and excluded from ratio summaries. All vertices have equal cost.
