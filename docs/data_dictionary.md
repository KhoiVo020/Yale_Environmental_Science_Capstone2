# Data dictionary

The [source notes](../raw_data/README.md) describe the original files. The generated CSVs use these keys.

| Column | Meaning |
| --- | --- |
| `geoid` | Five-character county code. Read as text to retain the leading zero in `06059` (Orange) and `06065` (Riverside). |
| `county` | Full county name in California. |
| `year` | Census and land-cover observation year, one of 2000, 2010 and 2020. |
| `start_year`, `end_year` | Years compared. Percentage changes use the starting year as the baseline. |

## Population

[County population](../clean_data/county_population.csv) contains one row per county and year. `population` counts residents in the decennial Census.

[Decade changes](../results/population_change_by_decade.csv) give `starting_population` and `ending_population` in people. The [full-period table](../results/population_change_2000_2020.csv) records `census_years` (number of observations), `population_2000` and `population_2020`. In both, `population_change` is the difference in residents and `population_change_pct` is that difference divided by the starting count, multiplied by 100.

## Land cover

[County land cover](../clean_data/county_land_cover.csv) contains one row per county and year.

| Column | Meaning |
| --- | --- |
| `county_cells` | Number of 30 m cells whose centers fall inside the 2020 county polygon. |
| `valid_cells`, `excluded_cells` | Cells with a classification in all three years, and cells missing in any year. |
| `coverage_pct` | Percent of county cells valid in every observation year. |
| `developed_cells` | Valid cells classified as developed (21–24) in the specified year. |
| `developed_acres` | Developed cells multiplied by 900 m² and divided by 4,046.8564224 m² per acre. |

[Land-cover conversions](../results/land_cover_conversions.csv) has one row per county, comparison period and nondeveloped starting category. There are 72 rows across two counties, three intervals and twelve starting categories.

| Column | Meaning |
| --- | --- |
| `starting_code`, `starting_land_cover` | Original [Annual NLCD class](https://www.mrlc.gov/data/legends/annual-nlcd-land-cover-legend) and label. |
| `starting_acres` | Area of the class at the start of the interval on the common grid. |
| `converted_acres` | Area of that class mapped as developed by the end of the interval. |
| `percent_starting_class_converted` | Converted acres divided by starting acres, multiplied by 100. `NA` indicates zero starting acres. |

## Exploratory analysis

[County development](../results/county_development.csv) joins population and developed acres by county and year. `developed_acres_per_resident` divides acres by the population. `developed_m2_per_resident` expresses the same ratio in square meters per person.

[Changes by period](../results/development_change.csv) contains the two decades and the full period for each county. `net_developed_acres` equals ending acres minus starting acres. The fields `population_change_pct`, `developed_area_change_pct` and `developed_area_per_resident_change_pct` each use `100 × (ending value / starting value − 1)`. The [chart](../results/development_and_population.png) rounds growth to one decimal place and area per resident to whole square meters.
