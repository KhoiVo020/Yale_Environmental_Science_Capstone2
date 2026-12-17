"""Test county-year joins and growth calculations independently of the map files."""

from pathlib import Path
import runpy
import unittest

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
eda = runpy.run_path(str(ROOT / "scripts/2_explore_development.py"))
combine_sources = eda["combine_sources"]
summarize_changes = eda["summarize_changes"]


class DevelopmentTests(unittest.TestCase):
    def setUp(self):
        self.population = pd.DataFrame({
            "geoid": ["06059"] * 3 + ["06065"] * 3,
            "county": ["Orange County"] * 3 + ["Riverside County"] * 3,
            "year": [2000, 2010, 2020] * 2,
            "population": [100, 125, 150, 50, 75, 100],
        })
        self.land = self.population.drop(columns="population")
        self.land["developed_acres"] = [10, 11, 12, 5, 5, 5]

    def test_growth_and_per_resident_area(self):
        data = combine_sources(self.population, self.land.iloc[::-1])
        self.assertAlmostEqual(data.iloc[0].developed_m2_per_resident, 404.68564224)
        changes = summarize_changes(data)
        self.assertEqual(len(changes), 6)
        full = changes.query("start_year == 2000 and end_year == 2020").set_index("geoid")
        self.assertAlmostEqual(full.loc["06059", "population_change_pct"], 50)
        self.assertAlmostEqual(full.loc["06059", "net_developed_acres"], 2)
        self.assertAlmostEqual(full.loc["06059", "developed_area_change_pct"], 20)
        # 0.10 to 0.08 acres per resident is a 20% decline.
        self.assertAlmostEqual(full.loc["06059", "developed_area_per_resident_change_pct"], -20)
        self.assertAlmostEqual(full.loc["06065", "developed_area_per_resident_change_pct"], -50)

    def test_reject_incomplete_or_duplicate_joins(self):
        with self.assertRaisesRegex(ValueError, "six county-years"):
            combine_sources(self.population, self.land.iloc[:-1])
        with self.assertRaises(pd.errors.MergeError):
            combine_sources(self.population, pd.concat([self.land, self.land.iloc[:1]]))
        self.land.loc[0, "county"] = "Riverside County"
        with self.assertRaisesRegex(ValueError, "County names"):
            combine_sources(self.population, self.land)

    def test_reject_invalid_denominators(self):
        for value in [0, -1, float("inf")]:
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "positive"):
                combine_sources(self.population.assign(population=value), self.land)
