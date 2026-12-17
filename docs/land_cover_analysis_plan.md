# How the land-cover analysis works

The [land-cover cleaner](../scripts/1_clean_land_cover.py) implements the comparisons below. The [exploratory analysis](../scripts/2_explore_development.py) links the resulting areas to Census counts.

## Fix the study area

The three [Annual NLCD extracts](../raw_data/land_cover/README.md) use the same 30 m grid in the NAD83 / Conus Albers equal-area projection (EPSG:5070). The cleaner verifies the year, coordinates, cell size, coverage of the two counties, class codes, NoData value and pixel checksums. It projects the [2020 county polygons](../raw_data/boundaries/README.md) to this grid and assigns each cell by its center.

A cell must have a valid classification in all three years to enter any comparison. Orange retains 2,732,708 of 2,733,048 county cells (99.988%). The 340 excluded cells, about 76 acres, are missing in all three layers. Riverside retains all 21,016,758 cells. Code 11 (open water) is a valid classification. Code 250 represents missing data.

## Count developed cells and conversions

The [MRLC legend](https://www.mrlc.gov/data/legends/annual-nlcd-land-cover-legend) defines four developed classes, from developed open space (21) to high intensity (24). Each cell contributes 900 m², or `900 / 4046.8564224` acres. The calculation treats the entire cell as its mapped class. It cannot estimate the fraction covered by pavement.

Compare **2000–2010**, **2010–2020** and **2000–2020** directly from each pair of maps. A change from one developed intensity to another stays in the developed category.

- **Net change** is developed area at the end minus developed area at the start.
- **Gross conversion into development** counts cells that start in a nondeveloped category and end in codes 21–24. Summing `converted_acres` across starting categories gives the gross gain. Net change also accounts for cells that left development.
- **Percentage of a starting class converted** is `100 × converted_acres / starting_acres`. The denominator includes every cell of that starting class in the common study area. If a class was absent at the start, its percentage is undefined and the table records `NA`.

For example, Orange County had about 20,103 acres of grassland in 2000. Of those, 7,156 acres were mapped as developed in 2020, or 35.6%. The [conversion table](../results/land_cover_conversions.csv) keeps grassland, shrubland, pasture and crops separate.

## Compare with population

Join each county’s developed acres to its Census population on the five-character GEOID and year. Divide the area by the number of residents, then multiply acres per resident by 4,046.8564224 to express the result in m² per resident. Each percentage change uses the starting value for that interval. A 20-year comparison uses the two endpoints directly because a cell can change twice.

Mixed cover within a cell, classification errors and small differences along county edges can affect totals. A cell can also change and revert between maps. The analysis uses historical Census totals as published with a fixed 2020 map boundary. It does not reassign historical residents to that boundary. Annual land-cover classifications and Census Day counts can also differ in timing.
