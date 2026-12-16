"""Refresh the final report's table and figure from the archived Ruby baseline."""

import csv
from pathlib import Path

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.ticker import StrMethodFormatter


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/baseline_summary.csv"
OUTPUT = ROOT / "docs/final-report"
CORES = (2, 4, 8)

# Use distinct markers and line styles as well as colors.
SERIES = (
    ("gap", "pr", "#0065A8", "o", "-"),
    ("gap", "bfs", "#007B60", "s", "-"),
    ("gap", "sssp", "#71428C", "^", "-"),
    ("splash4", "FFT", "#A84D00", "D", "--"),
    ("splash4", "RADIX", "#A92355", "P", "--"),
    ("splash4", "OCEAN-CONT", "#63522B", "X", "--"),
)
SUITES = {"gap": "GAP", "splash4": "SPLASH-4"}
TABLE_COLUMNS = (
    ("ROI (ms)", "simSeconds", 1_000, 3),
    ("L1D misses (%)", "L1D_miss_rate", 100, 3),
    ("L2 misses (%)", "L2_miss_rate", 100, 3),
    ("Invalidations / ki", "L1_invalidations_per_kinst", 1, 3),
    ("Upgrades / ki", "L1_upgrades_per_kinst", 1, 3),
    ("Forwards / ki", "L1_fwd_requests_per_kinst", 1, 3),
    ("Outgoing msgs / ki", "L1_outgoing_msgs_per_kinst", 1, 3),
)


def write_table(rows):
    lines = [
        "# Archived Ruby baseline measurements",
        "",
        "**Measured Ruby baseline (archived, pre-fix).**",
        "Each row is one saved run. Coherence rates are events or messages per 1,000",
        "committed ROI instructions (ki). Published values are rounded. See the",
        "[baseline section](README.md#ruby-baseline-scaling-across-2-4-and-8-cores) for definitions and the",
        "[archived CSV](../../data/baseline_summary.csv) for source precision and host wall time.",
        "",
        "| Suite | Workload | Cores | " + " | ".join(name for name, *_ in TABLE_COLUMNS) + " |",
        "| --- | --- |" + " ---: |" * (1 + len(TABLE_COLUMNS)),
    ]
    for (suite, workload, cores), row in sorted(rows.items()):
        cells = [SUITES[suite], workload.upper(), str(cores)]
        for _, field, scale, digits in TABLE_COLUMNS:
            value = row[field]
            cells.append(f"{float(value) * scale:.{digits}f}" if value else "—")
        lines.append("| " + " | ".join(cells) + " |")
    (OUTPUT / "baseline-table.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_figure(rows):
    figure = Figure(figsize=(10.7, 7.7), layout="constrained", facecolor="white")
    FigureCanvasAgg(figure)
    panels = figure.subplots(2, 2).ravel()
    speedup, l1d, l2, invalidations = panels
    for axis, ylabel in zip(panels, (
        "ROI speedup vs. 2 cores",
        "L1D demand miss rate (%)",
        "L2 demand miss rate (%)",
        "L1 invalidations / 1,000 instructions",
    )):
        axis.set(xlabel="Simulated cores", ylabel=ylabel)
        axis.set_xticks(CORES, labels=[str(cores) for cores in CORES])
        axis.set_xlim(1.7, 8.3)
        axis.grid(axis="y", color="#DDE4EB", linewidth=0.8)
        axis.spines[["top", "right"]].set_visible(False)
        axis.set_axisbelow(True)

    for suite, workload, color, marker, linestyle in SERIES:
        cohort = [rows[suite, workload, cores] for cores in CORES]
        times = [float(row["simSeconds"]) for row in cohort]
        label = f"{SUITES[suite]} {workload.upper()}"
        style = dict(label=label, color=color, marker=marker, linestyle=linestyle,
                     markersize=5, linewidth=1.8)
        speedup.plot(CORES, [times[0] / time for time in times], **style)
        l1d.plot(CORES, [100 * float(row["L1D_miss_rate"]) for row in cohort], **style)
        l2.plot(CORES, [100 * float(row["L2_miss_rate"]) for row in cohort], **style)
        invalidations.plot(CORES, [float(row["L1_invalidations_per_kinst"]) for row in cohort], **style)

    speedup.plot(CORES, [cores / 2 for cores in CORES], color="#56616D", linestyle=":",
                 linewidth=1.5, label="Ideal scaling")
    speedup.yaxis.set_major_formatter(StrMethodFormatter("{x:g}×"))
    for axis in panels:
        axis.set_ylim(bottom=0)
    figure.suptitle("Measured Ruby baseline (archived, pre-fix)", fontsize=16, fontweight="bold")
    figure.legend(*speedup.get_legend_handles_labels(), loc="outside lower center",
                  ncols=4, frameon=False, fontsize=9)
    figure.savefig(OUTPUT / "baseline-scaling.png", dpi=180)


def main():
    with SOURCE.open(newline="", encoding="utf-8") as source:
        rows = {
            (row["suite"], row["benchmark"], int(row["cores"])): row
            for row in csv.DictReader(source)
        }
    write_table(rows)
    write_figure(rows)


if __name__ == "__main__":
    main()
