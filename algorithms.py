"""Minimum vertex cover on simple undirected graphs with vertices 0,...,n-1.
Input validation and graph generation are deliberately outside timed algorithms.
"""
from dataclasses import dataclass
from time import perf_counter


#GREEDY APPROXIMATION
def greedy_cover(n, edges):
    """Endpoints of a deterministic maximal matching; O(n+m) time/space."""
    selected = bytearray(n)
    for u, v in edges:
        if not selected[u] and not selected[v]:
            selected[u] = selected[v] = 1
    return {v for v in range(n) if selected[v]}


@dataclass
class ExactResult:
    cover: set
    optimal: bool
    nodes: int
    pruned: int

#EXACT BRAND AND BOUND
def exact_cover(n, edges, timeout=30.0):
    """
    Every cover contains u or v for an uncovered edge (u,v). A matching
    requires at least one distinct endpoint per matching edge. A timed-out
    result is only a feasible incumbent, never a certified optimum.
    """
    deadline = perf_counter() + timeout
    best = greedy_cover(n, edges)
    nodes = pruned = 0

    def search(remaining, chosen):
        nonlocal best, nodes, pruned
        if perf_counter() >= deadline:
            raise TimeoutError
        nodes += 1
        if not remaining:
            if len(chosen) < len(best):
                best = set(chosen)
            return
        if len(chosen) >= len(best):
            pruned += 1
            return
        matched = set()
        lower = 0
        for u, v in remaining:
            if u not in matched and v not in matched:
                matched.update((u, v))
                lower += 1
                if len(chosen) + lower >= len(best):
                    pruned += 1
                    return
        # First uncovered edge, explore its higher-degree endpoint first.
        u, v = remaining[0]
        du = sum(u in e for e in remaining)
        dv = sum(v in e for e in remaining)
        if dv > du:
            u, v = v, u
        for vertex in (u, v):
            chosen.add(vertex)
            search([(a,b) for a,b in remaining if a != vertex and b != vertex], chosen)
            chosen.remove(vertex)

    try:
        search(edges, set())
        return ExactResult(best, True, nodes, pruned)
    except TimeoutError:
        return ExactResult(best, False, nodes, pruned)


def is_cover(n, edges, cover):
    return all(0 <= v < n for v in cover) and all(u in cover or v in cover for u,v in edges)
