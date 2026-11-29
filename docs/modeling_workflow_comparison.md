Modelling Workflow Comparison

Purpose

This document records the two modelling workflows preserved in the Nairobi PM2.5 reproducibility repository. They have different purposes and validation designs and must not be treated as interchangeable.

Workflow A — Original V3 Modelling Workflow

File: notebooks/train_model_v3.ipynb

This notebook contains the original V3 modelling and spatial prediction workflow. It loads the predictor schema and daily modelling dataset, selects predictors, preprocesses numerical and categorical variables, trains XGBoost, performs 5-fold site-grouped cross-validation, fits a final model, generates grid-cell daily predictions, aggregates spatial summaries, joins results to grid geometries, and exports spatial data and maps.

Validation: 5-fold GroupKFold grouped by site_id.

Main outputs: CV fold metrics, OOF predictions, trained model, model metadata and predictor schema, daily grid predictions, prediction QC, spatial summary CSV and GeoPackage, and mean PM2.5 map exports in PNG and PDF.

Workflow B — Leakage-Safe Reconstruction

File: scripts/modeling/nairobi_pm25_leakage_safe_reconstruction.py

This script implements an alternative leakage-safe modelling and validation workflow. It loads the daily dataset, prepares date features where absent, filters eligible observations, derives spatial groups using KMeans clustering of site coordinates, excludes target-related, site/date, coordinate and validation fields from predictors, performs grouped validation, generates out-of-fold predictions and metrics, fits a final model, and saves model artifacts and metadata.

Validation: GroupKFold using spatial groups derived from KMeans clustering of site median Nexus coordinates. These clusters approximate spatial holdout regions but are not necessarily geographically contiguous.

Main outputs: OOF predictions, fold metrics, summary metrics, site spatial-group assignments, trained model, predictor schema and model metadata.

Key Differences

Purpose: Original V3 is the original modelling and spatial prediction workflow; the reconstruction is an alternative leakage-safe workflow.

Validation grouping: V3 uses site-based groups; reconstruction uses coordinate-derived spatial clusters.

Grouping variable: V3 uses site_id; reconstruction uses KMeans-derived spatial_group.

Grid prediction: Included in V3; not included in reconstruction.

Spatial summaries and mapping: Included in V3; not included in reconstruction.

Leakage exclusions: Schema-based in V3; explicit exclusions in reconstruction.

Predictor selection: Schema-driven in V3; dynamically derived in reconstruction.

Outputs: V3 produces model, validation, grid predictions and maps. Reconstruction produces model, validation, schema and metadata artifacts.

Repository Preservation Decision

Both workflows are retained. The original V3 notebook is preserved as the record of the original modelling and spatial prediction workflow. The leakage-safe reconstruction script is preserved separately as an alternative modelling and validation workflow. Neither should overwrite the other, and results must be labelled according to the workflow that produced them.

Reproducibility Status

This document records the existing modelling assets and their differences. It does not establish that either workflow has been successfully reproduced in the current environment. Reproduction remains a separate task requiring the appropriate inputs, environment and execution of the relevant workflow. No modelling or validation was performed during this documentation step.