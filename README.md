# Nairobi PM2.5 Study — Reproducibility Repository

## 1. Study Overview

This repository contains reproducibility materials for the Nairobi County PM2.5
study covering July 2025 to September 2026.

The study uses ground-based PM2.5 monitoring data and environmental,
meteorological, spatial, and other predictor variables to support PM2.5
estimation and spatial reconstruction across Nairobi.

## 2. Modeling Workflow

The reproducibility workflow includes:

1. Preparation of the daily modeling dataset.
2. Model training using XGBoost.
3. Site-grouped cross-validation.
4. Model evaluation using out-of-fold predictions.
5. Daily PM2.5 prediction across the spatial grid.
6. Spatial aggregation and summary generation.

## 3. Model Configuration

Model: XGBoost Regression

Target variable:
- pm25_daily_mean

Predictors:
- 74 predictors

Model parameters:
- n_estimators: 500
- max_depth: 5
- learning_rate: 0.05
- subsample: 0.85
- colsample_bytree: 0.85
- objective: reg:squarederror
- random_state: 42

Validation:
- 5-fold site-grouped cross-validation

Reported cross-validation performance:
- RMSE: 7.228
- MAE: 4.900
- R2: 0.364

## 4. Spatial Prediction

Daily spatial predictions were generated for:

- 810 spatial grid cells
- 456 study dates
- 369,360 grid-day records

The spatial prediction workflow includes predictor preparation, missing-value
handling, prediction, and spatial summary generation.

## 5. Repository Structure

- notebooks/ — reproducibility notebooks
- src/ — reusable source code
- outputs/ — model and spatial prediction outputs
- figures/ — study figures and graphical outputs
- docs/ — supplementary documentation
- README.md — repository overview
- requirements.txt — recorded Python package versions
- .gitignore — files excluded from version control

## 6. Reproducibility Environment

The Python package versions used in the current environment are documented in
requirements.txt.

The main modeling notebook is:

notebooks/train_model_v3.ipynb

The repository setup notebook is:

notebooks/00_repository_setup.ipynb

## 7. Important Notes

The original project notebooks, source datasets, and existing publication
figures are preserved separately from the reproducibility repository.

Existing figures are not regenerated as part of repository setup.

The reproducibility repository is organized to support transparent documentation,
traceability, and reuse of the modeling workflow.
