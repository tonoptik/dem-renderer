import importlib.util
import json
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "dem_source.py"


def load_module():
    spec = importlib.util.spec_from_file_location("dem_source", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DemSourceTests(unittest.TestCase):
    def test_n4150_e04475_candidates_are_glo30_then_global_90m(self):
        dem_source = load_module()

        candidates = dem_source.source_candidates("N4150_E04475")

        self.assertEqual(candidates, [
            {
                "dataset": "glo30",
                "bucket": "copernicus-dem-30m",
                "filename": "Copernicus_DSM_COG_10_N41_00_E044_00_DEM",
                "s3_key": "Copernicus_DSM_COG_10_N41_00_E044_00_DEM/Copernicus_DSM_COG_10_N41_00_E044_00_DEM.tif",
            },
            {
                "dataset": "glo90",
                "bucket": "copernicus-dem-90m",
                "filename": "Copernicus_DSM_COG_30_N41_00_E044_00_DEM",
                "s3_key": "Copernicus_DSM_COG_30_N41_00_E044_00_DEM/Copernicus_DSM_COG_30_N41_00_E044_00_DEM.tif",
            },
        ])

    def test_normal_glo30_cell_remains_primary_candidate(self):
        dem_source = load_module()

        first = dem_source.source_candidates("N4225_E01850")[0]

        self.assertEqual(first["bucket"], "copernicus-dem-30m")
        self.assertEqual(first["filename"], "Copernicus_DSM_COG_10_N42_00_E018_00_DEM")
        self.assertEqual(first["s3_key"], "Copernicus_DSM_COG_10_N42_00_E018_00_DEM/Copernicus_DSM_COG_10_N42_00_E018_00_DEM.tif")

    def test_cli_outputs_bbox_and_ordered_source_candidates(self):
        result = subprocess.run(
            ["python", str(SCRIPT), "N4150_E04475"],
            check=True,
            text=True,
            capture_output=True,
        )

        payload = json.loads(result.stdout)
        self.assertEqual(payload["source_tile"]["s3_key"], "Copernicus_DSM_COG_10_N41_00_E044_00_DEM/Copernicus_DSM_COG_10_N41_00_E044_00_DEM.tif")
        self.assertEqual([candidate["bucket"] for candidate in payload["source_candidates"]], [
            "copernicus-dem-30m",
            "copernicus-dem-90m",
        ])


if __name__ == "__main__":
    unittest.main()
