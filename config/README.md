# Job configurations

- `examples/` contains user-facing jobs demonstrating supported electrical
  components, vacuum tubes, fasteners, layouts and print acceptance.
- `fixtures/` contains representative jobs for CLI, API and plan regression
  coverage. Supplier identifiers in the declaration fixture are synthetic.
- `../tests/fixtures/jobs/` contains test inputs with fixed labels and indexes.

The CLI smoke tests validate and render the examples and regression fixtures
on all four sheet layouts. Every shipped job is valid in strict mode without
warnings about its data; `--compat` accepts older jobs that are not. See the [schema](../schema/parts-job-v1.schema.json)
and the [specification](../docs/SPEC.md) for job fields.
