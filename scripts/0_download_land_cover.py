"""Fetch three native-resolution Annual NLCD land-cover windows from USGS.

Run from the project root with python scripts/0_download_land_cover.py.
The public Web Coverage Service (WCS) serves its current collection. The
saved pixel hashes let us detect revisions or changes to the delivered data.
"""

import hashlib
import json
from datetime import date
from pathlib import Path
from time import sleep
from urllib.parse import urlencode
from urllib.request import urlopen

import numpy as np
from rasterio.io import MemoryFile
from rasterio.transform import from_origin


FOLDER = Path(__file__).resolve().parents[1] / "raw_data" / "land_cover"
WORKSPACE = "mrlc_Land-Cover-Native_conus_year_data"
SERVICE = f"https://dmsdata.cr.usgs.gov/geoserver/{WORKSPACE}/wcs"
COVERAGE = f"{WORKSPACE}:Land-Cover-Native_conus_year_data"
YEARS = (2000, 2010, 2020)

# Projected 2020 county bounds rounded outward to native grid edges. The
# WCS DescribeCoverage response gives the upper-left cell center as
# (-2415570, 3314790) in EPSG:5070, so edges lie 15 m off multiples of 30.
WEST, SOUTH, EAST, NORTH = -2020395, 1319745, -1678095, 1441875
CELL = 30
WIDTH = (EAST - WEST) // CELL
HEIGHT = (NORTH - SOUTH) // CELL
STRIP_WIDTH = 2048  # Keep each uncompressed GeoTIFF request under 10 MB.


def coverage_url(year, bounds):
    query = {
        "service": "WCS", "version": "1.0.0", "request": "GetCoverage",
        "coverage": COVERAGE, "CRS": "EPSG:5070",
        "BBOX": ",".join(map(str, bounds)), "time": f"{year}-01-01T00:00:00.000Z",
        "format": "image/geotiff", "resx": CELL, "resy": CELL,
    }
    return SERVICE + "?" + urlencode(query, safe=",")


def read_strip(url, bounds, width):
    """Retry brief connection failures and check the grid before joining strips."""
    for attempt in range(3):
        try:
            with urlopen(url, timeout=90) as response:
                data = response.read()
            break
        except OSError:
            if attempt == 2:
                raise
            sleep(2 ** attempt)

    with MemoryFile(data) as source, source.open() as raster:
        # WCS coordinate rounding can move a corner by several millimeters.
        # Accept at most 2 cm and never interpolate categorical pixel values.
        if (raster.crs != "EPSG:5070" or raster.shape != (HEIGHT, width)
                or raster.dtypes != ("uint8",) or raster.nodata != 250
                or not raster.transform.is_rectilinear
                or not np.allclose(raster.bounds, bounds, rtol=0, atol=0.02)):
            raise ValueError(f"Unexpected land-cover grid or encoding at {url}")
        return raster.read(1)


def download_year(year):
    pixels = np.empty((HEIGHT, WIDTH), dtype="uint8")
    urls = []
    for column in range(0, WIDTH, STRIP_WIDTH):
        width = min(STRIP_WIDTH, WIDTH - column)
        left = WEST + column * CELL
        bounds = (left, SOUTH, left + width * CELL, NORTH)
        url = coverage_url(year, bounds)
        print(f"{year} | downloading columns {column + 1} to {column + width}", flush=True)
        pixels[:, column:column + width] = read_strip(url, bounds, width)
        urls.append(url)

    with MemoryFile() as output:
        with output.open(
            driver="GTiff", height=HEIGHT, width=WIDTH, count=1,
            crs="EPSG:5070", transform=from_origin(WEST, NORTH, CELL, CELL),
            dtype="uint8", nodata=250, compress="deflate", tiled=True,
        ) as raster:
            raster.write(pixels, 1)
            raster.update_tags(YEAR=year)
        compressed = output.read()
    return compressed, {
        "file": f"annual_nlcd_{year}.tif",
        "sha256": hashlib.sha256(compressed).hexdigest(),
        "pixels_sha256": hashlib.sha256(pixels).hexdigest(),
        "urls": urls,
    }


def main():
    metadata = {
        "source": "USGS Annual NLCD Land Cover, CONUS (MRLC native annual series)",
        "product": "https://doi.org/10.5066/P143HE8T",
        "services": "https://www.mrlc.gov/data-services-page",
        "describe_coverage": SERVICE + "?service=WCS&version=1.0.0&request=DescribeCoverage&coverage=" + COVERAGE,
        "retrieved": date.today().isoformat(),
        "crs": "EPSG:5070",
        "bounds_m": [WEST, SOUTH, EAST, NORTH],
        "resolution_m": CELL,
        "nodata": 250,
        "processing": "Concatenated native grid strips west to east. Stored original class codes with lossless DEFLATE compression.",
        "note": "WCS serves the current release. Compare pixels_sha256 (uint8, row-major) across downloads to detect changed values independently of TIFF encoding.",
        "layers": {},
    }
    FOLDER.mkdir(parents=True, exist_ok=True)
    # Keep the compressed files (about 10 MB total) in memory until all
    # downloads succeed. Write directly in the project folder on Windows.
    files = {}
    for year in YEARS:
        compressed, layer = download_year(year)
        metadata["layers"][str(year)] = layer
        files[layer["file"]] = compressed
    for name, data in files.items():
        (FOLDER / name).write_bytes(data)
    (FOLDER / "source_metadata.json").write_text(
        json.dumps(metadata, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"Saved all three land-cover rasters and source metadata in {FOLDER}")


if __name__ == "__main__":
    main()
