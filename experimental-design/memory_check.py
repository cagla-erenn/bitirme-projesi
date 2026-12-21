"""Supporting experiment for the discrepancy analysis.

For one graph per (topology, V) it measures
  * the memory used by the adjacency lists (tracemalloc),
  * the time per adjacency entry of a plain sequential scan over all lists,
  * the time per adjacency entry of BFS.
If the cost per entry grows with the size of the graph even for the plain
scan, the growth comes from the memory system, not from the algorithm.
"""
import csv, gc, random, statistics, time, tracemalloc
from graph_generator import generate, edge_count
from algorithms import bfs
from benchmark import timed


def scan(adj, s):
    n = 0
    for lst in adj:
        for w, wt in lst:
            n += 1
    return n


def main():
    with open("memory_check.csv", "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(["topology", "V", "E", "adj_entries", "adj_MB", "scan_ns_per_entry", "bfs_ns_per_entry"])
        for topo in ("sparse", "medium", "dense"):
            for v in (250, 500, 1000, 2000, 4000):
                seed = 7 * 10**6 + v
                gc.collect(); tracemalloc.start()
                adj, e = generate(v, edge_count(topo, v), seed)
                mem = tracemalloc.get_traced_memory()[0]; tracemalloc.stop()
                s = random.Random(seed).randrange(v)
                ent = 2 * e
                scan(adj, s); bfs(adj, s)
                ts = statistics.median([timed(scan, adj, s) for _ in range(5)])
                tb = statistics.median([timed(bfs, adj, s) for _ in range(5)])
                row = [topo, v, e, ent, f"{mem / 2**20:.1f}", f"{ts / ent * 1e9:.1f}", f"{tb / ent * 1e9:.1f}"]
                out.writerow(row); print(row, flush=True)
                del adj


if __name__ == "__main__":
    main()
