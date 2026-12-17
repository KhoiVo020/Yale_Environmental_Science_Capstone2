# Land-cover change and population growth in Orange and Riverside Counties

Yale Environmental Data Science Certificate · California capstone · 2000–2020

**Population grew faster than developed land in both counties.** Comparing Census counts with land-cover maps for 2000, 2010 and 2020 shows that developed area per resident fell **5.5% in Orange County** and **14.0% in Riverside County** over the two decades.

![From 2000 to 2020, population and developed area grew by 12.0% and 5.8% in Orange and by 56.5% and 34.5% in Riverside. Developed land per resident declined in both counties.](results/development_and_population.png)

[Discussion post](docs/discussion_post.md) · [County and year data](results/county_development.csv) · [Changes by period](results/development_change.csv) · [Reproduce the analysis](#reproduce-the-analysis)

## Research questions and initial findings

**How much did developed area increase, and how did that change compare with population growth?**

| County | Net gain in developed acres | Developed area growth | Population growth | Developed m² per resident, 2000 → 2020 |
| --- | ---: | ---: | ---: | ---: |
| Orange | 17,210 | 5.8% | 12.0% | 420 → 397 |
| Riverside | 126,205 | 34.5% | 56.5% | 957 → 823 |

Riverside added more developed acres and saw a larger decline in developed area per person. Even after that decline, the county had just over twice as much developed land per resident as Orange in 2020.

**Which land-cover categories changed most often into developed land?**

Grassland/herbaceous cover accounted for the most acres converted from 2000 to 2020 in both counties, about **7,156 acres in Orange** and **54,702 acres in Riverside**. The largest *share of a starting category* converted was cultivated crops in Orange (57.8%) and pasture/hay in Riverside (43.6%). The [conversion table](results/land_cover_conversions.csv) reports both measures for each decade and the full period.

These are descriptive comparisons. Developed land includes roads, commercial areas and developed open space. A decline in the countywide ratio cannot establish what happened to individual housing lots or whether population growth caused land conversion.

## Data sources

All three public datasets are included as [study-area snapshots](raw_data/README.md). The repository also includes the Census county-code lookup, source links, retrieval dates and checksums.

| Public source | Variables and units | Use in the analysis |
| --- | --- | --- |
| [U.S. Decennial Census county population](https://www.census.gov/library/visualizations/interactive/how-has-our-nations-population-changed.html) and [2020 county codes](https://www2.census.gov/geo/docs/reference/codes2020/national_county2020.txt) | `Population` counts people. `Year` is the census year. State, county and group are labels. FIPS codes are text identifiers. | The [California extract](raw_data/population/source_notes.md) combines the 2000 and 2010 Summary File 1 counts with the 2020 Demographic and Housing Characteristics File. Only Total Population enters the analysis. |
| [2020 Census TIGER/Line counties](https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.2020.html) | County polygons in longitude and latitude (degrees) with five-character `GEOID` values. | The [two polygons](raw_data/boundaries/README.md) define the same study area each year. The script projects them into the land-cover grid in meters. |
| [USGS Annual NLCD Land Cover, CONUS Collection 1.2](https://www.usgs.gov/centers/eros/science/usgs-eros-archive-land-cover-annual-nlcd-collection-12-land-cover) | A categorical code per 30 m × 30 m cell (900 m²) in 2000, 2010 and 2020. [Codes 21–24](https://www.mrlc.gov/data/legends/annual-nlcd-land-cover-legend) identify developed land. | The [three GeoTIFFs](raw_data/land_cover/README.md) provide developed acres and changes in classification at the same locations. |

## Cleaning and preprocessing

1. **Check the Census records.** The [population cleaner](scripts/1_clean_population.py) trims whitespace and validates thousands separators before converting counts to integers. The 4,176 California records contain 24 overlapping groups. Adding them would count some residents multiple times. The script checks each published total against the sum of the two complementary Hispanic or Latino and Not Hispanic or Latino groups. All six totals agree. The [audit](results/population_cleaning_report.txt) found 35 zero-population subgroup rows with dashes in age or percentage fields. No study population count was missing or imputed.
2. **Match county identifiers.** The population CSV lacks FIPS codes, so the cleaner restricts both sources to California and matches county names to the official lookup. It keeps leading zeros in Orange (`06059`) and Riverside (`06065`), removes equivalent repeated records and rejects conflicting counts or missing county-years.
3. **Compare the same cells.** The [land-cover cleaner](scripts/1_clean_land_cover.py) verifies each layer’s year, pixel checksum, class codes and 30 m equal-area grid (EPSG:5070). It counts cells whose centers fall inside each county and excludes NoData (250) across all years. [Common coverage](clean_data/county_land_cover.csv) was 99.988% in Orange, where 340 cells were excluded, and 100% in Riverside.
4. **Join and explore.** The [EDA script](scripts/2_explore_development.py) requires a one-to-one match on `geoid` and `year`. It divides developed acres by residents, converts the ratio to m² per person and compares 2000–2010, 2010–2020 and 2000–2020 directly.

Net change is the difference in developed acres between two years. Gross conversion counts land that began in another category and ended as developed. The percentage converted divides those acres by that category’s starting acres. A zero starting area gives `NA`. See the [spatial methods and limitations](docs/land_cover_analysis_plan.md) and [data dictionary](docs/data_dictionary.md) for details.

## Reproduce the analysis

Use Python 3.13 (tested with 3.13.1). Download and extract the repository or clone it with Git. Open a terminal in the repository folder containing `requirements.txt` and create a virtual environment.

```sh
python -m venv .venv
```

Activate it with `.\.venv\Scripts\Activate.ps1` in Windows PowerShell or `source .venv/bin/activate` on macOS or Linux. On systems where Python 3 is installed as `python3`, use that command to create the environment.

Install the [pinned dependencies](requirements.txt) and run the scripts in this order.

```sh
python -m pip install -r requirements.txt
python scripts/1_clean_population.py
python scripts/1_clean_land_cover.py
python scripts/2_explore_development.py
python -m unittest discover -s tests -v
```

Both cleaners must finish before the exploratory analysis. After installation the workflow runs offline without an API key. Rerunning replaces the generated tables, report and figure, leaving the source files unchanged.

| Step | What to check |
| --- | --- |
| Population cleaning | [Six county-year counts](clean_data/county_population.csv), [decade changes](results/population_change_by_decade.csv), [full-period changes](results/population_change_2000_2020.csv) and the [audit](results/population_cleaning_report.txt) |
| Land-cover cleaning | [Six area and coverage records](clean_data/county_land_cover.csv) and [72 conversion records](results/land_cover_conversions.csv) |
| Exploratory analysis | [Six joined observations](results/county_development.csv), [six period comparisons](results/development_change.csv) and the [300 dpi PNG](results/development_and_population.png) |
| Verification | The [tests](tests/) check source formatting, missing records, spatial alignment, conversion denominators, joins and growth calculations. |

**Optional source refresh.** The scripts [0_download_population.py](scripts/0_download_population.py), [0_prepare_boundaries.py](scripts/0_prepare_boundaries.py) and [0_download_land_cover.py](scripts/0_download_land_cover.py) rebuild the inputs. They can download and replace the stored snapshots. For the reported results, skip these scripts. The USGS service can change over time, so compare checksums after a refresh.

## Assistance

The project author chose the topic, developed the research questions and wrote the original analysis. OpenAI Codex assisted with this update’s Python scripts, data checks, visualization and documentation.
