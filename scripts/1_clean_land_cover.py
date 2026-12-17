"""Summarize matched Annual NLCD cells within fixed 2020 county boundaries.

Run from the repository root with python scripts/1_clean_land_cover.py.
"""

import hashlib
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask
from rasterio.transform import from_origin


PROJECT_DIR = Path(__file__).resolve().parents[1]
YEARS = (2000, 2010, 2020)
PERIODS = ((2000, 2010), (2010, 2020), (2000, 2020))
ACRES_PER_CELL = 30 * 30 / 4046.8564224
NODATA = 250

# https://www.mrlc.gov/data/legends/annual-nlcd-land-cover-legend
DEVELOPED = (21, 22, 23, 24)  # Includes developed open space.
NONDEVELOPED = {
    11: "Open Water", 12: "Perennial Ice/Snow", 31: "Barren Land",
    41: "Deciduous Forest", 42: "Evergreen Forest", 43: "Mixed Forest",
    52: "Shrub/Scrub", 71: "Grassland/Herbaceous", 81: "Pasture/Hay",
    82: "Cultivated Crops", 90: "Woody Wetlands", 95: "Emergent Herbaceous Wetlands",
}


def read_layer(source, year, transform, metadata):
    """Check the grid, categorical values and source fingerprint before comparing years."""
    if source.tags().get("YEAR") != str(year):
        raise ValueError(f"{year}: missing or incorrect YEAR tag.")
    if (source.crs != "EPSG:5070" or source.transform != transform
            or list(source.bounds) != metadata["bounds_m"]):
        raise ValueError(f"{year}: unexpected CRS, pixel grid or extent.")
    if source.dtypes != ("uint8",) or source.nodata != NODATA:
        raise ValueError(f"{year}: expected one byte band with NoData 250.")

    cells = source.read(1, masked=True).filled(NODATA)
    unknown = set(np.unique(cells)) - set(NONDEVELOPED) - set(DEVELOPED) - {NODATA}
    if unknown:
        raise ValueError(f"{year}: unexpected NLCD class codes {sorted(unknown)}.")
    if hashlib.sha256(cells).hexdigest() != metadata["layers"][str(year)]["pixels_sha256"]:
        raise ValueError(f"{year}: pixels differ from the recorded source checksum.")
    return cells


def read_layers(folder, county_bounds):
    """Require the same north-up, 30 m equal-area grid and full county extent."""
    metadata = json.loads((folder / "source_metadata.json").read_text(encoding="utf-8"))
    west, south, east, north = metadata["bounds_m"]
    left, bottom, right, top = county_bounds
    if left < west or bottom < south or right > east or top > north:
        raise ValueError("The raster extent does not cover both counties.")

    transform = from_origin(west, north, 30, 30)
    layers = {}
    for year in YEARS:
        with rasterio.open(folder / f"annual_nlcd_{year}.tif") as source:
            layers[year] = read_layer(source, year, transform, metadata)
    return layers, transform


def summarize_county(county, layers, transform):
    """Count development and transitions on one common set of pixel centers."""
    keep = geometry_mask(
        [county.geometry], out_shape=layers[2000].shape, transform=transform,
        invert=True, all_touched=False,
    )
    total = int(keep.sum())
    for cells in layers.values():
        keep &= cells != NODATA
    valid = int(keep.sum())
    if valid == 0:
        raise ValueError(f"No common valid cells in {county.NAMELSAD}.")

    location = {"geoid": county.GEOID, "county": county.NAMELSAD}
    cover = {year: cells[keep] for year, cells in layers.items()}
    developed = {year: np.isin(cells, DEVELOPED) for year, cells in cover.items()}
    annual = []
    for year in YEARS:
        count = int(developed[year].sum())
        annual.append({
            **location, "year": year, "county_cells": total, "valid_cells": valid,
            "excluded_cells": total - valid, "coverage_pct": 100 * valid / total,
            "developed_cells": count, "developed_acres": count * ACRES_PER_CELL,
        })

    # Count every starting cell for the denominator. For the numerator,
    # count starting codes only at locations developed by the endpoint.
    conversions = []
    bins = max(NONDEVELOPED) + 1  # Include a bin for every code, even if absent.
    for start, end in PERIODS:
        starting = np.bincount(cover[start], minlength=bins)
        converted = np.bincount(cover[start][developed[end]], minlength=bins)
        for code, name in NONDEVELOPED.items():
            conversions.append({
                **location, "start_year": start, "end_year": end,
                "starting_code": code, "starting_land_cover": name,
                "starting_acres": starting[code] * ACRES_PER_CELL,
                "converted_acres": converted[code] * ACRES_PER_CELL,
                "percent_starting_class_converted": (
                    100 * converted[code] / starting[code] if starting[code] else None
                ),
            })
    return annual, conversions


def main():
    raw = PROJECT_DIR / "raw_data"
    counties = gpd.read_file(raw / "boundaries/study_counties_2020.geojson").to_crs(5070)
    if sorted(counties.GEOID) != ["06059", "06065"]:
        raise ValueError("Expected one boundary each for Orange and Riverside Counties.")
    if not counties.geometry.is_valid.all() or counties.geometry.is_empty.any():
        raise ValueError("Empty or invalid county geometry.")

    layers, transform = read_layers(raw / "land_cover", counties.total_bounds)
    annual, conversions = [], []
    for county in counties.sort_values("GEOID").itertuples():
        areas, changes = summarize_county(county, layers, transform)
        annual.extend(areas)
        conversions.extend(changes)
        print(f"{county.NAMELSAD}: {areas[0]['coverage_pct']:.3f}% common coverage")

    clean = PROJECT_DIR / "clean_data"
    results = PROJECT_DIR / "results"
    clean.mkdir(exist_ok=True)
    results.mkdir(exist_ok=True)
    pd.DataFrame(annual).to_csv(clean / "county_land_cover.csv", index=False, lineterminator="\n")
    pd.DataFrame(conversions).to_csv(
        results / "land_cover_conversions.csv", index=False, na_rep="NA", lineterminator="\n"
    )


if __name__ == "__main__":
    main()
