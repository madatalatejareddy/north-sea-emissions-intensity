"""
Step 4 - Static preview charts for the README (the interactive version lives in Power BI).
Reads the CSVs written by step 2.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.figure import Figure

SRC = Path("outputs/powerbi")
OUT = Path("outputs/charts")

# Validated categorical slots (light surface) and text tokens
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
INK, INK2, GRID, SURFACE = "#191919", "#666666", "#e6e6e6", "#ffffff"
SOURCE = ("Sources: NSTA Open Data (UKCS field production reports); DESNZ final UK greenhouse gas emissions 2024, by source. "
          "Gas converted at 6,000 scf = 1 boe.")

plt.rcParams.update({
    "font.family": "DejaVu Sans", "text.color": INK, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "axes.edgecolor": GRID,
    "axes.facecolor": SURFACE, "figure.facecolor": SURFACE, "axes.spines.top": False,
    "axes.spines.right": False, "axes.spines.left": False,
})


def frame(title: str, subtitle: str, figsize: tuple[float, float] = (8, 4.8)) -> tuple[Figure, Axes]:
    """Return a new figure and axes with the shared layout: title, subtitle, source line and light grid."""
    fig, ax = plt.subplots(figsize=figsize)
    fig.subplots_adjust(left=0.07, right=0.76, top=0.80, bottom=0.14)
    fig.text(0.07, 0.945, title, fontsize=13, fontweight="bold", ha="left", va="top")
    fig.text(0.07, 0.865, subtitle, fontsize=9.5, color=INK2, ha="left", va="top")
    fig.text(0.07, 0.025, SOURCE, fontsize=6.6, color=INK2, ha="left")
    ax.grid(axis="y", color=GRID, linewidth=1)
    ax.set_axisbelow(True)
    ax.tick_params(length=0, labelsize=8.5)
    return fig, ax


def save(fig: Figure, path: Path) -> None:
    """Write the figure to path as a 200 dpi PNG and close it to free the memory."""
    fig.savefig(path, dpi=200)
    plt.close(fig)


def chart_output_vs_emissions(d: pd.DataFrame, path: Path) -> dict[str, float]:
    """
    Chart 1: production, upstream emissions and emissions per barrel, all indexed to 1990 = 100.

    d is emissions_intensity.csv, one row per year in year order.
    Returns the % change from 1990 to the last year for each of the three series.
    """
    last = d.iloc[-1]
    prod_chg = last.production_index_1990 - 100
    emis_chg = last.emissions_index_1990 - 100
    int_chg = last.intensity_index_1990 - 100
    fig, ax = frame(
        f"North Sea output is down {abs(prod_chg):.0f}% since 1990; emissions are down only {abs(emis_chg):.0f}%",
        f"So each barrel now carries {int_chg:.0f}% more upstream emissions. Offshore UK oil and gas, 1990 = 100.")
    ax.axhline(100, color=INK2, linewidth=1.5, linestyle=(0, (6, 4)), zorder=1)
    ax.text(2016, 103, "1990 = 100", fontsize=8, color=INK2, va="bottom")
    series = [("production_index_1990", BLUE, f"Production  {last.production_index_1990:.0f}"),
              ("emissions_index_1990", ORANGE, f"Upstream emissions  {last.emissions_index_1990:.0f}"),
              ("intensity_index_1990", AQUA, f"Emissions per barrel  {last.intensity_index_1990:.0f}")]
    for col, colr, label in series:
        ax.plot(d.year, d[col], color=colr, linewidth=2, solid_capstyle="round", zorder=3)
        ax.plot(d.year.iloc[-1], d[col].iloc[-1], "o", color=colr, markersize=6, markeredgecolor=SURFACE, markeredgewidth=1.4, zorder=4)
        ax.text(d.year.iloc[-1] + 0.9, d[col].iloc[-1], label, fontsize=8.8, color=INK, va="center", linespacing=1.25)
    ax.set_xlim(1990, 2024)
    ax.set_ylim(0, 190)
    ax.set_xticks(range(1990, 2025, 5))
    ax.set_yticks(range(0, 151, 50))
    save(fig, path)
    return {"production": prod_chg, "emissions": emis_chg, "intensity": int_chg}


def chart_emissions_by_source(e: pd.DataFrame, path: Path) -> None:
    """
    Chart 2: upstream emissions by source, one stacked bar per year.

    e is annual_emissions.csv, one row per year in year order.
    """
    e = e.set_index("year")
    e["venting_drilling"] = e["venting_mt"] + e["drilling_mt"]
    stack = [("platforms_mt", BLUE, "Platforms"), ("flaring_mt", ORANGE, "Flaring"),
             ("terminals_mt", AQUA, "Terminals and\nprocessing"), ("venting_drilling", YELLOW, "Venting and\ndrilling")]
    flare_drop = (e.flaring_mt.iloc[-1] / e.flaring_mt.loc[2000] - 1) * 100
    plat_share = e.platforms_mt / e.upstream_mtco2e * 100
    fig, ax = frame(f"Platforms emit over half; flaring is down {abs(flare_drop):.0f}% since 2000",
                    f"UK upstream oil and gas emissions by source, MtCO2e. Platforms are {plat_share.min():.0f}-{plat_share.max():.0f}% of each year.")
    bottom = pd.Series(0.0, index=e.index)
    for col, colr, _ in stack:
        ax.bar(e.index, e[col], bottom=bottom, width=0.7, color=colr, edgecolor=SURFACE, linewidth=0.7, zorder=3)
        bottom += e[col]
    mids, base = {}, 0.0
    for col, _, label in stack:
        mids[label] = base + e[col].iloc[-1] / 2
        base += e[col].iloc[-1]
    # labels spaced evenly so none overlap; a leader line ties each to its own segment
    ys = {"Platforms": 4.1, "Flaring": 8.2, "Terminals and\nprocessing": 12.0, "Venting and\ndrilling": 15.8}
    for _, _, label in stack:
        ax.plot([2024.5, 2025.3], [mids[label], ys[label]], color="#bdbdbd", linewidth=1, clip_on=False)
        ax.text(2025.5, ys[label], label, fontsize=8.8, color=INK, va="center", linespacing=1.2)
    ax.set_xlim(1989.3, 2024.7)
    ax.set_ylim(0, 32)
    ax.set_xticks(range(1990, 2025, 5))
    ax.set_yticks(range(0, 31, 10))
    save(fig, path)


def chart_flaring_consistency(f: pd.DataFrame, path: Path) -> dict[str, float]:
    """
    Chart 3: field-reported flared gas against DESNZ flaring emissions, both indexed to the first year = 100.

    f is flaring_venting_trend.csv, one row per year in year order.
    Returns the correlation and the % change from the first to the last year for each series.
    """
    r = f["flared_mm_sm3"].corr(f["desnz_flaring_mtco2e"])
    a = f["flared_mm_sm3"] / f["flared_mm_sm3"].iloc[0] * 100
    b = f["desnz_flaring_mtco2e"] / f["desnz_flaring_mtco2e"].iloc[0] * 100
    fig, ax = frame("Two datasets, one story: flaring has roughly halved since 2017",
                    f"Flared gas (NSTA) vs flaring emissions (DESNZ), 2017 = 100. Correlation r = {r:.3f}, {len(f)} years.")
    ax.plot(f.year, a, color=BLUE, linewidth=2, marker="o", markersize=6, markeredgecolor=SURFACE, markeredgewidth=1.4, label="Flared gas volume (NSTA field reports)", zorder=3)
    ax.plot(f.year, b, color=ORANGE, linewidth=2, marker="s", markersize=6, markeredgecolor=SURFACE, markeredgewidth=1.4, label="Flaring emissions (DESNZ inventory)", zorder=4)
    ax.set_xlim(2016.7, 2024.3)
    ax.set_ylim(0, 115)
    ax.set_xticks(range(2017, 2025))
    ax.set_yticks(range(0, 101, 25))
    ax.legend(loc="lower left", frameon=False, fontsize=8.8, labelcolor=INK)
    fig.subplots_adjust(right=0.95)
    save(fig, path)
    return {"correlation": r, "flared_volume": a.iloc[-1] - 100, "desnz_flaring": b.iloc[-1] - 100}


def main() -> None:
    """Draw the three charts from the step 2 CSVs and print the figures quoted in them."""
    OUT.mkdir(parents=True, exist_ok=True)
    change = chart_output_vs_emissions(pd.read_csv(SRC / "emissions_intensity.csv"), OUT / "01_output_vs_emissions_indexed.png")
    chart_emissions_by_source(pd.read_csv(SRC / "annual_emissions.csv"), OUT / "02_emissions_by_source.png")
    flaring = chart_flaring_consistency(pd.read_csv(SRC / "flaring_venting_trend.csv"), OUT / "03_flaring_consistency.png")
    print("charts written:", sorted(p.name for p in OUT.glob("*.png")))
    print(f"chart facts -> production {change['production']:.1f}%, emissions {change['emissions']:.1f}%, "
          f"intensity {change['intensity']:+.1f}%, flaring r={flaring['correlation']:.4f}, "
          f"flare vol 2017->2024 {flaring['flared_volume']:.1f}%, desnz {flaring['desnz_flaring']:.1f}%")


if __name__ == "__main__":
    main()
