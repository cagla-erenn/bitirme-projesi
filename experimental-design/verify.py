"""Correctness checks before any time is measured."""
import random
from graph_generator import generate, is_connected, edge_count, TOPOLOGIES
from algorithms import bfs, dijkstra_heap, dijkstra_array


def unit(adj):
    return [[(w, 1) for w, _ in a] for a in adj]


def main():
    checks = 0
    for topo in TOPOLOGIES:
        for v in (20, 60, 150):
            for seed in range(5):
                adj, e = generate(v, edge_count(topo, v), seed)
                assert e == edge_count(topo, v) and is_connected(adj)
                assert all(w != u for u in range(v) for w, _ in adj[u])          # no self-loops
                assert all(len({w for w, _ in a}) == len(a) for a in adj)      # no parallel edges
                s = random.Random(seed).randrange(v)
                h, a = dijkstra_heap(adj, s), dijkstra_array(adj, s)
                assert h == a                                                  # both Dijkstra versions agree
                assert bfs(adj, s) == dijkstra_heap(unit(adj), s)              # BFS = Dijkstra with weight 1
                checks += 1
    print(f"all {checks} correctness checks passed")


if __name__ == "__main__":
    main()
