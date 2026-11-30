# Job configurations

| Directory | Contents | Changes |
|---|---|---|
| `workshop/` | Workshop print jobs and reusable label libraries. | Edit as workshop needs change. |
| `examples/` | User-facing examples that demonstrate features (for example SMD resistor markings, mixed component kinds). | Keep small and illustrative. |
| `../tests/fixtures/jobs/` | Frozen copies used by automated tests that depend on exact labels and indexes. | Change only together with the tests. |

Every job in `workshop/` and `examples/` must validate and render through the
production CLI (`tests/test_production_cli.py`). The
[metric fastener library](../docs/workshop-fasteners.md) records provenance,
coverage gaps and the combined print workflow.
