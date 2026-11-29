# ================================================================
# NAIROBI PM2.5 STUDY
# Corrected hourly-to-daily aggregation for model development
#
# Primary dataset:     >=12 valid hourly PM2.5 observations/day
# Sensitivity dataset: >=18 valid hourly PM2.5 observations/day
#
# Daily boundary: Nairobi local time (Africa/Nairobi, UTC+3)
# Precipitation: sum hourly accumulated tp (mm)
#
# IMPORTANT:
# - Hourly predictors are aggregated independently of PM2.5.
# - PM2.5 daily means use observed PM2.5 values only.
# - Static spatial predictors are recovered from the observed-
#   target dataset when they are constant within each site.
# - The first local day is excluded because the UTC source begins
#   at 00:00 UTC on 2025-07-01, leaving the first Nairobi day
#   incomplete.
# ================================================================

from pathlib import Path
import warnings
import numpy as np
import pandas as pd


# ================================================================
# 1. CONFIGURATION
# ================================================================

BASE_DIR = Path(r"C:\Nai_PM2.5_Study\Processed_data")

HOURLY_FILE = BASE_DIR / "cohort_50pct.csv"

OBSERVED_TARGET_FILE = (
    BASE_DIR
    / "model_candidate"
    / "model_readiness_and_cohorts"
    / "cohort_B_coverage50_observed_target.csv"
)

OUTPUT_DIR = BASE_DIR / "model_candidate" / "daily_modeling_corrected"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

TIMEZONE = "Africa/Nairobi"

STUDY_START = pd.Timestamp("2025-07-01").date()
STUDY_END = pd.Timestamp("2026-09-30").date()

PRIMARY_MIN_HOURS = 12
STRICT_MIN_HOURS = 18

# A daily PM2.5 target requires this many valid hourly observations.
TARGET = "pm25"

# Authoritative site coordinates in the full hourly dataset.
LATITUDE_COL = "nexus_latitude"
LONGITUDE_COL = "nexus_longitude"

# Hourly accumulated precipitation in millimetres.
PRECIP_COL = "tp"

# Output files
DAILY_ALL_FILE = OUTPUT_DIR / "daily_all_site_days.csv"
DAILY_PRIMARY_FILE = OUTPUT_DIR / "daily_primary_min12h.csv"
DAILY_STRICT_FILE = OUTPUT_DIR / "daily_sensitivity_min18h.csv"
STATIC_AUDIT_FILE = OUTPUT_DIR / "static_predictor_consistency.csv"
SUMMARY_FILE = OUTPUT_DIR / "daily_aggregation_summary.csv"
PREDICTOR_LIST_FILE = OUTPUT_DIR / "daily_model_predictor_columns.csv"


# ================================================================
# 2. HELPER FUNCTIONS
# ================================================================

def require_columns(df, columns, label):
    """Stop if required columns are absent."""
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise ValueError(
            f"{label} is missing required columns: {missing}"
        )


def numeric_or_nan(series):
    """Convert a column to numeric without crashing on bad values."""
    return pd.to_numeric(series, errors="coerce")


def assert_unique_keys(df, keys, label):
    """Ensure that each key combination occurs only once."""
    duplicate_count = df.duplicated(keys).sum()

    if duplicate_count:
        raise ValueError(
            f"{label} contains {duplicate_count:,} duplicate rows "
            f"for key(s) {keys}. Resolve duplicates before aggregation."
        )


def safe_static_value(series):
    """
    Return one site-level value if non-missing values are constant.
    Return NaN if there are conflicting values.
    """
    values = series.dropna().drop_duplicates()

    if len(values) == 0:
        return np.nan

    if len(values) == 1:
        return values.iloc[0]

    return np.nan


# ================================================================
# 3. LOAD INPUT FILES
# ================================================================

print("=" * 72)
print("STEP 1 — Loading input datasets")
print("=" * 72)

if not HOURLY_FILE.exists():
    raise FileNotFoundError(f"Hourly dataset not found: {HOURLY_FILE}")

if not OBSERVED_TARGET_FILE.exists():
    raise FileNotFoundError(
        f"Observed-target dataset not found: {OBSERVED_TARGET_FILE}"
    )

hourly = pd.read_csv(HOURLY_FILE, low_memory=False)
observed = pd.read_csv(OBSERVED_TARGET_FILE, low_memory=False)

print(f"Hourly cohort shape: {hourly.shape}")
print(f"Observed-target shape: {observed.shape}")

require_columns(
    hourly,
    ["site_id", "datetime", TARGET, LATITUDE_COL, LONGITUDE_COL, PRECIP_COL],
    "Hourly cohort"
)

require_columns(
    observed,
    ["site_id", "datetime", TARGET],
    "Observed-target dataset"
)


# ================================================================
# 4. STANDARDIZE TIMESTAMPS
# ================================================================

print("\n" + "=" * 72)
print("STEP 2 — Standardizing timestamps")
print("=" * 72)

# Parse timestamps as UTC first, then convert to Nairobi local time.
hourly["datetime"] = pd.to_datetime(
    hourly["datetime"], errors="coerce", utc=True
)

observed["datetime"] = pd.to_datetime(
    observed["datetime"], errors="coerce", utc=True
)

if hourly["datetime"].isna().any():
    bad = int(hourly["datetime"].isna().sum())
    raise ValueError(f"Hourly cohort has {bad:,} invalid timestamps.")

if observed["datetime"].isna().any():
    bad = int(observed["datetime"].isna().sum())
    raise ValueError(f"Observed-target dataset has {bad:,} invalid timestamps.")

hourly["datetime_local"] = hourly["datetime"].dt.tz_convert(TIMEZONE)
observed["datetime_local"] = observed["datetime"].dt.tz_convert(TIMEZONE)

hourly["local_date"] = hourly["datetime_local"].dt.date
observed["local_date"] = observed["datetime_local"].dt.date

# The source begins at 00:00 UTC on July 1, which is 03:00 in Nairobi.
# Therefore, local July 1 is incomplete. Exclude it to avoid aggregating
# a partial daily predictor record.
ANALYSIS_START = max(
    pd.Timestamp(STUDY_START).date(),
    pd.Timestamp("2025-07-02").date()
)

hourly = hourly.loc[
    hourly["local_date"].between(ANALYSIS_START, STUDY_END)
].copy()

observed = observed.loc[
    observed["local_date"].between(ANALYSIS_START, STUDY_END)
].copy()

print(f"Analysis local-date range: {ANALYSIS_START} to {STUDY_END}")
print(f"Hourly rows in analysis period: {len(hourly):,}")
print(f"Observed-target rows in analysis period: {len(observed):,}")


# ================================================================
# 5. CHECK SITE-HOUR KEYS AND STANDARDIZE NUMERIC FIELDS
# ================================================================

print("\n" + "=" * 72)
print("STEP 3 — Checking site-hour keys")
print("=" * 72)

# UTC timestamps are used as the unique instant in time.
assert_unique_keys(hourly, ["site_id", "datetime"], "Hourly cohort")
assert_unique_keys(observed, ["site_id", "datetime"], "Observed-target dataset")

hourly[TARGET] = numeric_or_nan(hourly[TARGET])
observed[TARGET] = numeric_or_nan(observed[TARGET])

hourly[PRECIP_COL] = numeric_or_nan(hourly[PRECIP_COL])

# Negative precipitation values are not physically valid.
negative_tp = int((hourly[PRECIP_COL] < 0).sum())

if negative_tp:
    warnings.warn(
        f"{negative_tp:,} negative hourly precipitation values found. "
        "They will be treated as missing."
    )
    hourly.loc[hourly[PRECIP_COL] < 0, PRECIP_COL] = np.nan

print("Site-hour keys are unique in both input datasets.")
print(f"Negative precipitation values corrected to missing: {negative_tp:,}")


# ================================================================
# 6. IDENTIFY TIME-VARYING PREDICTORS EXPLICITLY
# ================================================================

print("\n" + "=" * 72)
print("STEP 4 — Selecting hourly predictors")
print("=" * 72)

# Predictors that vary over time and should be aggregated from the
# FULL hourly cohort, not from rows selected by PM2.5 availability.
base_hourly_predictors = [
    # Meteorology
    "u10",
    "v10",
    "d2m",
    "t2m",
    "sp",
    "blh",
    "tp",
    "temperature_c",
    "dewpoint_c",
    "wind_speed_10m",
    "wind_direction_10m",
    "relative_humidity",

    # Satellite products
    "tropomi_co",
    "tropomi_no2",
    "tropomi_o3_tropospheric",
    "tropomi_so2",

    # Land/environmental variables available in the hourly cohort
    "land_cover",
    "population",
    "built_up",
    "ndvi",

    # Other available site-level predictors
    "nearest_illegal_dumping_site_km",
    "illegal_dumping_sites_within_1km",
]

# Include explicitly named variables only when they exist.
hourly_predictors = [
    c for c in base_hourly_predictors
    if c in hourly.columns
]

# Road-related spatial predictors are numeric site-level variables.
# Include road lengths and densities at multiple buffer distances.
road_predictors = [
    c for c in hourly.columns
    if (
        c.lower().startswith("road_")
        or c.lower().startswith("roads_")
        or "road_length" in c.lower()
        or "road_density" in c.lower()
    )
]

hourly_predictors = list(
    dict.fromkeys(hourly_predictors + road_predictors)
)

# Do not average identifiers, timestamps, target values, coverage flags,
# coordinates, or derived time-index columns as generic predictors.
excluded_predictors = {
    "site_id",
    "datetime",
    "datetime_local",
    "local_date",
    "date",
    "hour",
    "day_of_week",
    "month",
    "day_of_year",
    "hour_sin",
    "hour_cos",
    "annual_sin",
    "annual_cos",
    "site_name",
    "previous_latitude",
    "previous_longitude",
    "latitude",
    "longitude",
    "nexus_latitude",
    "nexus_longitude",
    "pm25",
    "devices_reporting",
    "valid_readings",
    "coverage_pct",
    "include_25pct",
    "include_50pct",
    "include_75pct",
    "tp_mm_original",
}

hourly_predictors = [
    c for c in hourly_predictors
    if c not in excluded_predictors
]

if PRECIP_COL not in hourly_predictors:
    raise ValueError(
        f"Expected precipitation variable '{PRECIP_COL}' "
        "was not selected as an hourly predictor."
    )

if not hourly_predictors:
    raise ValueError("No hourly predictors were selected.")

# Convert selected predictors to numeric, failing only by coercing
# nonnumeric values to missing.
for col in hourly_predictors:
    hourly[col] = numeric_or_nan(hourly[col])

print(f"Selected hourly predictors: {len(hourly_predictors)}")
print("Precipitation aggregation: sum")
print("Other selected hourly predictors: daily mean")


# ================================================================
# 7. AGGREGATE PREDICTORS FROM THE FULL HOURLY COHORT
# ================================================================

print("\n" + "=" * 72)
print("STEP 5 — Aggregating hourly predictors")
print("=" * 72)

# Important: this aggregation does NOT filter by PM2.5 availability.
# Precipitation is summed; other predictors are averaged.
aggregation_rules = {
    col: ("sum" if col == PRECIP_COL else "mean")
    for col in hourly_predictors
}

daily_predictors = (
    hourly
    .groupby(["site_id", "local_date"], observed=True)
    .agg(aggregation_rules)
    .reset_index()
)

# Add authoritative coordinates, taking one consistent coordinate
# pair per site from the full hourly cohort.
coordinate_cols = [LATITUDE_COL, LONGITUDE_COL]

for col in coordinate_cols:
    hourly[col] = numeric_or_nan(hourly[col])

coordinate_check = (
    hourly.groupby("site_id", observed=True)[coordinate_cols]
    .nunique(dropna=True)
)

coordinate_conflicts = (
    (coordinate_check > 1).any(axis=1).sum()
)

if coordinate_conflicts:
    warnings.warn(
        f"{coordinate_conflicts:,} sites have changing authoritative "
        "coordinates. The first non-missing coordinate pair will be used; "
        "review coordinate changes before final modeling."
    )

site_coordinates = (
    hourly[["site_id"] + coordinate_cols]
    .groupby("site_id", observed=True)
    .agg({
        LATITUDE_COL: safe_static_value,
        LONGITUDE_COL: safe_static_value,
    })
    .reset_index()
)

daily_predictors = daily_predictors.merge(
    site_coordinates,
    on="site_id",
    how="left",
    validate="many_to_one"
)

print(f"Daily predictor records: {len(daily_predictors):,}")
print(f"Sites in daily predictor dataset: {daily_predictors['site_id'].nunique():,}")


# ================================================================
# 8. AGGREGATE DAILY PM2.5 TARGETS SEPARATELY
# ================================================================

print("\n" + "=" * 72)
print("STEP 6 — Aggregating daily PM2.5 targets")
print("=" * 72)

# The observed-target dataset contains observed PM2.5 records only.
# This step calculates the daily target and valid-hour count.
# It does not determine predictor daily means.
observed[TARGET] = numeric_or_nan(observed[TARGET])

valid_target = observed.loc[
    observed[TARGET].notna()
].copy()

daily_targets = (
    valid_target
    .groupby(["site_id", "local_date"], observed=True)
    .agg(
        pm25_daily_mean=(TARGET, "mean"),
        pm25_valid_hours=(TARGET, "count"),
        pm25_daily_median=(TARGET, "median"),
        pm25_daily_sd=(TARGET, "std"),
    )
    .reset_index()
)

print(f"Daily target records: {len(daily_targets):,}")


# ================================================================
# 9. PRESERVE STATIC SPATIAL PREDICTORS
# ================================================================

print("\n" + "=" * 72)
print("STEP 7 — Recovering additional static spatial predictors")
print("=" * 72)

# Some spatial predictors are available in the observed-target dataset
# but not in the full hourly cohort. Identify those columns and retain
# only numeric columns that are constant within each site.
#
# Do not treat target, timestamps, precipitation, or identifiers as
# static spatial predictors.

non_static_columns = {
    "site_id",
    "datetime",
    "datetime_local",
    "local_date",
    "date",
    "pm25",
    "pm25_daily_mean",
    "pm25_valid_hours",
    "pm25_daily_median",
    "pm25_daily_sd",
    "precipitation_mm",
    "tp",
    "tp_mm_original",
    "site_name",
    "latitude",
    "longitude",
    "site_lat",
    "site_lon",
    "previous_latitude",
    "previous_longitude",
    "nexus_latitude",
    "nexus_longitude",
    "hour",
    "day_of_week",
    "month",
    "day_of_year",
    "hour_sin",
    "hour_cos",
    "annual_sin",
    "annual_cos",
    "coverage_pct",
    "include_25pct",
    "include_50pct",
    "include_75pct",
    "devices_reporting",
    "valid_readings",
}

# Columns present in observed-target but absent from full hourly data.
extra_columns = [
    c for c in observed.columns
    if c not in hourly.columns
    and c not in non_static_columns
]

# Also exclude non-static columns even if they happen to be present.
extra_columns = [
    c for c in extra_columns
    if c not in non_static_columns
]

static_candidates = []

for col in extra_columns:
    numeric_values = numeric_or_nan(observed[col])

    # Only use numeric predictors here. Text metadata is not a model
    # predictor unless deliberately encoded in a separate step.
    if numeric_values.notna().sum() == 0:
        continue

    test = pd.DataFrame({
        "site_id": observed["site_id"],
        "_value": numeric_values
    })

    n_unique = (
        test.groupby("site_id", observed=True)["_value"]
        .nunique(dropna=True)
    )

    # A variable is accepted as static only if it has at most one
    # distinct non-missing value per site.
    if (n_unique <= 1).all():
        static_candidates.append(col)

print(f"Extra numeric columns examined: {len(extra_columns)}")
print(f"Columns accepted as site-level static predictors: {len(static_candidates)}")

# Write a consistency audit for all examined extra numeric columns.
audit_rows = []

for col in extra_columns:
    numeric_values = numeric_or_nan(observed[col])

    if numeric_values.notna().sum() == 0:
        continue

    test = pd.DataFrame({
        "site_id": observed["site_id"],
        "_value": numeric_values
    })

    n_unique = (
        test.groupby("site_id", observed=True)["_value"]
        .nunique(dropna=True)
    )

    audit_rows.append({
        "predictor": col,
        "sites_with_data": int(
            test.loc[test["_value"].notna(), "site_id"].nunique()
        ),
        "max_unique_values_within_site": (
            int(n_unique.max()) if len(n_unique) else 0
        ),
        "accepted_as_static": bool((n_unique <= 1).all()),
    })

static_audit = pd.DataFrame(audit_rows)
static_audit.to_csv(STATIC_AUDIT_FILE, index=False)

if static_candidates:
    static_source = observed[["site_id"] + static_candidates].copy()

    for col in static_candidates:
        static_source[col] = numeric_or_nan(static_source[col])

    static_by_site = (
        static_source
        .groupby("site_id", observed=True)[static_candidates]
        .agg(safe_static_value)
        .reset_index()
    )

    # Avoid duplicate column names when joining to daily predictors.
    static_candidates_to_add = [
        c for c in static_candidates
        if c not in daily_predictors.columns
    ]

    static_by_site = static_by_site[
        ["site_id"] + static_candidates_to_add
    ]

    daily_predictors = daily_predictors.merge(
        static_by_site,
        on="site_id",
        how="left",
        validate="many_to_one"
    )

    print(f"Static predictors joined: {len(static_candidates_to_add)}")
else:
    print("No additional consistent numeric static predictors were found.")


# ================================================================
# 10. JOIN DAILY TARGETS AND PREDICTORS
# ================================================================

print("\n" + "=" * 72)
print("STEP 8 — Joining daily predictors and targets")
print("=" * 72)

daily = daily_predictors.merge(
    daily_targets,
    on=["site_id", "local_date"],
    how="left",
    validate="one_to_one"
)

# Site-days with no valid PM2.5 observations remain in this full
# daily table, but their target and valid-hour count will be missing.
daily["pm25_valid_hours"] = (
    daily["pm25_valid_hours"].fillna(0).astype(int)
)

daily["local_date"] = pd.to_datetime(daily["local_date"])

# Derive calendar predictors from Nairobi local date.
daily["year"] = daily["local_date"].dt.year
daily["month"] = daily["local_date"].dt.month
daily["day_of_year"] = daily["local_date"].dt.dayofyear
daily["day_of_week"] = daily["local_date"].dt.dayofweek

# Annual cyclical terms based on the local day of year.
days_in_year = np.where(
    daily["local_date"].dt.is_leap_year,
    366,
    365
)

daily["annual_sin"] = np.sin(
    2 * np.pi * daily["day_of_year"] / days_in_year
)

daily["annual_cos"] = np.cos(
    2 * np.pi * daily["day_of_year"] / days_in_year
)

# Make the daily target eligibility explicit.
daily["eligible_min12h"] = (
    daily["pm25_valid_hours"] >= PRIMARY_MIN_HOURS
)

daily["eligible_min18h"] = (
    daily["pm25_valid_hours"] >= STRICT_MIN_HOURS
)

# Save all site-days, including days below the target-hour thresholds.
daily.to_csv(DAILY_ALL_FILE, index=False)

print(f"All daily site records: {len(daily):,}")
print(f"All sites represented: {daily['site_id'].nunique():,}")


# ================================================================
# 11. CREATE PRIMARY AND SENSITIVITY DATASETS
# ================================================================

print("\n" + "=" * 72)
print("STEP 9 — Creating model-ready datasets")
print("=" * 72)

primary = daily.loc[
    daily["eligible_min12h"]
    & daily["pm25_daily_mean"].notna()
].copy()

strict = daily.loc[
    daily["eligible_min18h"]
    & daily["pm25_daily_mean"].notna()
].copy()

primary.to_csv(DAILY_PRIMARY_FILE, index=False)
strict.to_csv(DAILY_STRICT_FILE, index=False)

print(f"Primary dataset (>=12 valid hours): {len(primary):,} site-days")
print(f"Primary sites: {primary['site_id'].nunique():,}")

print(f"Strict dataset (>=18 valid hours): {len(strict):,} site-days")
print(f"Strict sites: {strict['site_id'].nunique():,}")


# ================================================================
# 12. CHECK DAILY COVERAGE AND TARGET SUMMARY
# ================================================================

print("\n" + "=" * 72)
print("STEP 10 — Summarizing daily datasets")
print("=" * 72)

summary_rows = []

for label, frame in [
    ("all_site_days", daily),
    ("primary_min12h", primary),
    ("sensitivity_min18h", strict),
]:
    target_values = frame["pm25_daily_mean"].dropna()

    summary_rows.append({
        "dataset": label,
        "site_days": int(len(frame)),
        "unique_sites": int(frame["site_id"].nunique()),
        "mean_valid_pm25_hours": (
            float(frame["pm25_valid_hours"].mean())
            if len(frame) else np.nan
        ),
        "median_valid_pm25_hours": (
            float(frame["pm25_valid_hours"].median())
            if len(frame) else np.nan
        ),
        "pm25_daily_mean_ug_m3": (
            float(target_values.mean())
            if len(target_values) else np.nan
        ),
        "pm25_daily_sd_ug_m3": (
            float(target_values.std())
            if len(target_values) > 1 else np.nan
        ),
        "pm25_daily_median_ug_m3": (
            float(target_values.median())
            if len(target_values) else np.nan
        ),
        "pm25_daily_p95_ug_m3": (
            float(target_values.quantile(0.95))
            if len(target_values) else np.nan
        ),
        "pm25_daily_min_ug_m3": (
            float(target_values.min())
            if len(target_values) else np.nan
        ),
        "pm25_daily_max_ug_m3": (
            float(target_values.max())
            if len(target_values) else np.nan
        ),
    })

summary = pd.DataFrame(summary_rows)
summary.to_csv(SUMMARY_FILE, index=False)

print(summary.to_string(index=False))


# ================================================================
# 13. CHECK PRECIPITATION AND PREDICTOR MISSINGNESS
# ================================================================

print("\n" + "=" * 72)
print("STEP 11 — Predictor quality checks")
print("=" * 72)

if PRECIP_COL in primary.columns:
    precipitation = primary[PRECIP_COL].dropna()

    print("\nDaily precipitation summary (mm/day):")
    if len(precipitation):
        print(precipitation.describe().to_string())
    else:
        print("No non-missing daily precipitation values.")

print("\nPredictor missingness in primary dataset:")
missingness = (
    primary.isna()
    .mean()
    .mul(100)
    .sort_values(ascending=False)
    .rename("missing_percent")
    .reset_index()
    .rename(columns={"index": "column"})
)

print(missingness.head(20).to_string(index=False))


# ================================================================
# 14. EXPORT THE FINAL PREDICTOR COLUMN LIST
# ================================================================

# This is an inventory, not an instruction to use every column in
# model fitting. Exclude IDs, dates, target diagnostics, eligibility
# flags, and coordinates unless a model design explicitly requires them.

non_model_columns = {
    "site_id",
    "local_date",
    "datetime",
    "datetime_local",
    "site_name",
    "pm25",
    "pm25_daily_mean",
    "pm25_valid_hours",
    "pm25_daily_median",
    "pm25_daily_sd",
    "eligible_min12h",
    "eligible_min18h",
    "include_25pct",
    "include_50pct",
    "include_75pct",
    "coverage_pct",
    "devices_reporting",
    "valid_readings",
    "previous_latitude",
    "previous_longitude",
}

candidate_predictors = [
    c for c in primary.columns
    if c not in non_model_columns
]

predictor_inventory = pd.DataFrame({
    "candidate_predictor": candidate_predictors,
    "dtype": [
        str(primary[c].dtype) for c in candidate_predictors
    ],
    "missing_percent_primary": [
        float(primary[c].isna().mean() * 100)
        for c in candidate_predictors
    ],
})

predictor_inventory.to_csv(PREDICTOR_LIST_FILE, index=False)


# ================================================================
# 15. FINAL VALIDATION CHECKS
# ================================================================

print("\n" + "=" * 72)
print("STEP 12 — Final validation")
print("=" * 72)

# Each site/date should be unique in the final daily datasets.
assert_unique_keys(
    daily,
    ["site_id", "local_date"],
    "Full daily dataset"
)

assert_unique_keys(
    primary,
    ["site_id", "local_date"],
    "Primary daily dataset"
)

assert_unique_keys(
    strict,
    ["site_id", "local_date"],
    "Strict daily dataset"
)

assert (primary["pm25_valid_hours"] >= PRIMARY_MIN_HOURS).all()
assert (strict["pm25_valid_hours"] >= STRICT_MIN_HOURS).all()

assert primary["pm25_daily_mean"].notna().all()
assert strict["pm25_daily_mean"].notna().all()

# Check for duplicate column names.
assert daily.columns.is_unique

print("Validation passed.")
print("\nSaved outputs:")
print(f"1. All site-days: {DAILY_ALL_FILE}")
print(f"2. Primary dataset: {DAILY_PRIMARY_FILE}")
print(f"3. Strict dataset: {DAILY_STRICT_FILE}")
print(f"4. Static predictor audit: {STATIC_AUDIT_FILE}")
print(f"5. Summary: {SUMMARY_FILE}")
print(f"6. Predictor inventory: {PREDICTOR_LIST_FILE}")

print("\nAggregation completed.")