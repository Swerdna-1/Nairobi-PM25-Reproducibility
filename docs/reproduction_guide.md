# Reproduction Guide

## 1. Project Overview

This repository contains code and documentation supporting the Nairobi PM2.5 study.

## 2. Requirements

- Python
- Jupyter Notebook
- Git
- Required datasets listed in docs/data_requirements.md

## 3. Setup

Clone or download the repository.
Install packages using: pip install -r requirements.txt
Launch Jupyter Notebook from the project directory.

## 4. Data Preparation

Obtain and prepare the input datasets listed in docs/data_requirements.md.
The original datasets are not bundled with this repository.

## 5. Model Reproduction

Use the documented training dataset, predictor schema, model configuration,
and validation procedures to reproduce the model.

## 6. Spatial Prediction

Use the prepared predictor datasets and Nairobi grid geometry to reproduce
spatial PM2.5 predictions and summaries.

## 7. Outputs

- Model evaluation metrics
- Validation predictions
- Daily grid-level PM2.5 predictions
- Spatial summaries
- Geographic output files
- Figures

## 8. Reproducibility Notes

Results may differ if data sources, package versions, processing procedures,
or model configurations differ from the original study.
Document any changes made during reproduction.