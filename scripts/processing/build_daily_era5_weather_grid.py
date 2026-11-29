#  regenerate the weather table from the 15 extracted ERA5 monthly archives for the 810 grid cells, using July 2, 2025–September 30, 2026 to match the training period
#  reads the extracted ERA5 files and the existing grid, writes a new weather CSV, and prints a QA report

from pathlib import Path
import numpy as np
import pandas as pd
import xarray as xr

# ============================================================
# 1. PATHS AND SETTINGS
# ============================================================
PROJECT = Path(r"C:\Nai_PM2.5_Study")

ERA5_ROOT = (
    PROJECT
    / "Raw_data"
    / "02-ERA5_Meteorology"
    / "ERA5_extracted"
)

GRID_CSV = (
    PROJECT
    / "Processed_data"
    / "GeoAI_OSM_grid_predictors"
    / "nairobi_osm_grid_predictors_1km.csv"
)

OUT_DIR = (
    PROJECT
    / "Processed_data"
    / "GeoAI_weather_grid"
)
OUT_DIR.mkdir(parents=True, exist_ok=True)

OUT_CSV = OUT_DIR / "nairobi_weather_grid_daily_v2.csv"
QA_TXT = OUT_DIR / "nairobi_weather_grid_daily_v2_QA.txt"

START_DATE = pd.Timestamp("2025-07-02")
END_DATE = pd.Timestamp("2026-09-30")
UTC_OFFSET_HOURS = 3

EXPECTED_DATES = pd.date_range(
    START_DATE, END_DATE, freq="D"
)

WEATHER_VARS = ["u10", "v10", "d2m", "t2m", "sp", "blh"]

# ============================================================
# 2. LOAD AND VALIDATE GRID
# ============================================================
grid = pd.read_csv(GRID_CSV)

required = {"cell_id", "latitude", "longitude"}
missing = required - set(grid.columns)

if missing:
    raise ValueError(
        f"Grid CSV is missing columns: {sorted(missing)}"
    )

grid = grid[["cell_id", "latitude", "longitude"]].copy()
grid["latitude"] = pd.to_numeric(
    grid["latitude"], errors="coerce"
)
grid["longitude"] = pd.to_numeric(
    grid["longitude"], errors="coerce"
)
grid = grid.dropna(subset=["latitude", "longitude"])

if grid["cell_id"].duplicated().any():
    raise ValueError("Duplicate cell_id values in grid.")

if len(grid) != 810:
    raise ValueError(
        f"Expected 810 grid cells but found {len(grid)}."
    )

print("Grid cells:", len(grid))
print("Expected local dates:", len(EXPECTED_DATES))

# ============================================================
# 3. FIND EXTRACTED ERA5 FILES
# ============================================================
instant_files = sorted(
    ERA5_ROOT.glob(
        "ERA5_Nairobi_*/data_stream-oper_stepType-instant.nc"
    )
)

accum_files = sorted(
    ERA5_ROOT.glob(
        "ERA5_Nairobi_*/data_stream-oper_stepType-accum.nc"
    )
)

if len(instant_files) != 15 or len(accum_files) != 15:
    raise FileNotFoundError(
        "Expected 15 instant and 15 accumulated ERA5 files. "
        f"Found {len(instant_files)} instant and "
        f"{len(accum_files)} accumulated."
    )

instant_parts = []
accum_parts = []
instant = None
accum = None

try:
    # Load the monthly files and release their original handles.
    for path in instant_files:
        with xr.open_dataset(path) as ds:
            instant_parts.append(ds.load())

    for path in accum_files:
        with xr.open_dataset(path) as ds:
            accum_parts.append(ds.load())

    instant = xr.concat(
        instant_parts,
        dim="valid_time",
        data_vars="all",
        coords="minimal",
        compat="override"
    ).sortby("valid_time")

    accum = xr.concat(
        accum_parts,
        dim="valid_time",
        data_vars="all",
        coords="minimal",
        compat="override"
    ).sortby("valid_time")

    instant_times = pd.DatetimeIndex(
        pd.to_datetime(instant["valid_time"].values, utc=True)
    )
    accum_times = pd.DatetimeIndex(
        pd.to_datetime(accum["valid_time"].values, utc=True)
    )

    if instant_times.has_duplicates or accum_times.has_duplicates:
        raise ValueError("Duplicate ERA5 timestamps detected.")

    if not instant_times.equals(accum_times):
        raise ValueError(
            "Instant and accumulated ERA5 timestamps do not match."
        )

    missing_vars = set(WEATHER_VARS) - set(instant.data_vars)
    if missing_vars:
        raise ValueError(
            f"Missing instant variables: {sorted(missing_vars)}"
        )

    if "tp" not in accum.data_vars:
        raise ValueError("Accumulated ERA5 data has no tp variable.")

    # Sort spatial coordinates for interpolation.
    instant = instant.sortby("latitude").sortby("longitude")
    accum = accum.sortby("latitude").sortby("longitude")

    lat_min = float(instant["latitude"].min())
    lat_max = float(instant["latitude"].max())
    lon_min = float(instant["longitude"].min())
    lon_max = float(instant["longitude"].max())

    outside = grid[
        (grid["latitude"] < lat_min)
        | (grid["latitude"] > lat_max)
        | (grid["longitude"] < lon_min)
        | (grid["longitude"] > lon_max)
    ]

    if not outside.empty:
        raise ValueError(
            f"{len(outside)} grid cells are outside the ERA5 extent."
        )

    print("ERA5 timestamps:", len(instant_times))
    print(
        "ERA5 UTC range:",
        instant_times.min(),
        "to",
        instant_times.max()
    )
    print("ERA5 spatial extent check passed.")

    # ========================================================
    # 4. INTERPOLATE HOURLY WEATHER TO EACH GRID CELL
    # ========================================================
    records = []
    skipped_incomplete_days = 0

    for i, cell in enumerate(
        grid.itertuples(index=False), start=1
    ):
        lat = float(cell.latitude)
        lon = float(cell.longitude)

        ins = instant[WEATHER_VARS].interp(
            latitude=lat,
            longitude=lon,
            method="linear"
        )

        tp = accum["tp"].interp(
            latitude=lat,
            longitude=lon,
            method="linear"
        )

        hourly = pd.DataFrame({
            "timestamp_utc": instant_times,
            **{
                name: np.asarray(ins[name].values, dtype=float)
                for name in WEATHER_VARS
            },
            "tp_m": np.asarray(tp.values, dtype=float)
        })

        # Convert UTC timestamps to Nairobi local time.
        # Remove timezone after conversion to keep local dates naive.
        hourly["local_time"] = (
            hourly["timestamp_utc"]
            + pd.Timedelta(hours=UTC_OFFSET_HOURS)
        ).dt.tz_localize(None)

        hourly["date"] = hourly["local_time"].dt.normalize()

        # ====================================================
        # 5. CALCULATE DERIVED VARIABLES HOURLY
        # ====================================================
        hourly["temperature_c"] = hourly["t2m"] - 273.15
        hourly["dewpoint_c"] = hourly["d2m"] - 273.15

        u = hourly["u10"].to_numpy()
        v = hourly["v10"].to_numpy()

        hourly["wind_speed_10m"] = np.sqrt(u**2 + v**2)

        # Meteorological direction FROM which wind blows.
        # Degrees clockwise from north.
        hourly["wind_direction_10m"] = (
            270.0 - np.degrees(np.arctan2(v, u))
        ) % 360.0

        # Magnus approximation for relative humidity.
        temp = hourly["temperature_c"]
        dew = hourly["dewpoint_c"]

        es = 6.112 * np.exp(
            (17.67 * temp) / (temp + 243.5)
        )
        e = 6.112 * np.exp(
            (17.67 * dew) / (dew + 243.5)
        )

        hourly["relative_humidity"] = (
            100.0 * e / es
        ).clip(0, 100)

        # ERA5 tp in metres; convert to millimetres.
        hourly["precipitation_mm_hour"] = (
            hourly["tp_m"] * 1000.0
        )

        all_hourly_vars = WEATHER_VARS + [
            "temperature_c",
            "dewpoint_c",
            "wind_speed_10m",
            "wind_direction_10m",
            "relative_humidity",
            "precipitation_mm_hour"
        ]

        daily_rows = []

        for date, day in hourly.groupby("date", sort=True):
            if date < START_DATE or date > END_DATE:
                continue

            # Require all 24 hours for a local calendar day.
            if (
                len(day) != 24
                or day["local_time"].dt.hour.nunique() != 24
            ):
                skipped_incomplete_days += 1
                continue

            if day[all_hourly_vars].isna().any().any():
                skipped_incomplete_days += 1
                continue

            # Circular mean of hourly wind direction.
            directions_rad = np.deg2rad(
                day["wind_direction_10m"].to_numpy()
            )
            sin_mean = np.sin(directions_rad).mean()
            cos_mean = np.cos(directions_rad).mean()

            if np.hypot(sin_mean, cos_mean) < 1e-10:
                daily_wind_direction = np.nan
            else:
                daily_wind_direction = (
                    np.degrees(
                        np.arctan2(sin_mean, cos_mean)
                    ) + 360.0
                ) % 360.0

            row = {
                "cell_id": cell.cell_id,
                "date": date,
                "valid_hours": 24,

                **{
                    name: float(day[name].mean())
                    for name in WEATHER_VARS
                },

                "temperature_c": float(
                    day["temperature_c"].mean()
                ),
                "dewpoint_c": float(
                    day["dewpoint_c"].mean()
                ),
                "wind_speed_10m": float(
                    day["wind_speed_10m"].mean()
                ),
                "wind_direction_10m": daily_wind_direction,
                "relative_humidity": float(
                    day["relative_humidity"].mean()
                ),

                # Validated convention: sum hourly precipitation
                # in mm over the Nairobi local calendar day.
                "precipitation_mm_day": float(
                    day["precipitation_mm_hour"].sum()
                )
            }

            daily_rows.append(row)

        records.extend(daily_rows)

        if i % 50 == 0 or i == len(grid):
            print(f"Processed {i}/{len(grid)} grid cells")

    # ========================================================
    # 6. ASSEMBLE TABLE AND NORMALIZE DATES
    # ========================================================
    weather = pd.DataFrame(records)

    if weather.empty:
        raise ValueError(
            "No daily weather records produced. "
            "Check ERA5 timestamps and local-date aggregation."
        )

    # Dates here represent Nairobi local calendar dates,
    # so they should be timezone-naive.
    weather["date"] = pd.to_datetime(
        weather["date"], errors="raise"
    ).dt.normalize()

    weather = weather.loc[
        weather["date"].between(START_DATE, END_DATE)
    ].copy()

    weather = weather.sort_values(
        ["cell_id", "date"]
    ).reset_index(drop=True)

    # ========================================================
    # 7. QUALITY ASSURANCE
    # ========================================================
    expected_keys = len(grid) * len(EXPECTED_DATES)

    duplicate_keys = int(
        weather.duplicated(["cell_id", "date"]).sum()
    )

    dates_present = pd.DatetimeIndex(
        weather["date"].drop_duplicates()
    ).sort_values()

    missing_dates = EXPECTED_DATES.difference(dates_present)

    days_per_cell = weather.groupby("cell_id")["date"].nunique()
    cells_per_date = weather.groupby("date")["cell_id"].nunique()

    feature_cols = [
        "u10", "v10", "d2m", "t2m", "sp", "blh",
        "precipitation_mm_day", "temperature_c", "dewpoint_c",
        "wind_speed_10m", "wind_direction_10m",
        "relative_humidity"
    ]

    missing_counts = weather[feature_cols].isna().sum()
    numeric_features = weather[feature_cols]

    qa_lines = [
        "WEATHER GRID QA — VERSION 2",
        f"Rows: {len(weather)}",
        f"Grid cells: {weather['cell_id'].nunique()}",
        f"Expected dates: {len(EXPECTED_DATES)}",
        f"Unique dates produced: {len(dates_present)}",
        f"Expected cell-date records: {expected_keys}",
        f"Actual cell-date records: {len(weather)}",
        f"Duplicate cell-date keys: {duplicate_keys}",
        "Missing dates: "
        + str([d.strftime("%Y-%m-%d") for d in missing_dates]),
        "Cells with full expected coverage: "
        + str(int((days_per_cell == len(EXPECTED_DATES)).sum())),
        "Cells with full produced-date coverage: "
        + str(int((days_per_cell == len(dates_present)).sum())),
        f"Minimum days per cell: {int(days_per_cell.min())}",
        f"Maximum days per cell: {int(days_per_cell.max())}",
        f"Minimum cells per date: {int(cells_per_date.min())}",
        f"Maximum cells per date: {int(cells_per_date.max())}",
        "Incomplete local days skipped: "
        + str(skipped_incomplete_days),
        "",
        "MISSING VALUES BY FEATURE",
        missing_counts.to_string(),
        "",
        "FEATURE SUMMARY",
        numeric_features.describe().round(4).to_string()
    ]

    qa_text = "\n".join(qa_lines)

    # ========================================================
    # 8. SAVE OUTPUTS
    # ========================================================
    weather["date"] = weather["date"].dt.strftime("%Y-%m-%d")

    weather.to_csv(OUT_CSV, index=False)
    QA_TXT.write_text(qa_text, encoding="utf-8")

    print("\n" + qa_text)
    print("\nSaved weather table:", OUT_CSV)
    print("Saved QA report:", QA_TXT)

    if duplicate_keys != 0:
        print("WARNING: Duplicate cell-date keys detected.")

    if len(missing_dates) > 0:
        print("WARNING: Expected dates are missing.")

    if len(weather) != expected_keys:
        print("WARNING: Row count differs from expected.")

    if missing_counts.any():
        print("WARNING: Missing feature values detected.")

finally:
    # Close concatenated datasets and release resources.
    for ds_name in ("instant", "accum"):
        ds_obj = locals().get(ds_name)
        if ds_obj is not None:
            try:
                ds_obj.close()
            except Exception:
                pass

    for ds_obj in instant_parts + accum_parts:
        try:
            ds_obj.close()
        except Exception:
            pass