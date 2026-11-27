# Job configurations

| Directory | Contents | Changes |
|---|---|---|
| `workshop/` | The jobs actually printed for the workshop stock. | Edit freely as stock changes. |
| `examples/` | User-facing examples that demonstrate features (for example SMD resistor markings, mixed component kinds). | Keep small and illustrative. |
| `../tests/fixtures/jobs/` | Frozen copies used by automated tests that depend on exact labels and indexes. | Change only together with the tests. |

Every job in `workshop/` and `examples/` must validate and render through the
v0.2 route (`tests/test_render_v02_tool.py`).
