# Reproduction Guide

## 1. Project Overview

This repository contains code and documentation supporting the Nairobi PM2.5 study.

The repository is intended to support computational reproducibility and
transparent documentation of the analytical workflow. Study datasets and
locally generated data products are maintained outside GitHub.

## 2. Requirements

- Python
- Jupyter Notebook
- Git
- Required Python packages listed in `requirements.txt`
- Input datasets listed in `docs/data_requirements.md`

## 3. Setup

1. Clone or download the repository.
2. Install the required packages:

   `pip install -r requirements.txt`

3. Launch Jupyter Notebook from the project directory.

## 4. Data Preparation

Original source datasets are not bundled with this repository.

Users must independently obtain and prepare the input datasets described
in `docs/data_requirements.md`, subject to applicable data access,
licensing, and usage conditions.

Data files are not automatically downloaded by the modeling notebooks.

## 5. AirQo PM2.5 Chunk Consolidation

The reusable AirQo consolidation script is located at:

`src/consolidate_airqo_chunks.py`

The script consolidates existing local CSV chunks into a master dataset.

### Script safeguards and validation

- Validates the presence of required AirQo columns.
- Checks column consistency across chunks.
- Records source chunk filenames in the consolidated dataset.
- Reports chunk and record counts.
- Runs in dry-run mode by default.
- Does not write output unless the `--write` flag is supplied.
- Refuses to overwrite an existing output file.

### Dry-run example

Run the script without the `--write` flag to validate the source chunks
without creating the output file:

`python src/consolidate_airqo_chunks.py --input-dir PATH_TO_CHUNKS --output PATH_TO_MASTER.csv`

### Write example

After reviewing the dry-run results, explicitly add `--write` to create
the consolidated output:

`python src/consolidate_airqo_chunks.py --input-dir PATH_TO_CHUNKS --output PATH_TO_MASTER.csv --write`

The input datasets, chunk files, consolidated master dataset, and data
inventories are maintained locally and are not distributed through GitHub.

## 6. Model Reproduction

Use the documented training dataset, predictor schema, model configuration,
and validation procedures to reproduce the model.

The main modeling notebook is:

`notebooks/train_model_v3.ipynb`

## 7. Spatial Prediction

Use the prepared predictor datasets and Nairobi grid geometry to reproduce
spatial PM2.5 predictions and summaries.

## 8. Outputs

The workflow may produce:

- Model evaluation metrics
- Validation predictions
- Daily grid-level PM2.5 predictions
- Spatial summaries
- Geographic output files
- Figures

Generated outputs are maintained locally and excluded from GitHub.

## 9. Reproducibility Notes

Results may differ if data sources, package versions, processing procedures,
or model configurations differ from the original study.

Document any changes made during reproduction. Ensure that data sources,
preprocessing steps, and model configurations are recorded where available.
