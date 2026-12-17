"""Run from the repository root with python -m unittest discover -s tests."""

from pathlib import Path
import runpy
import unittest

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
clean_population = runpy.run_path(str(ROOT / "scripts/1_clean_population.py"))["clean_population"]


class PopulationCleaningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = ROOT / "raw_data/population"
        cls.raw = pd.read_csv(source / "ca_county_population_source.csv", dtype=str)
        cls.codes = pd.read_csv(source / "national_county2020.txt", sep="|", dtype=str)
        cls.orange_2000 = cls.raw["County"].eq("Orange County") & cls.raw["Year"].eq("2000")
        cls.total = cls.orange_2000 & cls.raw["Group"].eq("Total Population")

    def test_snapshot_totals_and_order(self):
        result, removed = clean_population(self.raw.sample(frac=1, random_state=7), self.codes)
        self.assertEqual(removed, 0)
        self.assertEqual(result["geoid"].tolist(), ["06059"] * 3 + ["06065"] * 3)
        self.assertEqual(result["year"].tolist(), [2000, 2010, 2020] * 2)
        self.assertEqual(
            result["population"].tolist(),
            [2846289, 3010232, 3186989, 1545387, 2189641, 2418185],
        )

    def test_whitespace_and_equivalent_duplicate(self):
        raw = self.raw.copy()
        raw.loc[self.total, "County"] = " Orange County "
        raw.loc[self.total, "Population"] = " 2846289 "
        raw = pd.concat([raw, self.raw.loc[self.total]], ignore_index=True)
        result, removed = clean_population(raw, self.codes)
        self.assertEqual(removed, 1)
        self.assertEqual(len(result), 6)

    def test_conflicting_duplicate(self):
        extra = self.raw.loc[self.total].assign(Population="2,846,288")
        with self.assertRaisesRegex(ValueError, "Conflicting population"):
            clean_population(pd.concat([self.raw, extra]), self.codes)

    def test_missing_or_malformed_counts(self):
        for count in [None, "", "\u2013", "-12", "12.5", "28,46,289", "2,,846,289"]:
            with self.subTest(count=count):
                raw = self.raw.copy()
                raw.loc[self.total, "Population"] = count
                with self.assertRaisesRegex(ValueError, "malformed population for Orange County"):
                    clean_population(raw, self.codes)

    def test_incomplete_county_year(self):
        check = self.orange_2000 & self.raw["Group"].eq("Hispanic or Latino")
        for missing in [self.total, check, self.orange_2000]:
            with self.subTest(rows=missing.sum()):
                with self.assertRaisesRegex(ValueError, "Missing total or check group"):
                    clean_population(self.raw.loc[~missing], self.codes)

    def test_disagreement_with_origin_counts(self):
        raw = self.raw.copy()
        raw.loc[self.total, "Population"] = "2,846,288"
        with self.assertRaisesRegex(ValueError, "Origin counts disagree"):
            clean_population(raw, self.codes)

    def test_ambiguous_california_lookup(self):
        extra = self.codes.loc[
            self.codes["STATE"].eq("CA") & self.codes["COUNTYNAME"].eq("Orange County")
        ].assign(COUNTYFP="061")
        with self.assertRaisesRegex(ValueError, "county-code record"):
            clean_population(self.raw, pd.concat([self.codes, extra]))

    def test_lost_leading_zero(self):
        codes = self.codes.copy()
        codes.loc[codes["STATE"].eq("CA"), "STATEFP"] = "6"
        with self.assertRaisesRegex(ValueError, "California FIPS"):
            clean_population(self.raw, codes)
