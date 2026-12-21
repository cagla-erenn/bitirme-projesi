# Experimental Design Project – BFS and Dijkstra (Çağla Eren, 210212043)

CENG Experimental Design Project, Fall 2026–2027. This folder is independent of
the graduation project in the rest of the repository.

Requirements: Python 3.11+ and Matplotlib (`pip install matplotlib`). No other libraries.

Run in this order (from this folder):

    python verify.py         # 45 correctness checks
    python benchmark.py      # Experiment A  -> results_raw.csv, results.csv   (~5 min)
    python density_sweep.py  # Experiment B  -> density_sweep.csv              (~3 min)
    python memory_check.py   # Experiment C  -> memory_check.csv
    python analyze.py        # summary.csv, slopes.csv, density_summary.csv, fig_*.png

The CSV files and figures in this folder are the ones used in the report.
Times depend on the computer; re-running on another machine gives different
absolute times but should show the same trends.
