"""Random connected, undirected, weighted graph generator.

Scaling parameters of the experiment:
  V  : number of vertices
  E  : number of edges, chosen by the topology
       sparse : E = 4V                 (average degree 8)
       medium : E = round(V ** 1.5)    (average degree 2*sqrt(V))
       dense  : E = round(0.25 * V(V-1)/2)   (density 0.25)
"""
import math
import random

TOPOLOGIES = ("sparse", "medium", "dense")
MAX_WEIGHT = 100


def edge_count(topology, v):
    if topology == "sparse":
        return 4 * v
    if topology == "medium":
        return round(v ** 1.5)
    if topology == "dense":
        return round(0.25 * v * (v - 1) / 2)
    raise ValueError(topology)


def generate(v, e, seed):
    """Return (adj, e) where adj[u] = list of (w, weight).

    1) a random spanning tree makes the graph connected (V-1 edges),
    2) further distinct random edges are added until there are exactly e edges.
    No self-loops and no parallel edges are created.
    """
    max_e = v * (v - 1) // 2
    if not (v - 1 <= e <= max_e):
        raise ValueError("impossible edge count")
    rng = random.Random(seed)
    order = list(range(v))
    rng.shuffle(order)
    edges = set()
    for i in range(1, v):                      # random spanning tree
        a, b = order[i], order[rng.randrange(i)]
        edges.add((a, b) if a < b else (b, a))
    while len(edges) < e:                      # extra random edges
        a, b = rng.randrange(v), rng.randrange(v)
        if a != b:
            edges.add((a, b) if a < b else (b, a))
    adj = [[] for _ in range(v)]
    for a, b in edges:
        w = rng.randint(1, MAX_WEIGHT)
        adj[a].append((b, w))
        adj[b].append((a, w))
    return adj, len(edges)


def density(v, e):
    return 2 * e / (v * (v - 1))


def is_connected(adj):
    seen = [False] * len(adj)
    stack = [0]
    seen[0] = True
    while stack:
        u = stack.pop()
        for w, _ in adj[u]:
            if not seen[w]:
                seen[w] = True
                stack.append(w)
    return all(seen)
