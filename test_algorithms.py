"""Independent exhaustive oracle, known families, approximation and timeout checks."""
import itertools
import random
import unittest
from algorithms import exact_cover, greedy_cover, is_cover


def oracle(n, edges):
    for k in range(n+1):
        for subset in itertools.combinations(range(n), k):
            c = set(subset)
            if is_cover(n, edges, c):
                return k


class Correctness(unittest.TestCase):
    def check_graph(self, n, edges):
        expected = oracle(n, edges)
        exact = exact_cover(n, edges)
        greedy = greedy_cover(n, edges)
        self.assertTrue(exact.optimal)
        self.assertTrue(is_cover(n, edges, exact.cover))
        self.assertTrue(is_cover(n, edges, greedy))
        self.assertEqual(len(exact.cover), expected)
        self.assertLessEqual(len(greedy), 2 * expected)

    def test_every_labeled_graph_through_five_vertices(self):
        for n in range(6):
            possible = list(itertools.combinations(range(n),2))
            for mask in range(1 << len(possible)):
                self.check_graph(n, [e for i,e in enumerate(possible) if mask >> i & 1])

    def test_seeded_random_graphs(self):
        rng = random.Random(5405)
        for n in range(6,11):
            for _ in range(40):
                self.check_graph(n, [e for e in itertools.combinations(range(n),2) if rng.random()<.4])

    def test_timeout_is_not_optimal(self):
        edges = [(0,1), (1,2), (2,0)]
        result = exact_cover(3, edges, timeout=0)
        self.assertFalse(result.optimal)
        self.assertTrue(is_cover(3, edges, result.cover))

if __name__ == '__main__':
    unittest.main()
