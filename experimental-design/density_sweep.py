"""Second experiment: fixed V = 2000, density varied from 0.01 to 1.0.

Shows how the ratio between the two Dijkstra implementations changes with
density (theory: heap O((V+E) log V), array O(V^2 + E)).
3 graphs per density, 1 warm-up and 5 timed runs per algorithm; median per graph.
"""
import csv, random, statistics
from graph_generator import generate
from algorithms import bfs, dijkstra_heap, dijkstra_array, dijkstra_heap_count
from benchmark import timed

V = 2000
DENSITIES = (0.01, 0.05, 0.10, 0.25, 0.50, 0.75, 1.00)
GRAPHS, REPS = 3, 5
ALGOS = (("bfs_s", bfs), ("dijkstra_heap_s", dijkstra_heap), ("dijkstra_array_s", dijkstra_array))


def main():
    with open("density_sweep.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["V", "density", "graph", "E", "bfs_s", "dijkstra_heap_s", "dijkstra_array_s", "heap_pushes"])
        for d in DENSITIES:
            e = round(d * V * (V - 1) / 2)
            for g in range(1, GRAPHS + 1):
                seed = 9 * 10**6 + int(d * 100) * 10 + g
                adj, e = generate(V, e, seed)
                s = random.Random(seed).randrange(V)
                row = [V, d, g, e]
                for _, fn in ALGOS:
                    fn(adj, s)
                    row.append(f"{statistics.median([timed(fn, adj, s) for _ in range(REPS)]):.9f}")
                row.append(dijkstra_heap_count(adj, s)["heap_pushes"])
                w.writerow(row); f.flush()
                print(row, flush=True)
                del adj


if __name__ == "__main__":
    main()
