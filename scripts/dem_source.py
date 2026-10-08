#!/usr/bin/env python3
"""Resolve DEM source metadata and ordered Copernicus download candidates."""

import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from cell_to_bbox import parse_cell  # noqa: E402


def source_candidates(cell: str):
    """Return ordered source candidates for a 0.25 degree DEM cell.

    GLO-30 remains primary. GLO-90 is a deterministic fallback for public
    GLO-30 object misses, using Copernicus resolution code 30 filenames.
    """
    meta = parse_cell(cell)
    source_tile = meta["source_tile"]
    lat = f"{source_tile['lat_hem']}{source_tile['lat_int']:02d}"
    lon = f"{source_tile['lon_hem']}{source_tile['lon_int']:03d}"

    def candidate(dataset, bucket, resolution_code):
        filename = f"Copernicus_DSM_COG_{resolution_code}_{lat}_00_{lon}_00_DEM"
        return {
            "dataset": dataset,
            "bucket": bucket,
            "filename": filename,
            "s3_key": f"{filename}/{filename}.tif",
        }

    return [
        candidate("glo30", "copernicus-dem-30m", "10"),
        candidate("glo90", "copernicus-dem-90m", "30"),
    ]


def metadata(cell: str):
    result = parse_cell(cell)
    result["source_candidates"] = source_candidates(cell)
    return result


def main():
    if len(sys.argv) != 2:
        print("usage: dem_source.py <cell_name>", file=sys.stderr)
        sys.exit(2)
    try:
        result = metadata(sys.argv[1])
    except ValueError as e:
        print(str(e), file=sys.stderr)
        sys.exit(2)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
