"""Check cell matching with tiny synthetic rasters, without a download."""

import hashlib
from pathlib import Path
import runpy
from types import SimpleNamespace
import unittest

import numpy as np
from rasterio.io import MemoryFile
from rasterio.transform import from_origin
from shapely.geometry import box


ROOT = Path(__file__).resolve().parents[1]
script = runpy.run_path(str(ROOT / "scripts/1_clean_land_cover.py"))
read_layer = script["read_layer"]
summarize_county = script["summarize_county"]


class LandCoverTests(unittest.TestCase):
    def setUp(self):
        self.transform = from_origin(-15, 15, 30, 30)
        # The seventh cell overlaps the polygon but its center is outside.
        self.county = SimpleNamespace(
            GEOID="06059", NAMELSAD="Orange County", geometry=box(-10, -10, 170, 10)
        )
        self.layers = {
            2000: np.array([[52, 52, 71, 21, 81, 22, 24]], dtype="uint8"),
            2010: np.array([[21, 52, 22, 23, 250, 52, 24]], dtype="uint8"),
            2020: np.array([[71, 22, 24, 22, 21, 81, 24]], dtype="uint8"),
        }

    def test_common_footprint_and_endpoint_changes(self):
        annual, changes = summarize_county(self.county, self.layers, self.transform)
        self.assertEqual([row["developed_cells"] for row in annual], [2, 3, 3])
        for row in annual:
            self.assertEqual(row["county_cells"], 6)
            self.assertEqual(row["valid_cells"], 5)  # Exclude cell 5 even in 2000 and 2020.
            self.assertEqual(row["excluded_cells"], 1)
        self.assertEqual(len(changes), 36)
        full = {row["starting_code"]: row for row in changes
                if row["start_year"] == 2000 and row["end_year"] == 2020}
        # One shrub cell reverts from development and one becomes developed.
        self.assertAlmostEqual(full[52]["converted_acres"], 900 / 4046.8564224)
        self.assertEqual(full[52]["percent_starting_class_converted"], 50)
        self.assertEqual(full[71]["percent_starting_class_converted"], 100)
        self.assertIsNone(full[81]["percent_starting_class_converted"])
        self.assertNotIn(21, full)  # A change of development intensity is excluded.

    def test_missing_coverage(self):
        self.layers[2010][:] = 250
        with self.assertRaisesRegex(ValueError, "No common valid cells"):
            summarize_county(self.county, self.layers, self.transform)

    def test_grid_classes_and_checksum(self):
        pixels = self.layers[2010]
        metadata = {
            "bounds_m": [-15, -15, 195, 15],
            "layers": {"2010": {"pixels_sha256": hashlib.sha256(pixels).hexdigest()}},
        }
        with MemoryFile() as file, file.open(
            driver="GTiff", width=7, height=1, count=1, dtype="uint8",
            nodata=250, crs="EPSG:5070", transform=self.transform,
        ) as raster:
            raster.write(pixels, 1)
            raster.update_tags(YEAR=2010)
            loaded = read_layer(raster, 2010, self.transform, metadata)
            np.testing.assert_array_equal(loaded, pixels)
            with self.assertRaisesRegex(ValueError, "YEAR"):
                read_layer(raster, 2020, self.transform, metadata)
            with self.assertRaisesRegex(ValueError, "grid"):
                read_layer(raster, 2010, from_origin(-14, 15, 30, 30), metadata)
            for code, message in [(55, "class codes"), (82, "checksum")]:
                raster.write(np.full((1, 7), code, dtype="uint8"), 1)
                with self.assertRaisesRegex(ValueError, message):
                    read_layer(raster, 2010, self.transform, metadata)
