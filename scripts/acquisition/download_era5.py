"""
Download ERA5 hourly single-level meteorological data for the Nairobi PM2.5 study.

Study period:
    July 2025 – September 2026

Data:
    ERA5 hourly single-level reanalysis

Variables:
    - 10m u-component of wind
    - 10m v-component of wind
    - 2m dewpoint temperature
    - 2m temperature
    - Surface pressure
    - Total precipitation
    - Boundary layer height

Downloads are organized monthly in NetCDF format.

Download safety:
    - Existing completed files are skipped.
    - Downloads are saved to temporary files first.
    - Temporary files are promoted to final files only after successful retrieval.
    - Incomplete temporary files are removed after failed downloads.
"""

from pathlib import Path
import calendar
import argparse

import cdsapi


# =========================================================
# CONFIGURATION
# =========================================================

DATASET = "reanalysis-era5-single-levels"

START_YEAR = 2025
START_MONTH = 7

END_YEAR = 2026
END_MONTH = 9

# ERA5 area format: [North, West, South, East]
AREA = [-1.0, 36.5, -1.5, 37.25]

VARIABLES = [
    "10m_u_component_of_wind",
    "10m_v_component_of_wind",
    "2m_dewpoint_temperature",
    "2m_temperature",
    "surface_pressure",
    "total_precipitation",
    "boundary_layer_height",
]

HOURS = [f"{hour:02d}:00" for hour in range(24)]


# =========================================================
# MONTH GENERATOR
# =========================================================

def generate_months(start_year, start_month, end_year, end_month):
    """Generate year/month pairs for the inclusive study period."""

    year = start_year
    month = start_month

    while (year, month) <= (end_year, end_month):
        yield year, month

        if month == 12:
            year += 1
            month = 1
        else:
            month += 1


# =========================================================
# DOWNLOAD FUNCTION
# =========================================================

def download_era5(output_dir: Path):
    """Download ERA5 data month by month."""

    output_dir.mkdir(parents=True, exist_ok=True)

    client = cdsapi.Client()

    months = list(
        generate_months(
            START_YEAR,
            START_MONTH,
            END_YEAR,
            END_MONTH,
        )
    )

    print(f"Total monthly downloads: {len(months)}")
    print(f"Output directory: {output_dir}")

    for year, month in months:

        month_name = calendar.month_name[month]

        output_file = (
            output_dir
            / f"ERA5_Nairobi_{month_name}_{year}.nc"
        )

        # Avoid downloading files that already exist
        if output_file.exists():
            print(f"Skipping existing file: {output_file.name}")
            continue

        # Temporary file used until the download completes successfully
        temp_file = output_file.with_suffix(".tmp.nc")

        # Remove leftover temporary file from a previous failed download
        if temp_file.exists():
            temp_file.unlink()

        days = [
            f"{day:02d}"
            for day in range(
                1,
                calendar.monthrange(year, month)[1] + 1
            )
        ]

        request = {
            "product_type": ["reanalysis"],
            "variable": VARIABLES,
            "year": [str(year)],
            "month": [f"{month:02d}"],
            "day": days,
            "time": HOURS,
            "area": AREA,
            "data_format": "netcdf",
            "download_format": "unarchived",
        }

        print(f"\nDownloading: {month_name} {year}")

        try:
            # Download to temporary file
            client.retrieve(
                DATASET,
                request,
                str(temp_file),
            )

            # Rename only after successful retrieval
            temp_file.replace(output_file)

            print(f"Completed: {output_file.name}")

        except Exception as e:

            # Remove incomplete temporary file if download fails
            if temp_file.exists():
                temp_file.unlink()

            print(f"Failed: {month_name} {year} — {e}")
            raise

    print("\nERA5 download process completed.")


# =========================================================
# MAIN
# =========================================================

def main():

    parser = argparse.ArgumentParser(
        description="Download ERA5 hourly meteorological data."
    )

    parser.add_argument(
        "--output-dir",
        type=str,
        default="data/raw/era5",
        help="Directory for downloaded ERA5 NetCDF files.",
    )

    args = parser.parse_args()

    download_era5(Path(args.output_dir))


if __name__ == "__main__":
    main()
