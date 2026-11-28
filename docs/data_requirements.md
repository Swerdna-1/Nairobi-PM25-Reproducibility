# Data Requirements and Input Files

## 1. Overview

The Nairobi PM2.5 reproducibility workflow uses preprocessed monitoring,
environmental, meteorological, population, OpenStreetMap (OSM), and
spatial-grid datasets. The input data are prepared before running the
model-training and grid-prediction workflow.

The original source datasets and processed inputs are not bundled in this
repository. Users must obtain or prepare the required input files
independently and place them in the corresponding project directories.

## 2. Model Training Inputs

### Daily monitoring/modeling dataset

- File: `daily_primary_min12h.csv`
- Location: `Processed_data/model_candidate/daily_modeling_corrected/`
- Purpose: Model training and site-grouped cross-validation.
- Target variable: `pm25_daily_mean`
- Grouping variable: `site_id`
- Date variable: `local_date`

### Predictor schema

- File: `model_predictor_schema_v2.json`
- Location: `Processed_data/model_candidate/daily_modeling_corrected/leakage_safe_reconstruction_v2_no_unverified_season/`
- Purpose: Defines the predictor columns used to construct the V3 model input.
- Excluded predictors in V3:
  - `built_up`
  - `nearest_quarry_landuse_km`

## 3. Grid Prediction Inputs

The V3 spatial prediction workflow requires the following files:

| File | Directory | Purpose |
|---|---|---|
| `nairobi_grid_static_and_daily_components.csv` | `Processed_data/GeoAI_grid_feature_components/` | Grid-level static and daily predictor components |
| `nairobi_weather_grid_daily_v2.csv` | `Processed_data/GeoAI_weather_grid/` | Daily grid meteorological predictors |
| `nairobi_osm_grid_predictors_1km.csv` | `Processed_data/GeoAI_OSM_grid_predictors/` | Grid-level OSM predictors |
| `nairobi_grid_population_worldpop_pixel.csv` | `Processed_data/GeoAI_grid_feature_components/` | Grid population information |
| `nairobi_grid_reconstructed_four_features.csv` | `Processed_data/GeoAI_grid_feature_components/` | Reconstructed grid predictor features |

## 4. Spatial Grid Geometry

- File: `validated_nairobi_grid_1km.gpkg`
- Location: `Results/Density_Spatial_Reconstruction/`
- Purpose: Provides the validated 1-km grid geometry used to join spatial prediction summaries.
- Expected grid size: 810 cells.
- Coordinate reference system: EPSG:32737.

## 5. Model Artifacts

Grid prediction requires the trained V3 model and predictor schema produced
by the training workflow:

- `nairobi_pm25_daily_model_v3.joblib`
- `model_predictor_schema_v3.json`

Location:

`Reproducibility/outputs/model_v3/`

## 6. Output Files

The workflow produces:

- Site-grouped cross-validation fold metrics.
- Out-of-fold predictions.
- Trained V3 model.
- Model metadata and predictor schema.
- Daily grid PM2.5 predictions.
- Grid-level temporal and spatial summaries.
- Spatial GeoPackage containing grid geometry and prediction summaries.

## 7. Important Reproducibility Note

This repository contains the code, model artifacts, documentation, and
selected generated outputs. The original input datasets are maintained
outside the repository and are not automatically downloaded by the
notebooks. Paths may need to be adapted to the user's local project
directory before execution.

The exact provenance, download links, licensing conditions, and preparation
steps for each input dataset should be documented as they are finalized.
