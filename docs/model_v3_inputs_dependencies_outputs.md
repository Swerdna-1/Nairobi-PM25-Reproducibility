Model V3 — Inputs, Dependencies & Outputs

1. Purpose

Document the input files, software dependencies, and expected outputs required by the original V3 modelling and spatial prediction workflow.

2. Model Training Inputs

Primary dataset
	daily_primary_min12h.csv
	Target: pm25_daily_mean
	Grouping variable: site_id
	Date variable: local_date
Predictor schema
	model_predictor_schema_v2.json
	Location: daily_modeling_corrected/leakage_safe_reconstruction_v2_no_unverified_season/

	Two predictors are excluded:
		built_up
		nearest_quarry_landuse_km

3. Grid Prediction Inputs

The spatial prediction workflow requires:
	nairobi_grid_static_and_daily_components.csv
	nairobi_weather_grid_daily_v2.csv
	nairobi_osm_grid_predictors_1km.csv
	nairobi_grid_population_worldpop_pixel.csv
	nairobi_grid_reconstructed_four_features.csv
	nairobi_pm25_daily_model_v3.joblib
	model_predictor_schema_v3.json

4. Spatial Geometry Input
	validated_nairobi_grid_1km.gpkg
	Location: Results/Density_Spatial_Reconstruction/

The geometry file is used to join spatial prediction summaries to grid polygons for spatial output and mapping.

5. Software Dependencies

The workflow uses:
	Python
	NumPy
	pandas
	scikit-learn
	XGBoost
	joblib
	GeoPandas
	Matplotlib

The exact installed versions have not yet been documented.

6. Expected Outputs

Model training outputs
	spatial_cv_fold_metrics_v3.csv
	spatial_cv_oof_predictions_v3.csv
	nairobi_pm25_daily_model_v3.joblib
	model_metadata_v3.json
	model_predictor_schema_v3.json
Grid prediction outputs
	nairobi_daily_pm25_grid_predictions_v3.csv
	prediction_qc_v3.json
Spatial summary outputs
	nairobi_pm25_grid_spatial_summary_v3.csv
	Spatial summary GeoPackage
	Mean predicted PM2.5 map (PNG)
	Mean predicted PM2.5 map (PDF)

7. Reproducibility Notes
	The notebook contains duplicated model-training code.
	Some cells use script-relative paths while others use fixed Windows paths.
	Input locations currently depend on the original project directory structure.
	The software environment versions have not yet been locked.
	No workflow execution or reproduction was performed during this documentation task.

8. Status

This document records the identified dependencies and expected outputs of the original V3 workflow. File existence, environment compatibility, and successful reproduction remain to be verified separately.