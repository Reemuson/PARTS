# Workshop metric fastener labels

The five jobs in `config/workshop/` use Avery L7144. Each entry prints one
reusable label. The matrices and purchases record label identities without
asserting quantities on hand.

| Job | Labels | Pages | Unused positions |
| --- | ---: | ---: | ---: |
| `metric_socket_screws_a2.json` | 144 | 3 | 51 |
| `metric_socket_screws_a4.json` | 144 | 3 | 51 |
| `metric_nuts.json` | 60 | 1 | 5 |
| `metric_washers.json` | 45 | 1 | 20 |
| `metric_supplier_identified.json` | 10 | 1 | 55 |
| Combined | 403 | 7 | 52 |

Bare metric thread designations resolve to the registered coarse pitch. The
generic screws and nuts use illustrative geometry, including the regular-pattern
nylon-insert form. No product standards or property classes are assigned to
generic threaded parts. Production validation accepted every included size and
length. Stock conformity and availability remain unverified.

The generic washers identify compatible nominal size and form. Their drawings
use illustrative proportions. The verified ISO washer tables describe specific
product profiles and do not establish dimensions for this generic stock. Also,
the registered ISO 7093-1 large-series table starts at M3, so it supplies no
M2.5 row. The generic large-series M2.5 washer remains represented without
printed dimensions.

The 20 generic zinc-plated steel nuts cover all four forms and five sizes.
The 15 generic zinc-plated steel washers cover all three forms and five sizes.
Both jobs use `zinc_plated` with colour and passivation unspecified.

## Supplier identification

The owner-provided invoice details are recorded per label in job metadata.
Supplier part numbers identify the labels. Where the production schema cannot
encode an invoice claim faithfully, the source wording remains in metadata.

| Invoice | Parts | Configuration treatment |
| --- | --- | --- |
| Fastener Warehouse RYA1133 | SB04PCM030016, SB04PCM040025, SB04PCM050008 | ISO 7380 A2 button head with 2004 head and socket dimensions. |
| Fastener Warehouse RYA1133 | SH04PCM040010, SH04PCM050030 | DIN 912 A2 socket cap with 1983 plain-head reference dimensions. |
| Fastener Warehouse RYA1133 | NN04PCM05 | DIN 985 low-pattern A2 nylon-insert nut with 1987 reference dimensions. |
| Fastener Warehouse RYA1133 | NH04PCM04, NH04PCM05 | DIN 934 regular hex nut with A2-70 and 1987 reference dimensions. |
| Bolt & Nut 1100379540 | 31S580 | A2-70 socket cap with explicit M5 × 0.8 × 80 mm and 22 mm partial thread. The supplier names ISO 4762, so the job uses that identity with the registered default geometry edition (2004). The supplier's edition is unspecified. DIN 912 remains in metadata. |
| Core Electronics 1000718800 | GB-2801-0004-0008 | M4-compatible zinc-plated steel washer with explicit 4 mm ID and 8 mm OD. Thickness, plating colour and passivation are unspecified. See the [supplier product record](https://core-electronics.com.au/2801-series-zinc-plated-steel-washer-4mm-id-x-8mm-od-25-pack.html). |

Hobson lists A2 for the SB04PCM and SH04PCM product families and for the exact
NN04PCM05 stock code. The six labels use that documented group and omit
property class. The schema represents the A2 group, and the invoice's exact
304 designation is retained in metadata for those items and 31S580.
[Hobson stainless fasteners guide](https://content.hobson.com.au/documents/hobson-product-guide.pdf)
· [SH04PCM040010 product record](https://www.hobson.com.au/part/SH04PCM040010)
· [NN04PCM05 product record](https://www.hobson.com.au/part/NN04PCM05).

All eight labels retain the invoice designations. The references above supply
dimensions for drawing. The invoice leaves the editions unspecified.
The screw illustrations use drawing defaults for actual thread coverage.
The DIN 985 collar and ring diameters remain illustrative.
[Dimensional sources and limits](data-validation.md#workshop-supplier-fastener-dimensions).

The imperial assortment and Jaycar HP0649 kit remain pending identification.

## Combined Avery L7144 job

The CLI reads a single schema-v1 job. Combine the five jobs by collecting
their label arrays into a scratch job, then run the same CLI used for the
individual PDFs. This fills consecutive sheet positions across job boundaries.
From the repository root in PowerShell:

```powershell
$workshop_jobs = @(
    'metric_socket_screws_a2'
    'metric_socket_screws_a4'
    'metric_nuts'
    'metric_washers'
    'metric_supplier_identified'
)
$labels = foreach ($name in $workshop_jobs) {
    (Get-Content -Raw "config/workshop/$name.json" | ConvertFrom-Json).labels
}
$sort_keys = @(
    { if ($_.spec.material) { $_.spec.material } else { $_.metadata.supplier_declared_material } }
    { $_.subtype }
    { [decimal](($_.spec.thread + $_.spec.nominal_size) -replace '^M|x.*$', '') }
    { [int]($_.spec.length -replace ' mm$', '') }
    { $_.spec.supplier_part_number }
)
$combined = [ordered]@{
    schema_version = 1
    title = 'Workshop Metric Fasteners'
    layout = 'AVERY_L7144'
    labels = @($labels | Sort-Object -Property $sort_keys)
}
New-Item -ItemType Directory -Force .tmp/scratch | Out-Null
$path = '.tmp/scratch/workshop_metric_fasteners.json'
[IO.File]::WriteAllText((Join-Path (Get-Location) $path), ($combined | ConvertTo-Json -Depth 12))
python main.py $path --output out/labels/workshop_metric_fasteners.pdf --json
```

## Proof review

The rendered proofs were inspected at both screw size extremes for each form
and material, for each nut and washer form, and for all ten supplier items.
No clipping or overflow was observed. The 31S580 label reduced specification
text from 5.40 to 4.66 pt on L7144 and displays the explicit 22 mm span.
The WP-05f.1 proof was checked for each zinc-plated nut and washer form. The
new labels print “Steel · Zinc-plated” and use neutral metallic drawings.
The Core Electronics label prints its bore and outside diameter and omits
thickness. Generic washer labels print compatible size without dimensions.

The dimensional-profile proof was inspected with all eight Fastener Warehouse
designations visible. The three supplier nuts now print their reference wrench
size and fit at 4.66 pt specification text, the same size used for 31S580.
The combined proof still has 403 labels and 52 unused positions.

### Illustration trace against generic geometry

Decode selects the profile and resolves the dimensions. Preflight passes the
resulting screw or nut geometry directly to its composer. PDF replay draws
those primitives at the planned scale. The comparison crops reconstruct the
earlier generic geometry by omitting the standard from dimensional resolution
while keeping the same supplier parts, forms and materials. Both sets render
through production preflight and replay. The crops align the illustrations on
their drawing axes and right-hand datums at equal magnification.

| Supplier part | Visible changes, generic to reference, in mm |
| --- | --- |
| SB04PCM030016 | Head diameter 5.40 → 5.70, socket across flats 1.80 → 2.00 |
| SB04PCM040025 | Head diameter 7.20 → 7.60, socket across flats 2.40 → 2.50 |
| SB04PCM050008 | Head diameter 9.00 → 9.50 |
| SH04PCM040010 | Head diameter 6.00 → 7.00, socket across flats 3.20 → 3.00 |
| SH04PCM050030 | Head diameter 7.50 → 8.50, drawn threaded span 30 → 22 |
| NN04PCM05 | Bearing diameter 7.20 → 6.90, hex body height 3.50 → 3.20, collar height 1.50 → 1.80 |
| NH04PCM04 | Across flats 6.40 → 7.00, height 3.40 → 3.20, bearing diameter 5.76 → 5.80 |
| NH04PCM05 | Height 4.25 → 4.00, bearing diameter 7.20 → 6.80 |

All five resolved screw head heights match the earlier drawing values.
The ISO 7380 socket depths changed from 0.99/1.32/1.65 mm to
1.04/1.30/1.56 mm for M3/M4/M5 and are used in geometry validation.
The exterior side and end views do not depict socket depth. DIN 912 socket
depths are unchanged. Its 22 mm drawn threaded span is based on the catalogue
reference for M5 and does not establish the actual purchased thread length.
The DIN 985 overall height and wrench width match the earlier values.
The collar and ring diameters, head corner rounding and detailed outline
curves continue to use the existing drawing conventions.
The Core Electronics washer is outside this comparison.

Owner visual acceptance and physical print commissioning are pending.
