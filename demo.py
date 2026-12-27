"""Summarize only the bundled synthetic phosphorus experiment."""
import csv
import math
from pathlib import Path
from statistics import mean, stdev

ROOT = Path(__file__).resolve().parent
SAMPLE = ROOT / "data/sample/synthetic_phosphorus_experiment.csv"
METHODS = {"Mehlich-1": "P_Mehlich1_mg_dm3", "Mehlich-3": "P_Mehlich3_mg_dm3",
           "Resin": "P_resin_mg_dm3", "Olsen": "P_Olsen_mg_dm3"}
SOILS = ("RY", "RQ", "PVA1", "PVA2", "LVA", "V")
LEVELS = (0, 10, 20, 40, 70, 100)


def summarize(rows):
    """Validate the fixed sample design before aggregating any observations."""
    groups, ids = {}, set()
    for line, row in enumerate(rows, 2):
        try:
            soil = row["soil_label"]
            level = int(row["p_level_code"])
            rep = int(row["replicate"])
            sample = row["sample_code"]
            dose = float(row["p_dose_mg_dm3"])
            if (not sample or sample in ids or soil not in SOILS
                    or int(row["soil_id"]) != SOILS.index(soil) + 1
                    or level not in range(6) or rep not in range(1, 5)
                    or float(row["p_level_percent"]) != LEVELS[level]
                    or dose != LEVELS[level] * (770 if soil == "V" else 370) / 100):
                raise ValueError("unexpected design or duplicate sample")
            if sample != f"{SOILS.index(soil) + 1}{level}{rep}":
                raise ValueError("sample_code does not match soil, level and replicate")
            ids.add(sample)
            for method, field in METHODS.items():
                value = float(row[field])
                group = groups.setdefault((soil, level, dose, method), {})
                if not math.isfinite(value) or value < 0 or rep in group:
                    raise ValueError(f"invalid {field} or repeated replicate")
                group[rep] = value
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"CSV line {line}: {exc}") from exc
    if len(ids) != len(SOILS) * len(LEVELS) * 4:
        raise ValueError("incomplete synthetic design")
    return [(soil, LEVELS[level], dose, method, len(g), mean(g.values()), stdev(g.values()))
            for (soil, level, dose, method), g in sorted(groups.items())]


def plot(stats, path):
    from matplotlib.figure import Figure

    fig = Figure(figsize=(10, 6.4))
    axes = fig.subplots(2, 3, sharey=True)
    fig.subplots_adjust(left=.09, right=.97, top=.78, bottom=.14, hspace=.44, wspace=.15)
    styles = [("o", "-", ".1"), ("s", "--", ".32"), ("^", "-.", ".48"), ("D", ":", ".22")]
    for ax, soil in zip(axes.flat, SOILS):
        for method, (marker, style, gray) in zip(METHODS, styles):
            points = [r for r in stats if r[0] == soil and r[3] == method]
            x, y, sd = zip(*[(r[2], r[5], r[6]) for r in points])
            ax.errorbar(x, y, yerr=sd, label=method, marker=marker, ls=style,
                        color=gray, ms=4, lw=1.3, capsize=2, mfc="white")
        ax.set_title(soil, loc="left", weight="bold", fontsize=11)
        ax.set_xticks(sorted({r[2] for r in stats if r[0] == soil}))

        ax.grid(axis="y", color=".9")
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(labelsize=9)
    axes[0, 0].set_ylim(min(0, min(r[5] - r[6] for r in stats)) - 12,
                        max(r[5] + r[6] for r in stats) * 1.06)
    fig.text(.09, .93, "Extractable phosphorus by soil and applied dose", size=17, weight="bold")
    fig.text(.09, .885, "SYNTHETIC DATA    /    Mean ± sample SD, n = 4 per dose    /    Soil V has a wider dose range", size=10)
    fig.legend(*axes[0, 0].get_legend_handles_labels(), ncol=4, frameon=False,
               loc="upper right", bbox_to_anchor=(.98, .87))
    fig.supxlabel("Applied P (mg/dm³)", y=.04)
    fig.supylabel("Extractable P (mg/dm³)", x=.015)
    fig.savefig(path, dpi=160)


def main():
    with SAMPLE.open(encoding="utf-8", newline="") as source:
        stats = summarize(csv.DictReader(source))
    out = ROOT / "demo-output"
    out.mkdir(exist_ok=True)
    with (out / "synthetic_summary.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow("soil,level_pct,applied_P_mg_dm3,method,n,mean_mg_dm3,sd_mg_dm3".split(","))
        writer.writerows(stats)
    plot(stats, out / "synthetic_response.png")
    print(f"Synthetic demo: {len(stats)} summaries and one figure in {out}")


if __name__ == "__main__":
    main()
