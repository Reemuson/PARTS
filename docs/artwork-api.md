# Standalone artwork API v1

PARTS v0.5.0 added package and schematic symbol artwork for pickers and
illustrations. PARTS v0.6.0 adds component artwork for vacuum tubes and
fasteners to the same contract. Existing job and label callers continue to use `src.api`.
The standalone API uses the same catalogues, validation and composers.

## Python entry points

```python
from src.artwork import (
    list_components,
    list_packages,
    list_symbols,
    render_component,
    render_package,
    render_symbol,
)

packages = list_packages()
symbols = list_symbols()

thumbnail = render_package("0603", width=160, height=100)
physical = render_package("0603", scaling="physical")
symbol = render_symbol("transistor.mosfet", configuration={
    "channel": "p", "mode": "enhancement", "gate_count": 2,
})
led = render_package("LED-5MM", configuration={
    "kind": "diode",
    "subtype": "led",
    "part_number": "EXAMPLE-LED",
    "spec": {"wavelength": "470 nm", "lens": "diffused"},
})
components = list_components()
pentode = render_component("vacuum_tube.pentode", width=240, height=136)
screw = render_component("fastener.socket_cap_screw", configuration={
    "kind": "fastener", "subtype": "socket_cap_screw",
    "spec": {"thread": "M5", "length": "16 mm"},
})
```

`list_packages()` and `list_symbols()` return fresh, JSON-compatible arrays
ordered by canonical ID. Store the returned IDs verbatim. Package aliases are
accepted on input and resolve to the canonical ID on output.

| Package discovery field | Meaning |
| --- | --- |
| `id`, `designation`, `aliases` | Canonical ID, printed name and accepted aliases |
| `renderable`, `scaling` | Whether a drawing exists and the supported scaling modes |
| `terminals` | Terminal IDs in catalogue order |
| `configuration` | Null for text-only entries. Otherwise a `parts-job-v1-label` format marker, valid `reference` label, list of geometric `package_fields` in millimetres, and booleans `material`, `finish` and `geometry_required` |

Symbol records have `id`, `family`, `scaling` and a `configuration` object.
Each configurable field has a type and default, with an enum or inclusive
integer minimum and maximum. An empty object means the ID identifies a fixed
drawing. The catalogue defines the complete list of IDs, including separate
IDs for symbol variants such as bidirectional TVS and polarised capacitors.

## Components: vacuum tubes and fasteners

These have no package or symbol catalogue entry. Each is drawn from a label.
`list_components()` returns one record for each vacuum-tube and fastener
subtype, ordered by ID:

| Component discovery field | Meaning |
| --- | --- |
| `id` | `<family>.<subtype>`, such as `vacuum_tube.triode` or `fastener.hex_nut` |
| `family`, `subtype` | The label's `kind` and `subtype` |
| `scaling` | `["fit"]` |
| `configuration` | A `parts-job-v1-label` format marker, a valid `reference` label, and `illustrative`: true when that label holds placeholder data of no real part |

`render_component(id)` draws the reference label: representative artwork, not
that of the part in hand. `render_component(id, configuration=label)` draws one
complete schema-v1 label of the same kind and subtype. The result dictionary
carries `"representative": true` or `false` to tell the two apart. Other
artwork results have no such field.

A vacuum tube is drawn as its schematic symbol, without the base view.
Representative symbols have no pin numbers, as these differ from tube to tube.
For a label of your own, the numbers stand at their leads, or part along the
edge of the symbol where they would touch; where neither works the symbol has
none. A fastener is drawn with every view that its label shows at the default
layout, without the print-scale mark.

The reference of a tube subtype is the first shipped preset of that subtype.
`diode`, `tetrode`, `heptode` and `triode_hexode` have no preset. Their
references are illustrative pinouts on a base named `Example`, with a
placeholder heater supply that the symbol does not show and that is not data of
any tube; `illustrative` is true for these four. Offer them as artwork, not as
label data. Fastener references are M6,
20 mm long where the form has a length.

A tube label is checked against the schema and decoded, not laid out, so its
symbol is drawn whether or not its text fits a label. Some references, like
some presets, do not fit the default `AVERY_L7144` label. A tube label that
names a base from a job's `vacuum_tube` settings is rejected: give the base
definition in the label. Shipped presets need no settings. A fastener label is
planned at the default layout, so one that does not fit it is rejected. Both are
read with compatible, not strict, checks.

## Requests and responses

```text
render_package(package_id, *, configuration=None, scaling="fit",
               width=None, height=None) -> artwork_t
render_symbol(symbol_id, *, configuration=None,
              width=None, height=None) -> artwork_t
render_component(component_id, *, configuration=None,
                 width=None, height=None) -> artwork_t
```

For package reference artwork, omit `configuration`. The reference describes
an illustrative family example. For configured artwork, pass one complete
schema-v1 [label object](../schema/parts-job-v1.schema.json), with the ordinary
`kind`, `subtype`, `spec`, `pinout` and other applicable label fields.
The engine fills in the selected package ID when it is omitted. An explicit
package ID must resolve to the same package. The reference object is a starting
point for editing. Compatibility with other family configurations is checked
by production job validation. The [job API](api.md) supplies job field metadata.

Reference artwork for the MELF and `RES-AXIAL` packages shows a single body.
For an LED, the `lens` values `waterclear`, `water clear`, `water-clear` and
`clear`, in any case, draw a water-clear lens. Other values draw a diffused one.

For symbols, pass a map of advertised selectors. Omitted selectors use their
advertised defaults. Unknown selectors and values are errors. No label or job
object is needed.

`artwork_t.to_dict()` returns a JSON-compatible object with
`artwork_version: 1`, canonical `id`, `kind: "package" | "symbol" | "component"`,
`media_type: "image/svg+xml"`, numeric `width` and `height`,
`unit: "px" | "mm"` and the complete Unicode `svg` document. Encode it as
UTF-8 when writing bytes. Use each SVG as an image resource to give it its own
ID scope. The output has a transparent background, local paint definitions
and bundled fonts when text is present.

Fit mode accepts independent viewport width and height from 1 to 4096 CSS
pixels, defaulting each to 256. Artwork is centred with uniform scaling,
transparent margin and letterboxing where needed. Physical mode is available
for advertised two-terminal SMD package projections. The rendered pad span
matches the catalogue projection in millimetres. Margins and annotations can
increase the viewport dimensions. Omit width and height in physical mode.
Print at actual size to preserve scale. Symbols and other package projections
support fit only.

Equal inputs on the same runtime produce byte-identical UTF-8 SVG. Package
artwork is composed through the existing default label layout before it is
fitted to the requested viewport. Its legibility, caption and marking policies
follow that layout. Separate label text and reference-code rows are omitted.
Fasteners and vacuum tubes have no electronic package or symbol catalogue IDs;
use the component functions. Standalone PDF is outside this contract.

## PNG and browser integration

Use the engine with the normal PARTS checkout runtime and bundled fonts and
schema. The Python calls can run in a Pyodide worker with the existing PARTS
runtime dependencies. Call `to_dict()` and transfer the result as ordinary
JSON or a JavaScript object. The UI can display the SVG as an image or call
the ES module in a modern browser window with Canvas 2D and SVG image decoding.
For a Content Security Policy, allow `data:` in `img-src`.

```javascript
import { artworkToPng } from "./artwork.mjs"; // browser/artwork.mjs from PARTS

const png = await artworkToPng(artworkResult, { width: 320, height: 200 });
// png.type === "image/png"
```

Both PNG dimensions are required integers from 1 to 4096. The transparent
PNG `Blob` has exactly those pixel dimensions. The helper uniformly fits the
SVG viewport inside it. For rasterizing a physical SVG at a chosen density,
convert each millimetre dimension to pixels at that density before rounding.
Use SVG when physical size metadata must travel with the file. PNG pixel
sampling and encoding may differ across browser engines. Native Python
produces SVG, with PNG encoding provided by the browser helper.

## Structured errors

Python raises `artwork_error_t`, a `ValueError` with `to_dict()` fields
`code`, `path`, `message` and `diagnostics`. Nested diagnostics use the
existing job API schema with the submitted label at `labels[0]`.

| Code | Meaning |
| --- | --- |
| `E_ARTWORK_ID` | Missing, malformed or unknown ID |
| `E_ARTWORK_CONFIG` | Invalid package or component label, or symbol selector |
| `E_ARTWORK_UNSUPPORTED` | Text-only package, unsupported scaling, no drawable package for the configured component, or a tube pinout with no symbol |
| `E_ARTWORK_VIEWPORT` | Incompatible or out-of-bounds dimensions |
| `E_ARTWORK_PNG` | Browser image decoding, canvas or encoding failed |

The browser helper rejects with an `Error` and a stable `code` for invalid
artwork, viewport or PNG rendering. Treat human-readable messages as display
text.

## Migration from v0.4.0

Existing calls to `src.api`, `capabilities()`, the CLI and schema-v1 jobs
need no API migration. Repository-relative links or scripts that referred
to shipped fixtures under `config/workshop/` should use `config/fixtures/`.
For a browser bundle, ship the helper alongside the UI if it needs PNG and
preserve the current engine and upstream notices. See [NOTICE](../NOTICE).
