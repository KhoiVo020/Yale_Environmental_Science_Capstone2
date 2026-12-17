# Capstone Prompt 2 discussion draft

This earlier draft describes the population-only stage. The [current discussion post](discussion_post.md) includes the land-cover results and chart.

Repository: [Yale Environmental Science Capstone](https://github.com/KhoiVo020/Yale_Environmental_Science_Capstone2)

My project investigates land-cover change and population growth in Orange and Riverside Counties, California, using 2000, 2010, and 2020 observations. For this stage, I used Python and pandas to filter the Census data to the two counties and total-population records, convert population counts from text to numbers, preserve and join county identifiers, and check for missing or duplicate county-year observations. I then calculated new columns for population changes and used `groupby()` and `agg()` to summarize growth within each county; these steps produced a consistent table for later comparison with land-cover areas. Next, I will compare matched Annual NLCD cells and report both acres converted to development and the percentage of each starting land-cover category converted, so a category with a large initial area does not automatically appear to be the most affected.
