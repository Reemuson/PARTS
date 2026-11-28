# WP-04a Regression Coverage Audit

WP-03 removed the legacy renderer and its tests. This audit records the unique
behavior checked by those tests and its current production-route coverage.

| Removed test area | Current evidence |
|---|---|
| Legacy schema/component construction | Typed schema validation, semantic validation, package decoding, and immutable models are covered by `tests/test_schema_models.py`, `tests/test_schema_validation.py`, `tests/test_schema_semantics.py`, and `tests/test_package_catalogue.py`. Shipped jobs are decoded in `tests/test_job_configs.py`. |
| Legacy paper geometry and label creation | Layout, pagination, primitive bounds, clipping, and `draw_outlines` are covered by `tests/test_preflight.py`, `tests/test_label_planning_acceptance.py`, `tests/test_plan_geometry.py`, and `tests/test_production_cli.py`. |
| Legacy component rendering callbacks | Registered family presentation, package composer geometry, symbol composers, and electrical output are covered by `tests/test_family_registry.py`, `tests/test_package_composers.py`, `tests/test_symbols.py`, and `tests/test_core_electrical_acceptance.py`. |
| Legacy CLI invocation and output behavior | `tests/test_cli_contract.py`, `tests/test_cli_smoke.py`, and `tests/test_production_cli.py` exercise typed `main.py`, shipped jobs, error handling, and atomic output preservation. |
| Legacy PDF smoke fixtures | `tests/test_production_cli.py` renders shipped jobs and `tests/test_review_galleries.py` renders gallery outputs through immutable plans and replay. The deleted baseline-PDF test only checked nonempty files and A4 media boxes; `tests/test_calibration_sheets.py` now checks generated PDF media boxes against the supported layout dimensions. |
| Legacy raster-baseline images | The deleted raster assets were not read by any test; their README describes them as visual references. Human review remains necessary because the rasterizer/font environment is not locked for snapshots. |
| Inventory summary reports | `tests/test_inventory.py` checked exact old catalogue counts, callable drawer registries, ordering, and qualifier placement. Current equivalents check typed catalogue invariants and alias targets in `tests/test_package_catalogue.py`, handler registration in `tests/test_family_registry.py`, and package variants during typed resolution. The old counts described a superseded registry shape, not production behavior. |
| Data migration helpers | `tests/test_data_migration.py` checked schema-v1 decoding, null-slot preservation, deterministic decoding, and rejection of a legacy root. Current `tests/test_job_configs.py`, `tests/test_schema_validation.py`, and `tests/test_schema_semantics.py` retain those contracts. |

The audit found two useful behavior contracts that needed explicit typed-route
coverage. First, the BJT presenter must retain both continuous collector current
(`I_C`) and peak collector current (`I_CM`) in the documented rating order. The
production presenter and dense-label title-size floor are now covered in
`tests/test_production_presentation_contract.py`. Second, typed electrical
quantity decoding now has tests for additional unit categories used by shipped
transistor data. This preserves declared schema support without relying on
legacy string storage.

The test suite does not rely on raster snapshots because the rasterizer and
font environment are not locked. Changed illustrations still require visual
review; this WP adds rendered calibration and representative-job PDFs for
inspection but does not claim physical printer acceptance.
