"""Compare population growth with changes in mapped development by county.

Run both 1_clean_*.py scripts first, then python scripts/2_explore_development.py.
"""

from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")  # Save a figure even when no display is available.
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[1]
YEARS = [2000, 2010, 2020]
COUNTIES = {"06059": "Orange County", "06065": "Riverside County"}
M2_PER_ACRE = 4046.8564224


def combine_sources(population, land):
    """Catch missing or duplicate records before calculating county averages."""
    # An outer join keeps unmatched records visible. County names provide a
    # check that both tables attach the same label to each geographic ID.
    keys = ["geoid", "year"]
    data = population.merge(
        land[keys + ["county", "developed_acres"]],
        on=keys, how="outer", validate="one_to_one", suffixes=("", "_land"),
    )
    expected = {(code, year) for code in COUNTIES for year in YEARS}
    if set(zip(data.geoid, data.year)) != expected or data.isna().any().any():
        raise ValueError("Both inputs must contain all six county-years with no gaps.")
    if not (data.county.eq(data.county_land) & data.county.eq(data.geoid.map(COUNTIES))).all():
        raise ValueError("County names disagree with the study GEOIDs.")
    values = data[["population", "developed_acres"]]
    if not np.isfinite(values).all().all() or (values <= 0).any().any():
        raise ValueError("Growth comparisons require positive, finite counts and areas.")

    data = data.drop(columns="county_land").sort_values(keys).reset_index(drop=True)
    data["developed_acres_per_resident"] = data.developed_acres / data.population
    data["developed_m2_per_resident"] = data.developed_acres_per_resident * M2_PER_ACRE
    return data


def summarize_changes(data):
    """Use each interval's starting year as its baseline, including 2000–2020."""
    rows = []
    for (geoid, county), group in data.groupby(["geoid", "county"]):
        measures = ["population", "developed_acres", "developed_m2_per_resident"]
        observations = group.set_index("year")[measures]
        for start, end in [(2000, 2010), (2010, 2020), (2000, 2020)]:
            first, last = observations.loc[start], observations.loc[end]
            change_pct = 100 * (last / first - 1)
            rows.append({
                "geoid": geoid,
                "county": county,
                "start_year": start,
                "end_year": end,
                "population_change_pct": change_pct.population,
                "net_developed_acres": last.developed_acres - first.developed_acres,
                "developed_area_change_pct": change_pct.developed_acres,
                "developed_area_per_resident_change_pct": change_pct.developed_m2_per_resident,
            })
    return pd.DataFrame(rows)


def plot_development(data, changes, output):
    """Compare growth rates on the left and actual area per resident on the right."""
    fig, (growth, area) = plt.subplots(1, 2, figsize=(11.2, 5.8))
    fig.subplots_adjust(left=0.075, right=0.965, top=0.72, bottom=0.18, wspace=0.27)
    ink = "#182E40"
    fig.text(0.035, 0.91, "Population and developed land in Southern California",
             color=ink, fontsize=20, weight="bold")
    for ax in (growth, area):
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=8, labelsize=11, colors=ink)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#DCE3E9", linewidth=0.9)
        ax.axhline(0, color="#8398A9", linewidth=1.2)

    growth.set_title("Growth from 2000 to 2020", loc="left", pad=13, color=ink, weight="bold")
    growth.set_xticks([0, 1], ["Population", "Developed area"])
    growth.yaxis.set_major_formatter("{x:.0f}%")
    growth.margins(x=0.12, y=0.16)
    area.set_title("Developed land per resident (m²)", loc="left", pad=13, color=ink, weight="bold")
    area.set_xticks(YEARS)
    area.set_xlim(1997, 2023)
    area.set_ylim(0, 1.15 * data.developed_m2_per_resident.max())
    area.yaxis.set_major_formatter("{x:,.0f}")

    full = changes.loc[(changes.start_year == 2000) & (changes.end_year == 2020)]
    full = full.set_index("geoid")
    styles = [("06059", "#BC4319", "o", -0.18), ("06065", "#00679B", "s", 0.18)]
    for geoid, color, marker, offset in styles:
        row = full.loc[geoid]
        bars = growth.bar(
            [offset, 1 + offset], [row.population_change_pct, row.developed_area_change_pct],
            width=0.33, color=color, label=row.county,
        )
        growth.bar_label(bars, fmt="%.1f%%", padding=5, color=color, weight="bold",
                         fontsize=11, bbox={"facecolor": "white", "edgecolor": "none", "pad": 1})

        county = data.loc[data.geoid == geoid].sort_values("year")
        area.plot(county.year, county.developed_m2_per_resident, color=color,
                  marker=marker, markersize=8, linewidth=2.6)
        for point in county.itertuples():
            value = point.developed_m2_per_resident
            area.annotate(f"{value:,.0f}", (point.year, value), xytext=(0, 11),
                          textcoords="offset points", ha="center", color=color,
                          weight="bold", fontsize=11)

    growth.legend(loc="center left", bbox_to_anchor=(0.025, 0.84),
                  bbox_transform=fig.transFigure, ncol=2, frameon=False,
                  handlelength=1.3, fontsize=12, labelcolor=ink)
    fig.text(0.035, 0.045, "Sources  •  U.S. Decennial Census and USGS Annual NLCD"
             "   |   Classes 21–24 include developed open space.",
             color="#455F71", fontsize=9.5)
    fig.savefig(output, dpi=300, facecolor="white")
    plt.close(fig)


def main():
    # Keep leading zeros when reading the county codes in both tables.
    clean = ROOT / "clean_data"
    population = pd.read_csv(clean / "county_population.csv", dtype={"geoid": str})
    land = pd.read_csv(clean / "county_land_cover.csv", dtype={"geoid": str})
    data = combine_sources(population, land)
    changes = summarize_changes(data)
    results = ROOT / "results"
    results.mkdir(exist_ok=True)
    data.to_csv(results / "county_development.csv", index=False, lineterminator="\n")
    changes.to_csv(results / "development_change.csv", index=False, lineterminator="\n")
    plot_development(data, changes, results / "development_and_population.png")
    print(changes.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
