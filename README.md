# PARTS

PARTS creates PDF label sheets for electronic components in a workshop. A label
can include a part identifier, selected electrical ratings, a schematic symbol,
and a package illustration.

## Run

Install the Python dependencies and render a shipped job:

```powershell
python -m pip install -r requirements.txt
python main.py config/workshop/diodes.json
```

Choose the output PDF or machine-readable status when needed:

```powershell
python main.py config/examples/mixed_components.json --output out/mixed.pdf
python main.py --config config/workshop/resistors_e12.json --json
```

The CLI also accepts `--quiet`. It validates and plans the whole job before
publishing the PDF. If rendering fails, an existing output file is preserved.

## Supported labels

| Family | Shipped subtype coverage |
|---|---|
| Resistor | Fixed resistors, including printed SMD markings and resistor code references |
| Diode | Rectifier, fast-recovery, Schottky, signal, zener, TVS, varactor, dual-series, LED, and photodiode |
| Transistor | BJT, Darlington, MOSFET, JFET, IGBT, SCR, and TRIAC |
| Capacitor | Ceramic, monolithic, electrolytic, tantalum, film, polymer, and supercapacitor |

The shipped package catalogue includes axial, MELF, SMD, leaded transistor,
LED, photodiode, and capacitor constructions. Unsupported component families
and unknown package identifiers are rejected explicitly. Integrated-circuit
labels, fasteners, a GUI, and database integration are not supported yet.

## Job files and paper

Jobs use [schema/parts-job-v1.schema.json](schema/parts-job-v1.schema.json).
`config/workshop/` records owner-reported stock; it is not a verified bill of
materials. `config/examples/` contains illustrative samples and does not claim
to represent held inventory. Source notes and unresolved identity questions
are in [docs/data-validation.md](docs/data-validation.md).

Supported sheets are Avery 5260, Avery L7157, Avery L7144, and EJ Range 24.
Set `options.draw_outlines` to `true` to print a rounded outline around every
sticker on each rendered sheet. Generate calibration targets for all four sheet
layouts before commissioning:

```powershell
python -m tools.generate_calibration_sheets --output out/calibration
```

The output contains one PDF per supported layout. Print at 100% / actual size,
turn off automatic scaling, and select the matching paper dimensions. The
commissioning procedure and record template are in
[docs/commissioning.md](docs/commissioning.md). A representative sample label
job is [print_acceptance.json](config/examples/print_acceptance.json); it is not
an inventory list.

## Renderer architecture

The production CLI decodes typed jobs, resolves family and package handlers,
builds an immutable plan, and replays that plan to PDF. Review galleries use the
same planner and replay path:

```powershell
python -m tools.generate_review_galleries
```

See [docs/SPEC.md](docs/SPEC.md), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md),
and [docs/TODO.md](docs/TODO.md) for behaviour, implementation boundaries, and
the remaining roadmap.

## License

MIT. See [LICENSE](LICENSE).
