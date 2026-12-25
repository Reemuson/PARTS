# PARTS

PARTS creates PDF label sheets for electronic components, vacuum
tubes and mechanical fasteners in a workshop. Labels can show a part identifier, selected technical
data, a schematic symbol and a physical illustration.

![Nine PARTS labels: a transistor, a MOSFET, an LED, a resistor, a diode, a capacitor, two vacuum tubes and a screw](docs/images/labels.png)

## Run

Use Python 3.10 or newer. From the checkout root, create a virtual environment
and render a shipped job. On Windows PowerShell:

```powershell
py -3.13 -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt -c requirements.lock
.venv/Scripts/python.exe main.py config/examples/print_acceptance.json
```

The commands below assume the virtual environment is active. In PowerShell use
`.venv/Scripts/Activate.ps1` or keep the explicit Python path from the example.
On macOS or Linux use `python3 -m venv .venv` and `source .venv/bin/activate`.

Choose the output PDF or machine-readable status when needed:

```powershell
python main.py config/examples/mixed_components.json --output out/labels/mixed.pdf
python main.py --config config/examples/smd_resistors.json --json
```

Default PDFs go under `out/labels/` relative to the working directory.
The CLI also accepts `--quiet`. It validates and plans the whole job before
publishing the PDF. If rendering fails, an existing output file is preserved.

Validation is strict: a value in the wrong unit, a field that does not apply to the
component or an unsuitable package is an error. For a job written for version 0.5.0,
`--compat` reports these as warnings instead. See the [API](docs/api.md).

## Supported labels

| Family | Shipped subtype coverage |
|---|---|
| Resistor | Fixed and adjustable resistors, rheostats, potentiometers and trimmers, including printed SMD markings and resistor code references |
| Diode | Standard, rectifier, fast-recovery, Schottky, signal, zener, TVS, varactor, tunnel, dual (series, common anode, common cathode), LED, and photodiode |
| Transistor | BJT, Darlington, MOSFET, JFET, IGBT, SCR, and TRIAC |
| Capacitor | Standard, ceramic, monolithic, electrolytic, tantalum, film, paper, mica, polymer, supercapacitor, variable, and trimmer |
| Fastener | Metric and Unified inch screws, bolts, set screws, nuts and plain washers |
| Vacuum tube | Diodes, rectifiers, triodes to heptodes and their combinations, tuning and numeric indicators, voltage regulators and references, and thyratrons |

The shipped package catalogue includes axial, MELF, SMD, leaded transistor,
LED, photodiode, and capacitor constructions. Unsupported component families
and unknown package identifiers are rejected explicitly. Integrated-circuit
labels and database integration are not supported yet. PARTS itself has no
graphical interface; Label Designer, a separate web application, runs it in
the browser.

## Job files and paper

Jobs use [schema/parts-job-v1.schema.json](schema/parts-job-v1.schema.json).
`config/examples/` contains user-facing samples. `config/fixtures/` contains
regression jobs. See the [engineering references](docs/data-validation.md)
for sources and validation limits.

Supported sheets are Avery 5260, Avery L7157, Avery L7144, and EJ Range 24.
Set `options.draw_outlines` to `true` to print a rounded outline around every
sticker on each rendered sheet. Generate calibration targets for all four sheet
layouts before commissioning:

```powershell
python -m tools.generate_calibration_sheets --output out/calibration
```

The output contains one PDF per supported layout. Print at 100% / actual size,
turn off automatic scaling, and select the matching paper dimensions. The
commissioning procedure is in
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

The [product specification](docs/SPEC.md) owns job behaviour, the
[mechanical contract](docs/mechanical-fasteners.md) owns fastener behaviour,
the [vacuum-tube contract](docs/vacuum-tubes.md) owns tube behaviour, and the
[architecture](docs/ARCHITECTURE.md) owns implementation boundaries.
The [roadmap](docs/TODO.md) tracks pending work and release acceptance.

## Embedding

Applications can validate, plan and render jobs, individual labels and selected
sheets through a small public API, and query what the engine supports. See the
[job API reference](docs/api.md) and [standalone artwork API](docs/artwork-api.md).

## Development

Install the pinned development environment and run the same checks as CI.

```powershell
python -m pip install -r requirements.lock
python -m tools.run_tests
python -m ruff check .
python -m ruff format --check .
python -m mypy
git diff --check
```

See [development](docs/development.md) for dependency provenance, concurrent
test workspaces, output locations and historical reproduction. See
[visual design](docs/visual-design.md) for the approved appearance.

## License

PARTS v0.6.1 is source-available under the
[PolyForm Shield License 1.0.0](LICENSE). Alternative commercial licensing is
available by separate written agreement with the PARTS copyright holder.
See [NOTICE](NOTICE) for historical MIT grants, upstream notices and distribution
requirements.

### Generated output and branding

To the extent the PARTS copyright holder controls the applicable rights, you
may use, reproduce, adapt and publish labels and individual illustrations
generated with PARTS for ordinary personal, educational and commercial
purposes, including selling generated labels in digital and physical form
and incorporating individual illustrations into other works.

Commercial distribution or licensing of protected bulk collections of
generated artwork as standalone asset libraries requires separate written
permission to the extent the PARTS copyright holder has the legal right to
require it. This reservation leaves intact rights already available under
law, earlier licences and other permissions. User-supplied content, embedded
fonts and other third-party material remain subject to their applicable rights
and terms.

You may use the PARTS and Ryan Dynamics Tools names in text for truthful
identification or attribution, for example “Generated with PARTS.” All other
branding rights are reserved to the extent permitted by law. Use of the logos
or other branding, or any use that implies affiliation, sponsorship or
endorsement, requires separate written permission where legally required.
