"""
Nairobi PM2.5 — leakage-safe daily model reconstruction
Run this script in the user's existing Python environment.
It retrains and validates a leakage-safe daily model and saves artifacts.
It does not create the county map until grid-cell predictors are built.
"""
from __future__ import annotations
import json, warnings
from pathlib import Path
from datetime import datetime, timezone
import numpy as np
import pandas as pd
import joblib
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder
from sklearn.model_selection import GroupKFold
from sklearn.cluster import KMeans
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.ensemble import RandomForestRegressor

PROJECT_ROOT = Path(r"C:\Nai_PM2.5_Study")
DATA_PATH = PROJECT_ROOT / "Processed_data" / "model_candidate" / "daily_modeling_corrected" / "daily_primary_min12h.csv"
OUTPUT_DIR = PROJECT_ROOT / "Processed_data" / "model_candidate" / "daily_modeling_corrected" / "leakage_safe_reconstruction"
TARGET = "pm25_daily_mean"
MIN_VALID_HOURS = 12
N_SPATIAL_FOLDS = 5
RANDOM_STATE = 42
FORBIDDEN = {
    TARGET, "pm25_daily_median", "pm25_daily_sd", "pm25_valid_hours",
    "eligible_min12h", "eligible_min18h", "site_id", "local_date",
    "validation_group", "fold", "observed_pm25", "predicted_pm25",
}
COORDS = {"nexus_latitude", "nexus_longitude"}

def metrics(y, p, name):
    return {
        "model": name, "n": int(len(y)),
        "RMSE": float(np.sqrt(mean_squared_error(y, p))),
        "MAE": float(mean_absolute_error(y, p)),
        "R2": float(r2_score(y, p)),
    }

def make_pipeline(num_cols, cat_cols):
    transformers = []
    if num_cols:
        transformers.append(("numeric", Pipeline([
            ("imputer", SimpleImputer(strategy="median"))
        ]), num_cols))
    if cat_cols:
        transformers.append(("categorical", Pipeline([
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore"))
        ]), cat_cols))
    pre = ColumnTransformer(transformers=transformers, remainder="drop")
    try:
        from xgboost import XGBRegressor
        reg = XGBRegressor(
            n_estimators=500, max_depth=5, learning_rate=0.05,
            subsample=0.85, colsample_bytree=0.85, reg_lambda=1.0,
            objective="reg:squarederror", random_state=RANDOM_STATE,
            n_jobs=-1, tree_method="hist"
        )
        name = "XGBoost"
    except ImportError:
        warnings.warn("xgboost is not installed; RandomForest is used as fallback.")
        reg = RandomForestRegressor(
            n_estimators=500, min_samples_leaf=2, max_features=0.8,
            random_state=RANDOM_STATE, n_jobs=-1
        )
        name = "RandomForest_fallback"
    return Pipeline([("preprocessor", pre), ("model", reg)]), name

def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_PATH}\nEdit DATA_PATH at the top of this script.")
    df = pd.read_csv(DATA_PATH, low_memory=False)
    print("Loaded shape:", df.shape)
    required = {TARGET, "site_id", "local_date", "nexus_latitude", "nexus_longitude"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Required columns missing: {sorted(missing)}")

    df["local_date"] = pd.to_datetime(df["local_date"], errors="coerce")
    if df["local_date"].isna().any():
        raise ValueError(f"Invalid dates: {int(df['local_date'].isna().sum())}")
    doy = df["local_date"].dt.dayofyear.astype(float)
    df["season_sin"] = np.sin(2 * np.pi * doy / 365.25)
    df["season_cos"] = np.cos(2 * np.pi * doy / 365.25)
    defaults = {
        "year": df["local_date"].dt.year,
        "month": df["local_date"].dt.month,
        "day_of_year": doy,
        "day_of_week": df["local_date"].dt.dayofweek,
        "annual_sin": df["season_sin"],
        "annual_cos": df["season_cos"],
    }
    for col, values in defaults.items():
        if col not in df.columns:
            df[col] = values

    if "pm25_valid_hours" in df.columns:
        df = df.loc[pd.to_numeric(df["pm25_valid_hours"], errors="coerce") >= MIN_VALID_HOURS].copy()
    df = df.loc[pd.to_numeric(df[TARGET], errors="coerce").notna()].copy()
    if df.empty:
        raise ValueError("No observations remain after eligibility filtering.")

    site_coords = df.groupby("site_id", as_index=False)[["nexus_latitude", "nexus_longitude"]].median().dropna()
    n_groups = min(N_SPATIAL_FOLDS, len(site_coords))
    if n_groups < 2:
        raise ValueError("Need at least two sites with valid coordinates for spatial cross-validation.")
    kmeans = KMeans(n_clusters=n_groups, random_state=RANDOM_STATE, n_init=20)
    site_coords["spatial_group"] = kmeans.fit_predict(site_coords[["nexus_latitude", "nexus_longitude"]])
    group_map = site_coords.set_index("site_id")["spatial_group"]
    df["spatial_group"] = df["site_id"].map(group_map)
    df = df.loc[df["spatial_group"].notna()].copy()
    df["spatial_group"] = df["spatial_group"].astype(int)

    excluded = FORBIDDEN | COORDS | {"spatial_group"}
    features = [c for c in df.columns if c not in excluded and not df[c].isna().all()]
    if not features:
        raise ValueError("No predictors remain after leakage exclusions.")
    categorical = [
        c for c in features if c == "land_cover" or
        pd.api.types.is_object_dtype(df[c]) or
        pd.api.types.is_string_dtype(df[c]) or
        isinstance(df[c].dtype, pd.CategoricalDtype)
    ]
    numeric = [c for c in features if c not in categorical]
    X = df[features].copy().reset_index(drop=True)
    y = pd.to_numeric(df[TARGET], errors="coerce").reset_index(drop=True)
    keep = y.notna()
    X, y = X.loc[keep].reset_index(drop=True), y.loc[keep].astype(float).reset_index(drop=True)
    groups = df.loc[keep, "spatial_group"].astype(int).reset_index(drop=True)
    dates = df.loc[keep, "local_date"].reset_index(drop=True)
    sites = df.loc[keep, "site_id"].reset_index(drop=True)

    print(f"Rows used: {len(X):,}; sites: {sites.nunique()}; spatial groups: {n_groups}")
    print(f"Predictors: {len(features)} ({len(numeric)} numeric, {len(categorical)} categorical)")
    print("Leakage exclusions:", ", ".join(sorted(FORBIDDEN & set(df.columns))))

    oof = np.full(len(X), np.nan)
    fold_rows = []
    cv = GroupKFold(n_splits=n_groups)
    model_name = None
    for fold, (tr, te) in enumerate(cv.split(X, y, groups=groups), start=1):
        model, name = make_pipeline(numeric, categorical)
        model_name = name
        model.fit(X.iloc[tr], y.iloc[tr])
        pred = model.predict(X.iloc[te])
        oof[te] = pred
        row = metrics(y.iloc[te], pred, name)
        row.update({
            "fold": fold, "train_n": len(tr), "test_n": len(te),
            "test_spatial_groups": ";".join(map(str, sorted(groups.iloc[te].unique()))),
            "test_sites": int(sites.iloc[te].nunique()),
        })
        fold_rows.append(row)
        print(f"Fold {fold}/{n_groups}: RMSE={row['RMSE']:.3f}, MAE={row['MAE']:.3f}, R2={row['R2']:.3f}")
    if np.isnan(oof).any():
        raise RuntimeError("Some rows lack out-of-fold predictions.")

    summary = metrics(y, oof, model_name)
    summary.update({
        "n_spatial_groups": int(n_groups), "n_sites": int(sites.nunique()),
        "n_predictors": len(features), "date_start": str(dates.min().date()),
        "date_end": str(dates.max().date()), "target_mean": float(y.mean()),
        "target_sd": float(y.std()),
    })
    oof_df = pd.DataFrame({
        "local_date": dates.astype(str), "site_id": sites, "spatial_group": groups,
        "observed_pm25": y, "predicted_pm25_oof": oof,
        "residual_observed_minus_predicted": y - oof,
    })
    fold_df = pd.DataFrame(fold_rows)
    summary_df = pd.DataFrame([summary])

    final_model, final_name = make_pipeline(numeric, categorical)
    final_model.fit(X, y)
    oof_df.to_csv(OUTPUT_DIR / "spatial_cv_oof_predictions_leakage_safe.csv", index=False)
    fold_df.to_csv(OUTPUT_DIR / "spatial_cv_fold_metrics_leakage_safe.csv", index=False)
    summary_df.to_csv(OUTPUT_DIR / "spatial_cv_summary_leakage_safe.csv", index=False)
    site_coords.to_csv(OUTPUT_DIR / "site_spatial_group_assignments.csv", index=False)
    joblib.dump(final_model, OUTPUT_DIR / "nairobi_pm25_daily_model_leakage_safe.joblib")

    schema = {
        "target": TARGET, "predictors": features,
        "numeric_predictors": numeric, "categorical_predictors": categorical,
        "excluded_predictors": sorted(excluded),
        "note": "Nexus coordinates used for spatial grouping only, not model features."
    }
    (OUTPUT_DIR / "model_predictor_schema.json").write_text(json.dumps(schema, indent=2), encoding="utf-8")
    metadata = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "source_dataset": str(DATA_PATH), "model": final_name,
        "rows_used": int(len(X)), "sites": int(sites.nunique()),
        "date_start": str(dates.min().date()), "date_end": str(dates.max().date()),
        "cross_validation": "GroupKFold over KMeans clusters of site median Nexus coordinates",
        "n_spatial_groups": int(n_groups), "overall_oof_metrics": summary,
        "configuration": "XGBoost: 500 trees, depth 5, learning_rate 0.05; RandomForest fallback if xgboost absent",
        "limitations": [
            "Reconstructed leakage-safe workflow; not guaranteed to reproduce earlier run exactly.",
            "KMeans coordinate groups approximate spatial holdout and are not necessarily contiguous blocks.",
            "County mapping requires constructing matching predictors at grid cells; this script does not fabricate missing grid predictors."
        ]
    }
    (OUTPUT_DIR / "model_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print("\nOVERALL OOF METRICS")
    print(summary_df.to_string(index=False))
    print("\nSaved outputs to:", OUTPUT_DIR)
    for name in [
        "spatial_cv_oof_predictions_leakage_safe.csv",
        "spatial_cv_fold_metrics_leakage_safe.csv",
        "spatial_cv_summary_leakage_safe.csv",
        "site_spatial_group_assignments.csv",
        "nairobi_pm25_daily_model_leakage_safe.joblib",
        "model_predictor_schema.json",
        "model_metadata.json",
    ]:
        print(" -", OUTPUT_DIR / name)
    print("\nNext: create grid-cell predictors that match model_predictor_schema.json before mapping.")

if __name__ == "__main__":
    main()
