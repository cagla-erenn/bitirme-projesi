"""Measures the execution time of BFS, Dijkstra (heap) and Dijkstra (array).

For every topology and every V: 5 different graphs (seeds), on each graph
1 untimed warm-up run and 5 timed runs per algorithm. Garbage collection is
switched off while timing. Results: results_raw.csv (every run) and
results.csv (one row per graph, median of the 5 runs).
"""
import csv, gc, platform, random, statistics, sys, time
from graph_generator import generate, edge_count, density, TOPOLOGIES
from algorithms import (bfs, dijkstra_heap, dijkstra_array,
                        bfs_count, dijkstra_heap_count, dijkstra_array_count)

V_VALUES = (250, 500, 1000, 2000, 4000)
GRAPHS = 5
REPS = 5
ALGOS = (("BFS", bfs), ("DijkstraHeap", dijkstra_heap), ("DijkstraArray", dijkstra_array))


def timed(fn, adj, s):
    gc.disable()
    try:
        t0 = time.perf_counter()
        fn(adj, s)
        return time.perf_counter() - t0
    finally:
        gc.enable()


def main():
    print(sys.version.split()[0], platform.platform(), flush=True)
    raw = open("results_raw.csv", "w", newline="")
    per = open("results.csv", "w", newline="")
    rw, pw = csv.writer(raw), csv.writer(per)
    rw.writerow(["topology", "V", "graph", "E", "algorithm", "run", "time_s"])
    pw.writerow(["topology", "V", "graph", "E", "density", "source",
                 "bfs_s", "dijkstra_heap_s", "dijkstra_array_s",
                 "bfs_edge_scans", "heap_pushes", "heap_pops", "array_min_steps"])
    for topo in TOPOLOGIES:
        for v in V_VALUES:
            for g in range(1, GRAPHS + 1):
                seed = TOPOLOGIES.index(topo) * 10**6 + v * 10 + g
                adj, e = generate(v, edge_count(topo, v), seed)
                s = random.Random(seed).randrange(v)
                med = {}
                for name, fn in ALGOS:
                    fn(adj, s)                                   # warm-up, not measured
                    times = [timed(fn, adj, s) for _ in range(REPS)]
                    for r, t in enumerate(times, 1):
                        rw.writerow([topo, v, g, e, name, r, f"{t:.9f}"])
                    med[name] = statistics.median(times)
                hc, bc, ac = dijkstra_heap_count(adj, s), bfs_count(adj, s), dijkstra_array_count(adj, s)
                pw.writerow([topo, v, g, e, f"{density(v, e):.6f}", s,
                             f"{med['BFS']:.9f}", f"{med['DijkstraHeap']:.9f}", f"{med['DijkstraArray']:.9f}",
                             bc["edge_scans"], hc["heap_pushes"], hc["heap_pops"], ac["min_search_steps"]])
                per.flush(); raw.flush()
                print(f"{topo:6s} V={v:5d} g={g} E={e:8d}  bfs={med['BFS']*1e3:9.2f}ms  "
                      f"heap={med['DijkstraHeap']*1e3:9.2f}ms  array={med['DijkstraArray']*1e3:9.2f}ms", flush=True)
                del adj


if __name__ == "__main__":
    main()
