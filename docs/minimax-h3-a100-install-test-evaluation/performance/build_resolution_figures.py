"""Extract the four individual generation runs and draw article figures."""
from pathlib import Path
import csv
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / "resolution_concurrency"
summary = json.loads((SOURCE / "resolution_summary.json").read_text())
fields = {
    "execution_s": "mean_server_execution_s",
    "cpu_system_percent_mean": "cpu_system_percent_mean",
    "gpu_util_percent_mean": "gpu_util_percent_mean",
    "gpu_power_w_mean": "gpu_power_w_mean",
    "gpu_peak_gib": "gpu_used_gib_max",
    "ram_peak_gib": "ram_used_gib_max",
    "resource_samples": "samples",
}
rows = []
for run in summary["rounds"]:
    if run["client_concurrency"] != 1:
        continue
    rows.append({
        "width": run["width"], "height": run["height"],
        "successful_jobs": run["successful_jobs"],
        **{key: run[value] for key, value in fields.items()},
    })
report = {
    "scope": "One individual generation per resolution; no repeated-run mean.",
    "resource_window": "Samples during server execution; target interval 2 seconds.",
    "frames": 124, "fps": 24, "steps": 20, "rows": rows,
}
(ROOT / "resolution_performance.json").write_text(json.dumps(report, indent=2) + "\n")
with (ROOT / "resolution_performance.csv").open("w", newline="") as stream:
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)

plt.rcParams.update({"font.size": 11, "axes.titlesize": 12})
labels = [f'{r["width"]}×{r["height"]}' for r in rows]
x = np.arange(len(rows))
fig, axes = plt.subplots(3, 2, figsize=(13, 10), constrained_layout=True)
panels = [
    ("execution_s", "Generation time (seconds)", None),
    ("gpu_util_percent_mean", "GPU utilization mean (%)", (0, 105)),
    ("cpu_system_percent_mean", "System CPU mean (% of whole VM)", (0, 20)),
    ("gpu_peak_gib", "GPU memory observed peak (GiB)", (0, 40)),
    ("ram_peak_gib", "System RAM observed peak (GiB)", (0, 55)),
    ("gpu_power_w_mean", "GPU power mean (W)", (0, 450)),
]
for ax, (key, title, limits) in zip(axes.flat, panels):
    values = [r[key] for r in rows]
    ax.bar(x, values, color="#277da8", width=0.6)
    ax.set_xticks(x, labels, fontsize=9)
    ax.set_title(title)
    if limits:
        ax.set_ylim(*limits)
    else:
        ax.set_ylim(0, max(values) * 1.17)
    ax.grid(axis="y", alpha=0.2)
    ax.set_axisbelow(True)
    for index, value in enumerate(values):
        ax.annotate(f"{value:.2f}", (index, value), xytext=(0, 5),
                    textcoords="offset points", ha="center", fontsize=10)
fig.savefig(ROOT / "resolution_performance.png", dpi=160)
plt.close(fig)

phases = []
with (SOURCE / "node_phases.csv").open(encoding="utf-8-sig") as stream:
    for row in csv.DictReader(stream):
        if int(row["client_concurrency"]) == 1:
            phases.append({"resolution": row["resolution"],
                           "node": row["node"], "duration_s": float(row["duration_s"])})
with (ROOT / "node_phases.csv").open("w", newline="") as stream:
    writer = csv.DictWriter(stream, fieldnames=["resolution", "node", "duration_s"])
    writer.writeheader()
    writer.writerows(phases)

fig, ax = plt.subplots(figsize=(10, 5), constrained_layout=True)
bottom = np.zeros(4)
for node, label, color in [
    ("5", "Conditioning", "#55a868"),
    ("10", "Sampling and preparation", "#277da8"),
    ("12", "Audio decoding", "#b279a2"),
    ("11", "Video decoding", "#f28e2b"),
    ("14", "MP4 output", "#e15759"),
]:
    values = [sum(p["duration_s"] for p in phases
                  if p["resolution"] == resolution and p["node"] == node)
              for resolution in ("288p", "480p", "736p", "1088p")]
    ax.bar(x, values, bottom=bottom, label=label, color=color, width=0.6)
    bottom += values
ax.set_xticks(x, labels)
ax.set_ylabel("Seconds (event receive-time intervals)")
ax.set_title("Node timings for each resolution")
ax.grid(axis="y", alpha=0.2)
ax.set_axisbelow(True)
ax.legend(loc="upper left")
fig.savefig(ROOT / "node_phases.png", dpi=160)
plt.close(fig)
print(f"Saved {len(rows)} resolution records and two figures in {ROOT}")
