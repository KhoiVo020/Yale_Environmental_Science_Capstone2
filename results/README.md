# Exploratory findings and next steps

**Population grew faster than developed land in both Orange and Riverside Counties, California, from 2000 to 2020.** I compared U.S. Census counts with USGS Annual NLCD land-cover maps for 2000, 2010 and 2020 to see how much land became developed and how developed area per resident changed.

## How did development compare with population growth?

| Measure, 2000–2020 | Orange County | Riverside County |
| --- | ---: | ---: |
| Population growth | 12.0% | 56.5% |
| Net increase in developed area | 17,210 acres | 126,205 acres |
| Developed area growth | 5.8% | 34.5% |
| Developed land per resident in 2000 | 420 m² | 957 m² |
| Developed land per resident in 2020 | 397 m² | 823 m² |
| Change in developed land per resident | −5.5% | −14.0% |

Riverside added more developed acres, yet its developed area per resident fell more sharply. Most of that decline occurred between 2000 and 2010, when the figure fell from 957 to 838 m² per resident. In Orange, the larger decline came in the second decade, from 413 to 397 m² per resident.

![The bars compare population and developed area growth. The lines show developed square meters per resident declining at each census in both counties.](development_and_population.png)

The [county-year observations](county_development.csv) and [changes by period](development_change.csv) provide the values behind the chart. I calculated percentage changes before rounding the displayed values.

## Which land-cover categories changed most?

**Grassland accounted for the most acres converted to development in both counties.** Of the land mapped as grassland in 2000, about 7,156 acres in Orange (35.6%) and 54,702 acres in Riverside (18.7%) were mapped as developed in 2020.

The [conversion table](land_cover_conversions.csv) also shows which categories lost the largest share of their original area to development. In Orange, 57.8% of cultivated cropland became developed. In Riverside, 43.6% of pasture and hay land became developed. Reporting both measures shows how a smaller category can lose a larger share of its area.

## What can these results tell us?

Developed land per resident is a countywide average that includes roads, commercial areas and developed open space. These comparisons cannot establish whether population growth caused the conversions or whether individual housing lots became smaller.

I used fixed 2020 county boundaries and compared only 30 m cells with valid classifications in all three years. That [coverage check](../clean_data/county_land_cover.csv) excluded 340 cells in Orange and none in Riverside. The [spatial methods](../docs/land_cover_analysis_plan.md) explain how classification uncertainty and county boundaries may affect the estimates.

## Next steps

1. Map where grassland, cropland and pasture became developed in each county.
2. Compare the acres and percentage of each category converted in 2000–2010 and 2010–2020 to see whether the main sources of new development changed.
3. Repeat the comparison without developed open space to check how the definition of development affects the per-resident trend.
4. Check whether historical Census boundaries differ from the 2020 polygons and review areas where mixed land cover may make classification less reliable.
