Nairobi PM2.5 Reproducibility Project Structure

Purpose
This document describes the organization of the reproducibility repository and the role of each major directory.

Directory Organization

- data/ — Data files used in the study, organized by source and processing stage.
- scripts/ — Standalone Python scripts for data acquisition, processing, quality control, and modelling.
- notebooks/ — Jupyter notebooks used for analysis and modelling workflows.
- notebooks/archive/` — Archived notebooks retained for reference but not considered active workflows.
- docs/ — Documentation describing methods, workflows, inputs, outputs, and reproducibility decisions.
- environment/` — Software dependency documentation and environment records.

Reproducibility Principles

1. Preserve original source data where possible.
2. Separate data acquisition, processing, analysis, and modelling.
3. Retain historical scripts and notebooks for traceability.
4. Document workflow changes and alternative modelling approaches.
5. Do not overwrite outputs from distinct modelling workflows.
6. Record software dependencies and versions.
7. Clearly distinguish verified procedures from reconstructed workflows.

Status
The repository structure is established. Workflow verification and final reproducibility auditing remain ongoing.
