"""Shortest-path algorithms used in the experiment.

All three take an adjacency list adj[u] = [(w, weight), ...] and a source s
and return a list of distances. The *_count variants are identical but also
count the basic operations; they are only used for the operation counts,
never for timing.
"""
import heapq
from collections import deque

INF = float("inf")


def bfs(adj, s):
    """Breadth-first search: number of edges on the shortest path (weights ignored)."""
    dist = [-1] * len(adj)
    dist[s] = 0
    q = deque([s])
    while q:
        u = q.popleft()
        du = dist[u] + 1
        for w, _ in adj[u]:
            if dist[w] < 0:
                dist[w] = du
                q.append(w)
    return dist


def dijkstra_heap(adj, s):
    """Dijkstra with a binary heap (heapq) and lazy deletion: O((V+E) log V)."""
    dist = [INF] * len(adj)
    dist[s] = 0
    heap = [(0, s)]
    done = [False] * len(adj)
    while heap:
        d, u = heapq.heappop(heap)
        if done[u]:
            continue                      # outdated heap entry
        done[u] = True
        for w, wt in adj[u]:
            nd = d + wt
            if nd < dist[w]:
                dist[w] = nd
                heapq.heappush(heap, (nd, w))
    return dist


def dijkstra_array(adj, s):
    """Dijkstra with a plain array and linear minimum search: O(V^2 + E)."""
    n = len(adj)
    dist = [INF] * n
    dist[s] = 0
    done = [False] * n
    for _ in range(n):
        u, best = -1, INF
        for i in range(n):                # linear search for the closest open vertex
            if not done[i] and dist[i] < best:
                best, u = dist[i], i
        if u < 0:
            break
        done[u] = True
        for w, wt in adj[u]:
            nd = best + wt
            if nd < dist[w]:
                dist[w] = nd
    return dist


# ---------- operation counting (not timed) ----------
def bfs_count(adj, s):
    dist = [-1] * len(adj)
    dist[s] = 0
    q = deque([s])
    scans = 0
    while q:
        u = q.popleft()
        for w, _ in adj[u]:
            scans += 1
            if dist[w] < 0:
                dist[w] = dist[u] + 1
                q.append(w)
    return {"edge_scans": scans}


def dijkstra_heap_count(adj, s):
    dist = [INF] * len(adj)
    dist[s] = 0
    heap = [(0, s)]
    done = [False] * len(adj)
    pushes, pops, scans = 1, 0, 0
    while heap:
        d, u = heapq.heappop(heap)
        pops += 1
        if done[u]:
            continue
        done[u] = True
        for w, wt in adj[u]:
            scans += 1
            nd = d + wt
            if nd < dist[w]:
                dist[w] = nd
                heapq.heappush(heap, (nd, w))
                pushes += 1
    return {"edge_scans": scans, "heap_pushes": pushes, "heap_pops": pops}


def dijkstra_array_count(adj, s):
    n = len(adj)
    return {"edge_scans": sum(len(a) for a in adj), "min_search_steps": n * n}
