# Nairobi PM2.5 Study — Reproducibility Repository

## 1. Study Overview

This repository contains code and documentation supporting the Nairobi County
PM2.5 study covering July 2025 to September 2026.

The study uses ground-based PM2.5 monitoring data and environmental,
meteorological, spatial, and other predictor variables to support PM2.5
estimation and spatial reconstruction across Nairobi.

This repository is intended for reproducibility and code transparency.
Original datasets and locally generated data products are maintained
outside GitHub.

## 2. Reproducibility Workflow

The repository contains code supporting the following workflows:

1. AirQo PM2.5 data chunk consolidation and integrity validation.
2. Preparation of the daily modeling dataset.
3. Model training using XGBoost.
4. Site-grouped cross-validation.
5. Model evaluation using out-of-fold predictions.
6. Daily PM2.5 prediction across the spatial grid.
7. Spatial aggregation and summary generation.

## 3. AirQo Data Processing Code

AirQo PM2.5 monitoring data were collected and maintained locally.

The reusable consolidation script is:

`src/consolidate_airqo_chunks.py`

The script is designed to:

- Read the original AirQo CSV chunks.
- Validate required columns and column consistency.
- Consolidate the chunks into a master dataset.
- Record the source chunk filename for each record.
- Report record counts and validation information.
- Run in dry-run mode by default.
- Refuse to overwrite an existing output file.

The source data, individual CSV chunks, consolidated master dataset,
and data inventory are not distributed through this repository.

## 4. Modeling Workflow

Model: XGBoost Regression

Target variable:
- `pm25_daily_mean`

Predictors:
- 74 predictors

Model parameters:
- `n_estimators`: 500
- `max_depth`: 5
- `learning_rate`: 0.05
- `subsample`: 0.85
- `colsample_bytree`: 0.85
- `objective`: `reg:squarederror`
- `random_state`: 42

Validation:
- 5-fold site-grouped cross-validation

Reported cross-validation performance:
- RMSE: 7.228
- MAE: 4.900
- R2: 0.364

## 5. Spatial Prediction

Daily spatial predictions were generated for:

- 810 spatial grid cells
- 456 study dates
- 369,360 grid-day records

The spatial prediction workflow includes predictor preparation,
missing-value handling, prediction, and spatial summary generation.

## 6. Repository Structure

- `notebooks/` — reproducibility notebooks
- `src/` — reusable source code, including AirQo chunk consolidation
- `docs/` — supplementary documentation
- `requirements.txt` — recorded Python package versions
- `.gitignore` — files excluded from version control

Datasets, locally generated outputs, and figures are maintained outside
the GitHub repository and are excluded from version control.

## 7. Reproducibility Environment

The Python package versions used in the current environment are documented
in `requirements.txt`.

The main modeling notebook is:

`notebooks/train_model_v3.ipynb`

The repository setup notebook is:

`notebooks/00_repository_setup.ipynb`

## 8. Data and Ethical Considerations

This repository does not distribute the AirQo monitoring dataset or
other study datasets.

Users must obtain data independently and comply with applicable
data-access conditions, terms of use, licensing requirements,
and ethical considerations.

The code repository is intended to document computational procedures,
not to redistribute underlying data.

## 9. Reproducibility Notes

The original project notebooks, source datasets, and existing publication
figures are preserved separately from the reproducibility repository.

Existing figures are not regenerated as part of repository setup.

Results may differ if data sources, package versions, processing
procedures, or model configurations differ from those used in the study.
