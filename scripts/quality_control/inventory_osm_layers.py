"""
Local OSM/GIS Layer Inventory Utility
=======================================

Purpose:
    Inventory local GIS files without exporting spatial features.

Reports:
    - File name
    - Layer name
    - Feature count
    - Geometry type
    - CRS
    - File size

Supported formats:
    GeoPackage (.gpkg)
    Shapefile (.shp)

Output:
    Local metadata inventory CSV only.

No spatial features, coordinates, or geometries are exported.
"""

from pathlib import Path
import csv

import fiona


# =========================================================
# CONFIGURATION
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_INPUT_DIR = PROJECT_ROOT / "data" / "raw" / "osm"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "outputs" / "qc"

SUPPORTED_EXTENSIONS = {".gpkg", ".shp"}


# =========================================================
# INVENTORY
# =========================================================

def inventory_layers(input_dir: Path):

    records = []

    if not input_dir.exists():
        raise FileNotFoundError(
            f"Input directory does not exist: {input_dir}"
        )

    files = sorted(
        file for file in input_dir.rglob("*")
        if file.is_file()
        and file.suffix.lower() in SUPPORTED_EXTENSIONS
    )

    print(f"GIS files found: {len(files)}")

    for file_path in files:

        try:

            layers = fiona.listlayers(file_path)

            for layer_name in layers:

                with fiona.open(
                    file_path,
                    layer=layer_name
                ) as src:

                    records.append({
                        "file_name": file_path.name,
                        "layer_name": layer_name,
                        "feature_count": len(src),
                        "geometry_type": src.schema.get("geometry"),
                        "crs": src.crs.to_string()
                        if src.crs else "Unknown",
                        "file_size_mb": round(
                            file_path.stat().st_size / (1024 ** 2),
                            3
                        ),
                        "status": "OK",
                    })

        except Exception as exc:

            records.append({
                "file_name": file_path.name,
                "layer_name": "N/A",
                "feature_count": "N/A",
                "geometry_type": "N/A",
                "crs": "N/A",
                "file_size_mb": round(
                    file_path.stat().st_size / (1024 ** 2),
                    3
                ),
                "status": f"ERROR: {exc}",
            })

    return records


# =========================================================
# EXPORT METADATA INVENTORY
# =========================================================

def save_inventory(records, output_dir: Path):

    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "osm_layer_inventory.csv"

    fieldnames = [
        "file_name",
        "layer_name",
        "feature_count",
        "geometry_type",
        "crs",
        "file_size_mb",
        "status",
    ]

    with open(
        output_file,
        "w",
        newline="",
        encoding="utf-8"
    ) as csvfile:

        writer = csv.DictWriter(
            csvfile,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(records)

    print(f"\nInventory saved: {output_file}")
    print(f"Layers inventoried: {len(records)}")

    return output_file


# =========================================================
# MAIN
# =========================================================

def main():

    print("=" * 60)
    print("LOCAL OSM/GIS LAYER INVENTORY")
    print("=" * 60)

    print(f"Input directory: {DEFAULT_INPUT_DIR}")

    records = inventory_layers(DEFAULT_INPUT_DIR)

    if not records:
        print("No supported GIS layers found.")
        return

    save_inventory(records, DEFAULT_OUTPUT_DIR)

    print("\nInventory completed.")


if __name__ == "__main__":
    main()
