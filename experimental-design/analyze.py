"""Calculations and result graphs from results.csv and density_sweep.csv."""
import csv, math, statistics
from collections import defaultdict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

COL = {"BFS": "#257de0", "Dijkstra (heap)": "#f47230", "Dijkstra (array)": "#00b894"}
KEYS = {"BFS": "bfs_s", "Dijkstra (heap)": "dijkstra_heap_s", "Dijkstra (array)": "dijkstra_array_s"}
MODEL = {"BFS": lambda v, e: v + e,
         "Dijkstra (heap)": lambda v, e: (v + e) * math.log2(v),
         "Dijkstra (array)": lambda v, e: v * v + e}
TOPO_NAME = {"sparse": "Sparse (E = 4V)", "medium": "Medium (E = V^1.5)", "dense": "Dense (D = 0.25)"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": "#e3e3e3",
                     "grid.linewidth": 0.6, "axes.edgecolor": "#888", "axes.titleweight": "bold"})

rows = list(csv.DictReader(open("results.csv")))
grp = defaultdict(list)
for r in rows: grp[(r["topology"], int(r["V"]))].append(r)
topos = ["sparse", "medium", "dense"]
Vs = sorted({int(r["V"]) for r in rows})


def slope(xs, ys):
    lx, ly = [math.log(x) for x in xs], [math.log(y) for y in ys]
    mx, my = statistics.mean(lx), statistics.mean(ly)
    return sum((a - mx) * (b - my) for a, b in zip(lx, ly)) / sum((a - mx) ** 2 for a in lx)


summary = []
for t in topos:
    for v in Vs:
        g = grp[(t, v)]
        e = int(g[0]["E"])
        rec = {"topology": t, "V": v, "E": e, "density": float(g[0]["density"])}
        for a, k in KEYS.items():
            ts = [float(x[k]) for x in g]
            rec[a] = statistics.mean(ts); rec[a + " sd"] = statistics.stdev(ts)
            rec[a + " c"] = rec[a] / MODEL[a](v, e) * 1e9        # ns per model unit
        rec["pushes"] = statistics.mean(int(x["heap_pushes"]) for x in g)
        rec["scans"] = statistics.mean(int(x["bfs_edge_scans"]) for x in g)
        summary.append(rec)

with open("summary.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["topology", "V", "E", "density", "bfs_ms", "bfs_sd_ms", "heap_ms", "heap_sd_ms", "array_ms", "array_sd_ms",
                "bfs_ns_per_(V+E)", "heap_ns_per_(V+E)log2V", "array_ns_per_(V^2+E)", "heap_pushes", "bfs_edge_scans"])
    for r in summary:
        w.writerow([r["topology"], r["V"], r["E"], f'{r["density"]:.4f}',
                    *[f'{r[a + s] * 1e3:.3f}' for a in KEYS for s in ("", " sd")],
                    *[f'{r[a + " c"]:.2f}' for a in KEYS], f'{r["pushes"]:.0f}', f'{r["scans"]:.0f}'])

# slopes: measured vs model
sl = []
for t in topos:
    s = [r for r in summary if r["topology"] == t]
    for a in KEYS:
        sl.append((t, a, slope([r["V"] for r in s], [r[a] for r in s]),
                   slope([r["V"] for r in s], [MODEL[a](r["V"], r["E"]) for r in s])))
with open("slopes.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["topology", "algorithm", "measured_slope", "model_slope"])
    for x in sl: w.writerow([x[0], x[1], f"{x[2]:.3f}", f"{x[3]:.3f}"])

# ---------- Figure 1: structure of the generated graphs ----------
fig, ax = plt.subplots(1, 2, figsize=(9, 3.4))
tc = {"sparse": "#257de0", "medium": "#f47230", "dense": "#00b894"}
for t in topos:
    s = [r for r in summary if r["topology"] == t]
    ax[0].plot(Vs, [r["E"] for r in s], "-o", color=tc[t], lw=2, ms=5, label=TOPO_NAME[t])
    ax[1].plot(Vs, [r["density"] for r in s], "-o", color=tc[t], lw=2, ms=5, label=TOPO_NAME[t])
ax[0].set(xscale="log", yscale="log", xlabel="Number of vertices V", ylabel="Number of edges E", title="Edges vs vertices")
ax[1].set(xscale="log", yscale="log", xlabel="Number of vertices V", ylabel="Density D", title="Density vs vertices")
for a in ax: a.set_xticks(Vs, [str(v) for v in Vs]); a.minorticks_off()
ax[1].legend(frameon=False, fontsize=8.5)
fig.tight_layout(); fig.savefig("fig_structure.png", dpi=200); plt.close(fig)

# ---------- Figures 2-4: time vs V per topology with fitted model ----------
for t in topos:
    s = [r for r in summary if r["topology"] == t]
    fig, ax = plt.subplots(figsize=(6.4, 3.9))
    for a in KEYS:
        ys = [r[a] * 1e3 for r in s]
        ax.errorbar(Vs, ys, yerr=[r[a + " sd"] * 1e3 for r in s], fmt="o", color=COL[a], ms=5, capsize=3, label=f"{a} measured")
        # model scaled with one least-squares constant (log space) over all points
        m = [MODEL[a](r["V"], r["E"]) for r in s]
        c = math.exp(statistics.mean(math.log(y / x) for y, x in zip(ys, m)))
        ax.plot(Vs, [c * x for x in m], "--", color=COL[a], lw=1.6, alpha=0.9)
    ax.set(xscale="log", yscale="log", xlabel="Number of vertices V", ylabel="Execution time (ms)",
           title=f"{TOPO_NAME[t]}: measured (points) vs model (dashed)")
    ax.set_xticks(Vs, [str(v) for v in Vs]); ax.minorticks_off(); ax.set_xlim(200, 5000)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout(); fig.savefig(f"fig_time_{t}.png", dpi=200); plt.close(fig)

# ---------- Figure 5: normalised constants ----------
fig, ax = plt.subplots(1, 3, figsize=(9.6, 3.3), sharey=False)
lab = {"BFS": "ns per (V+E)", "Dijkstra (heap)": "ns per (V+E)·log2 V", "Dijkstra (array)": "ns per (V²+E)"}
for i, a in enumerate(KEYS):
    for t in topos:
        s = [r for r in summary if r["topology"] == t]
        ax[i].plot(Vs, [r[a + " c"] for r in s], "-o", color=tc[t], lw=2, ms=5, label=TOPO_NAME[t])
    ax[i].set(xscale="log", xlabel="V", ylabel=lab[a], title=a); ax[i].set_ylim(bottom=0)
    ax[i].set_xticks(Vs, [str(v) for v in Vs]); ax[i].minorticks_off()
ax[0].legend(frameon=False, fontsize=7.5)
fig.tight_layout(); fig.savefig("fig_normalised.png", dpi=200); plt.close(fig)

# ---------- Figures 6-7: density sweep ----------
sw = list(csv.DictReader(open("density_sweep.csv")))
ds = sorted({float(r["density"]) for r in sw})
agg = {d: [r for r in sw if float(r["density"]) == d] for d in ds}
fig, ax = plt.subplots(figsize=(6.4, 3.9))
for a, k in KEYS.items():
    ys = [statistics.mean(float(r[k]) for r in agg[d]) * 1e3 for d in ds]
    ax.plot(ds, ys, "-o", color=COL[a], lw=2, ms=5, label=a)
ax.set(xlabel="Density D (V = 2000)", ylabel="Execution time (ms)", title="Execution time vs density, V = 2000")
ax.legend(frameon=False, fontsize=8.5); ax.set_ylim(bottom=0)
fig.tight_layout(); fig.savefig("fig_density_time.png", dpi=200); plt.close(fig)

fig, ax = plt.subplots(figsize=(6.4, 3.6))
xs, ys = [], []
for d in ds:
    e = int(agg[d][0]["E"]); v = 2000
    xs.append(math.log(1 + e / v)); ys.append(statistics.mean(int(r["heap_pushes"]) for r in agg[d]) / v)
ax.plot(xs, ys, "-o", color=COL["Dijkstra (heap)"], lw=2, ms=5, label="measured pushes / V")
for d, x, y in zip(ds, xs, ys): ax.annotate(f"D={d:g}", (x, y), xytext=(4, -12), textcoords="offset points", fontsize=7.5, color="#555")
ax.set(xlabel="ln(1 + E/V)", ylabel="Heap pushes per vertex", title="Heap pushes per vertex stay small (E/V up to 1000)")
ax.set_ylim(bottom=0); ax.set_xlim(2, 7.4); ax.legend(frameon=False, fontsize=8.5, loc="lower right")
fig.tight_layout(); fig.savefig("fig_heap_pushes.png", dpi=200); plt.close(fig)

with open("density_summary.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["density", "E", "bfs_ms", "heap_ms", "array_ms", "heap/array", "heap_pushes", "pushes_per_V", "ln(1+E/V)"])
    for d, x, y in zip(ds, xs, ys):
        m = {a: statistics.mean(float(r[k]) for r in agg[d]) * 1e3 for a, k in KEYS.items()}
        w.writerow([d, agg[d][0]["E"], f'{m["BFS"]:.2f}', f'{m["Dijkstra (heap)"]:.2f}', f'{m["Dijkstra (array)"]:.2f}',
                    f'{m["Dijkstra (heap)"] / m["Dijkstra (array)"]:.2f}', f'{y * 2000:.0f}', f"{y:.2f}", f"{x:.2f}"])
print("ok")
