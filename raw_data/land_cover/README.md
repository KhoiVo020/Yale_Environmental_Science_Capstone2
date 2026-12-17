# Annual NLCD land cover

The three GeoTIFFs in this folder cover Orange and Riverside Counties, California, in 2000, 2010 and 2020. Each file is a rectangular subset of the [USGS Annual NLCD land cover product for the conterminous United States](https://www.usgs.gov/centers/eros/science/usgs-eros-archive-land-cover-annual-nlcd-collection-12-land-cover), downloaded on December 17, 2026 through the [MRLC Web Coverage Service](https://www.mrlc.gov/data-services-page). The product DOI is [10.5066/P143HE8T](https://doi.org/10.5066/P143HE8T).

## What the files contain

- Each cell holds a [land-cover category](https://www.mrlc.gov/data/legends/annual-nlcd-land-cover-legend). Codes 21–24 represent developed land. The value 250 marks missing data.
- Each layer has 11,410 columns and 4,071 rows on the same 30 m equal-area grid (EPSG:5070). The footprint extends to the first grid edges beyond the two county polygons.
- The [download script](../../scripts/0_download_land_cover.py) requests six adjacent strips per year and checks their dimensions, coordinates, encoding and NoData value. It places the strips side by side and saves the original categorical values with lossless compression. It records the requested year in each file.
- The [cleaning script](../../scripts/1_clean_land_cover.py) applies the fixed county polygons and the common coverage mask. The original rectangles include cells outside the counties.

## Reproducing the snapshot

Use the committed files for the reported analysis. [Source metadata](source_metadata.json) records the service, access date, grid, exact requests, and SHA-256 hashes of both the saved GeoTIFFs and their uncompressed pixel values.

To request fresh data, run `python scripts/0_download_land_cover.py` from the repository root. This optional step replaces all three files and the metadata. The service supplies its current release without a version parameter. Compare the new `pixels_sha256` values with those in Git before rerunning the analysis. Compression or software changes can affect file hashes even when cell values agree.
