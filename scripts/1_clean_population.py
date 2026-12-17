"""Prepare Census population counts for Orange and Riverside Counties.

Inputs: the Census CSV and county code file in raw_data/population/.
Outputs: a six-row population table, growth summaries, and cleaning checks.
Run with: python scripts/1_clean_population.py
"""

from pathlib import Path

import pandas as pd


PROJECT_DIR = Path(__file__).resolve().parents[1]
YEARS = [2000, 2010, 2020]
COUNTIES = {"Orange County": "06059", "Riverside County": "06065"}
CHECK_GROUPS = ["Hispanic or Latino", "Not Hispanic or Latino"]


def clean_fields(frame, columns):
    """Check the schema and strip surrounding whitespace without changing the source."""
    missing = set(columns) - set(frame.columns)
    if missing:
        raise ValueError(f"Missing Census columns: {sorted(missing)}")
    return frame[columns].astype("string").apply(lambda column: column.str.strip())


def county_lookup(county_codes):
    """Require one official five-character GEOID per California study county."""
    codes = clean_fields(county_codes, ["STATE", "STATEFP", "COUNTYFP", "COUNTYNAME"])
    # Other states also have an Orange County. Within CA, check both names and
    # codes so an extra row assigning a second code to the same name is visible.
    study_names = codes["COUNTYNAME"].isin(COUNTIES)
    study_codes = codes["COUNTYFP"].isin([geoid[2:] for geoid in COUNTIES.values()])
    lookup = codes.loc[codes["STATE"].eq("CA") & (study_names | study_codes)].copy()
    if len(lookup) != len(COUNTIES) or lookup.isna().any().any():
        raise ValueError("Expected one complete county-code record per study county.")
    if not lookup["STATEFP"].eq("06").all() or not lookup["COUNTYFP"].str.len().eq(3).all():
        raise ValueError("Expected California FIPS 06 and three-digit county codes.")
    lookup["geoid"] = lookup["STATEFP"] + lookup["COUNTYFP"]
    lookup = lookup.rename(columns={"COUNTYNAME": "county"})[["county", "geoid"]]
    if dict(zip(lookup["county"], lookup["geoid"])) != COUNTIES:
        raise ValueError("Expected the official codes for Orange and Riverside Counties.")
    return lookup


def clean_population(raw_population, county_codes):
    """Validate the six reported Census totals and count redundant source records."""
    source = clean_fields(raw_population, ["State", "County", "Year", "Group", "Population"])
    lookup = county_lookup(county_codes)

    # Many groups overlap. Only the two complementary origin groups are used
    # to cross-check the published total, never to replace a missing count.
    groups = ["Total Population", *CHECK_GROUPS]
    selected = source.loc[
        source["State"].eq("California")
        & source["County"].isin(COUNTIES)
        & source["Year"].isin([str(year) for year in YEARS])
        & source["Group"].isin(groups),
        ["County", "Year", "Group", "Population"],
    ].copy()

    # Validate thousands separators first. Blindly removing commas would
    # silently turn a typo like "12,34" into a plausible count of 1234.
    valid = selected["Population"].str.fullmatch(r"[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+", na=False)
    if not valid.all():
        row = selected.loc[~valid].iloc[0]
        raise ValueError(
            f"Missing or malformed population for {row.County}, {row.Year}, {row.Group}."
        )
    count_text = selected["Population"].str.replace(",", "", regex=False)
    selected["Population"] = count_text.astype("int64")
    selected["Year"] = selected["Year"].astype(int)

    # Formatting differences no longer make identical numbers look different.
    duplicates_removed = selected.duplicated().sum()
    selected = selected.drop_duplicates()
    if selected.duplicated(["County", "Year", "Group"]).any():
        raise ValueError("Conflicting population counts exist for a county, year and group.")

    # Reindex to expose even a completely absent county-year as missing.
    counts = selected.pivot(index=["County", "Year"], columns="Group", values="Population")
    expected = pd.MultiIndex.from_product([list(COUNTIES), YEARS], names=["County", "Year"])
    counts = counts.reindex(index=expected, columns=groups)
    incomplete = counts.isna().any(axis=1)
    if incomplete.any():
        raise ValueError(f"Missing total or check group for {counts.index[incomplete].tolist()}.")
    if (counts["Total Population"] <= 0).any():
        raise ValueError("Total population counts must be positive.")
    mismatch = counts[CHECK_GROUPS].sum(axis=1) != counts["Total Population"]
    if mismatch.any():
        raise ValueError(
            f"Origin counts disagree with the total for {counts.index[mismatch].tolist()}."
        )

    totals = counts["Total Population"].rename("population").reset_index()
    totals = totals.rename(columns={"County": "county", "Year": "year"})
    population = totals.merge(lookup, on="county", how="left", validate="many_to_one")
    population = population[["geoid", "county", "year", "population"]]
    population = population.sort_values(["geoid", "year"]).reset_index(drop=True)
    return population, duplicates_removed


def main():
    # Resolve paths from this file, so no personal working-directory path is
    # needed. The saved inputs also avoid requiring a Census API key.
    source_dir = PROJECT_DIR / "raw_data" / "population"
    raw_population = pd.read_csv(source_dir / "ca_county_population_source.csv", dtype=str)
    county_codes = pd.read_csv(source_dir / "national_county2020.txt", sep="|", dtype=str)
    population, duplicates_removed = clean_population(raw_population, county_codes)

    # Shift within each county so Orange is never compared with Riverside's
    # previous observation. Each comparison covers ten years, not one year.
    growth = population.copy()
    previous = growth.groupby("geoid")[["year", "population"]].shift(1)
    growth["start_year"] = previous["year"]
    growth["starting_population"] = previous["population"]
    growth = growth.dropna(subset=["start_year"]).copy()
    growth[["start_year", "starting_population"]] = growth[
        ["start_year", "starting_population"]
    ].astype("int64")
    growth = growth.rename(columns={"year": "end_year", "population": "ending_population"})
    growth["population_change"] = growth["ending_population"] - growth["starting_population"]
    growth["population_change_pct"] = (
        100 * growth["population_change"] / growth["starting_population"]
    )
    growth = growth[
        ["geoid", "county", "start_year", "end_year", "starting_population",
         "ending_population", "population_change", "population_change_pct"]
    ]

    # The validated table is sorted by year, so first and last are 2000 and
    # 2020. Summarize the full period separately from the two decade changes.
    study_summary = population.groupby(["geoid", "county"], as_index=False).agg(
        census_years=("year", "nunique"),
        population_2000=("population", "first"),
        population_2020=("population", "last"),
    )
    study_summary["population_change"] = (
        study_summary["population_2020"] - study_summary["population_2000"]
    )
    study_summary["population_change_pct"] = (
        100 * study_summary["population_change"] / study_summary["population_2000"]
    )

    clean_dir = PROJECT_DIR / "clean_data"
    results_dir = PROJECT_DIR / "results"
    clean_dir.mkdir(exist_ok=True)
    results_dir.mkdir(exist_ok=True)
    population.to_csv(clean_dir / "county_population.csv", index=False, lineterminator="\n")
    growth.to_csv(results_dir / "population_change_by_decade.csv", index=False, lineterminator="\n")
    study_summary.to_csv(
        results_dir / "population_change_2000_2020.csv", index=False, lineterminator="\n"
    )

    # The provider marks undefined ages and percentages with an en dash.
    # Count affected records separately from missing study population counts.
    dash_rows = raw_population.eq("\u2013").any(axis=1)
    zero_counts = raw_population["Population"].str.strip().eq("0")
    report = [
        "Decennial Census population preprocessing",
        f"Rows in California source snapshot: {len(raw_population)}",
        f"Source counties: {raw_population['County'].str.strip().nunique()}",
        f"Source demographic group labels: {raw_population['Group'].str.strip().nunique()}",
        f"Source rows containing an en dash: {dash_rows.sum()}",
        f"Of those, rows reporting zero residents: {(dash_rows & zero_counts).sum()}",
        f"Equivalent total or check-group records removed: {duplicates_removed}",
        f"Clean county-year observations: {len(population)}",
        "Counties: Orange (06059), Riverside (06065)",
        "Years per county: 2000, 2010, 2020",
        f"Totals matching Hispanic or Latino plus Not Hispanic or Latino: {len(population)}",
        f"Missing population counts: {population['population'].isna().sum()}",
        f"Missing county identifiers: {population['geoid'].isna().sum()}",
        f"Duplicate county-year keys: {population.duplicated(['geoid', 'year']).sum()}",
        "Population counts were not estimated or imputed.",
    ]
    report_text = "\n".join(report) + "\n"
    (results_dir / "population_cleaning_report.txt").write_text(
        report_text, encoding="utf-8", newline="\n"
    )
    print(report_text, end="")


if __name__ == "__main__":
    main()
