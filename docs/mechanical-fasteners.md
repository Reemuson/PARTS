# Mechanical fasteners

PARTS mechanical illustrations are intended for identification and reference.
Selecting a standard records the job's identification and selects a registered
profile. Geometric validation of overrides does not establish
manufacturing-standard conformity. Manufacturing inspection and certification
require separate evidence.
A preferred length, reference value or nominal dimension does not by itself
establish a mandatory limit. Unverified requirements remain evidence gaps.
Illustrative geometry is never a factual specification.

The [job schema](../schema/parts-job-v1.schema.json) defines the accepted JSON
shape. This document owns fastener behaviour. The [visual design](visual-design.md#10-mechanical-fastener-labels)
owns appearance, the [architecture](ARCHITECTURE.md) owns dependency boundaries,
and [data validation](data-validation.md) records dimensional evidence and its
limits.

## Forms and configuration

A mechanical label uses `kind: "fastener"`, one `subtype`, and a `spec` object.
All 19 forms can be used without a product standard, subject to the applicable
thread or nominal-size catalogue and geometry checks.

| Family | Subtypes | Required identity and size |
| --- | --- | --- |
| Headed screws and bolts | `socket_cap_screw`, `button_head_screw`, `flanged_button_head_screw`, `countersunk_screw`, `hex_bolt`, `hex_screw` | `thread`, `length` |
| Set screws | `flat_point_set_screw`, `cone_point_set_screw`, `dog_point_set_screw`, `cup_point_set_screw` | `thread`, `length` |
| Nuts | `hex_nut`, `high_hex_nut`, `thin_hex_nut`, `nylon_insert_lock_nut`, `thin_nylon_insert_lock_nut` | `thread` |
| Plain washers | `plain_washer`, `chamfered_plain_washer`, `small_series_plain_washer`, `large_series_plain_washer` | `nominal_size` of a compatible fastener |

Optional fields in `spec` include `standard`, `material`, `finish`,
`manufacturer`, `supplier`, `supplier_part_number`, and `dimensions`.
Use the label's common `part_number` for the manufacturer part number.
Screws and bolts can supply `thread_coverage` (`full`, `partial` or
`unspecified`) and a complete `thread_length` at the top level of `spec`.
Use `property_class` for applicable metric threaded parts, `grade` for
applicable Unified threaded parts, or `hardness_class` for washers.
Fields that do not apply to the selected form are rejected. Electrical
package, pinout and symbol configuration is unavailable for fasteners.
Head, drive and point selection follow the form and registered profile.

For example, this label object selects the default registered ISO 4762
edition and leaves coverage unspecified:

```json
{
  "kind": "fastener",
  "subtype": "socket_cap_screw",
  "spec": {
    "thread": "M4",
    "length": "12 mm",
    "standard": {"id": "ISO 4762"},
    "property_class": "12.9",
    "material": "alloy_steel",
    "finish": "black_oxide"
  }
}
```

Complete jobs include the [ISO 4762 examples](../config/examples/fasteners_iso4762.json),
[generic inch hardware](../config/examples/fasteners_imperial.json), and
[styled ASME washers](../config/examples/fasteners_asme_washers.json).
See the [quantity contract](config-quantities.md#inch-fastener-quantities)
for exact conversion and accepted metric and inch length syntax.

## Nominal sizes and threads

Metric sizes are M2, M2.5, M3, M4, M5, M6, M8, M10 and M12. A bare
designation such as `M4` selects the ISO 261 coarse pitch. Specify a
registered fine pitch as in `M4x0.5`. The registered ISO and Australian
product profiles are coarse only.

Unified designations include an explicit TPI and series, as in `#6-32 UNC`
or `1/4-28 UNF`. The nominal-size catalogue includes #0 through #6, #8, #10,
#12, and 1/4, 5/16, 3/8, 7/16 and 1/2 in. The size, TPI and series must be
a registered combination (#0 is UNF 80 only). Fractional sizes must be
reduced. A decimal size must equal a tabulated basic major diameter exactly.
Unified external classes are 1A, 2A and 3A; internal classes are 1B, 2B and
3B. UNRC and UNRF specify an external rounded-root form in the corresponding
series. Nuts accept internal UN forms.

A nominal identity carries the family, designation and exact basic major
diameter. A washer uses this identity independently of its bore. Thread
identity adds exact pitch, series, form and optional class. Unified pitch is
stored exactly as 25.4/TPI mm. The supplied designation and the effective
thread used for geometry are separate. Registered ASME profiles may supply
or enforce form and class. B18.3 headed socket screws resolve to UNRC/UNRF
3A, and B18.3 set screws to UNC/UNF 3A. B18.2.2 defaults to 2B and accepts an
explicit internal class; B18.16.6 requires 2B.

Thread drawings use reference geometry. ISO metric uses separate internal
basic and external design-profile minor diameters (D − 1.082532 P and
d − 1.226869 P). Unified UN uses the basic value for both roles
(1.08253175 P reduction). Effective UNR uses the B1.1-2003 (R2008)
external design value (1.19078493 P reduction). Class does not generate
toleranced dimensions.

## Properties, materials and finish

| Form | Classification |
| --- | --- |
| Metric headed fastener | ISO 898-1 tensile class such as `8.8`, or ISO 3506-1 stainless class such as `A2-70` |
| Metric set screw | ISO 898-5 or ISO 3506-3 hardness class, for example `45H` or `A2-21H` |
| Metric nut | ISO 898-2 or ISO 3506-2 class appropriate to regular/high or thin form, for example `8`, `A2-70`, `04` or `A2-035` |
| Inch hex bolt or cap screw | `SAE J429 Grade 2`, `SAE J429 Grade 5` or `SAE J429 Grade 8` |
| Inch nuts | SAE J995 Grades 2, 5 and 8 for eligible steel nut forms and styles; `ASME B18.16.6 Grade N2`, `ASME B18.16.6 Grade N5` or `ASME B18.16.6 Grade N8` for registered carbon-steel locknuts |
| Washer | `200 HV` or `300 HV` where applicable |

The schema lists accepted tokens. Decode checks the classification system,
applicable form and material, and any registered product-profile restrictions.
SAE J429 and J995 grades start at 1/4 in and extend to 1 1/2 in under their
registered rules, independently of PARTS catalogue coverage. The J429 Grade 2
rule limits parts through 3/4 in to 6 in nominal length. Machine screw nuts
have no registered grade. Inch socket screws have no registered grade.
ISO and inch classifications are separate systems.

Material and finish are independent. Materials are `steel`, `alloy_steel`,
`stainless_a2`, `stainless_a4`, `brass` and `nylon`. Finishes are
`plain`, `black_oxide`, `zinc_plated`, `zinc_clear` and `zinc_yellow`.
Use `zinc_plated` for documented zinc plating with unspecified colour or
passivation. It prints “Zinc-plated” and uses a neutral metallic illustration.
Use the specific zinc finishes when supported by the stock identification.
A classification may infer a supported broad material where the mapping is
unambiguous.
The decoded specification records the inference. Exact alloy and finish are
never inferred. Generic 200 HV applies to steel, alloy steel, A2 and A4;
300 HV applies to steel and alloy steel. Selected ISO washer profiles apply
their own registered material tables in addition. ASME plain washer profiles
do not admit these ISO hardness classes.

## Product standards and catalogue

Generic components use the geometry defaults for their form. An explicitly
declared product standard selects representative dimensions and applicable
rules. Explicit component dimensions take precedence when they satisfy the
geometry and applicable profile checks. PARTS does not infer a product
standard or assign a separate reference standard to a generic component.

Set `standard.id` to an exact supported identifier. For registered dimensional
profiles, optionally specify a year string in `standard.edition`. Omission uses
the explicit default below. Unsupported editions and identifier spellings are
rejected. There are no free-form aliases. An evidenced Australian adoption is
a separate standard identity that shares a geometry profile with the source
ISO edition. The job retains the selected identity and edition.

Four supplier designations have targeted dimensional profiles. They require
a metric thread and the corresponding form below. For an unversioned
designation, the default edition is the drawing reference. If the size or
pitch is outside the registered profile, the label retains the designation
with generic geometry. An explicit edition requires a covered row. These
profiles do not establish stock conformity or inherit successor property rules.

| Supplier designation | Form | Drawing reference coverage |
| --- | --- | --- |
| ISO 7380 | Button head socket screw | 2004, coarse M3–M5 |
| DIN 912 | Socket head cap screw | 1983-12, coarse M4 and M5, plain head |
| DIN 985 | Thin nylon-insert locknut | 1987-05, coarse M5 |
| DIN 934 | Regular hex nut | 1987-10, coarse M4 and M5 |

See [supplier dimensional evidence](data-validation.md#supplier-dimensions).

| Form | Registered identities and default editions |
| --- | --- |
| Socket cap | ISO 4762:2004 and identical adoption AS 1420:2008 |
| Button, flanged button, countersunk | ISO 7380-1:2022, ISO 7380-2:2022, ISO 10642:2004, respectively |
| Hex bolt, hex screw | ISO 4014:2011 and AS 1110.1:2015; ISO 4017:2014 and AS 1110.2:2015, respectively |
| Flat, cone, dog, cup set screw | ISO 4026, ISO 4027, ISO 4028, ISO 4029, all 2003 |
| Regular, high, thin, nylon insert and thin nylon insert hex nut | ISO 4032, ISO 4033, ISO 4035, ISO 7040, ISO 10511, all 2012; AS 1112.1:2015 adopts ISO 4032:2012 |
| Plain, chamfered, small-series, large-series washer | ISO 7089, ISO 7090, ISO 7092, ISO 7093-1, all 2000 |
| Inch socket cap, button, flat countersunk, and four set screw forms | ASME B18.3:2012 |
| Inch hex bolt and hex cap screw | ASME B18.2.1:2010 |
| Inch hex, heavy hex, jam and machine screw nuts | ASME B18.2.2:2015 |
| Inch nylon insert locknuts | ASME B18.16.6:2017 |
| Inch plain washers | ASME B18.21.1:2009 |

Set `standard.style` where multiple profiles match the selected form.
B18.2.2 uses `hex`, `heavy_hex`, `hex_jam` and `machine_screw_hex`.
B18.16.6 uses `NE`, `NU`, `NM` for regular and `NTE`, `NTU`,
`NTM` for thin locknuts. B18.21.1 uses `type_a`, `type_a_narrow`,
`type_a_wide`, `type_b_narrow`, `type_b_regular` and `type_b_wide`.
Each profile covers only its registered sizes. The
[validation records](data-validation.md) give table coverage and sources.

The catalogue contains 48 distinct geometry profiles and 338 dimensional rows.
Product standard records associate identities and evidenced equivalences with
profiles, and identical adoptions share their source profile.
A profile binds one form, the applicable thread family, series and rules,
and a map from typed nominal size to typed headed screw, set screw, nut or
washer rows. Each catalogue dimension retains its meaning (nominal, basic,
minimum, maximum or reference) and source. For example, screw `b` is a reference
thread length, nut `s` is wrench width across flats, and washer `d1`, `d2`
and `h` refer to bore, outside diameter and thickness. Table limits retain
their meaning when used to seed a drawing.

## Geometry resolution and invariants

Decode resolves geometry once into an immutable screw, nut or washer record.
The resolver checks standard identity, form, thread/size applicability and
the registered row. Applicable explicit overrides take precedence within
the final geometry envelope and any applicable profile rules. Standard-derived
values retain meaning and source; calculated values retain their basis and input
sources. Calculations seeded by illustrative values remain illustrative.
Missing drawing dimensions may use proportions or a drawing default.
The owner preference is to use primary tables when available and corroborated
technical sources otherwise, with limitations recorded beside the evidence.

`dimensions` admits form-specific subsets of head diameter and height, socket
size and depth, flange diameter and thickness, across-flats width, point
diameter and length, nut and insert heights, and washer bore, outside diameter
and thickness. All supplied dimensions must be positive and finite. Washer
bore, outside diameter and thickness, and nut across-flats width and overall
height, can be overridden within the geometry checks below. Other applicable
profile rules still apply, including minimum hex-body height below an insert
collar and the recorded limits on screw dimensions. Generic hardware can omit
the standard.

- Headed screws have positive head height and a head wider than the thread
  major diameter. A flange exceeds the head diameter and is thinner than
  the head. The hex socket corner span and depth fit strictly inside the
  head or headless body. Point diameter remains below major diameter and
  point extent fits inside the shank.
- Conventional headed fastener length is under-head; countersunk length is
  overall and must leave positive shank after subtracting head height.
  Headless length is measured over the whole screw. Complete thread span
  must fit the available shank and agree with applicable coverage rules.
  Explicit coverage or span takes precedence over illustration defaults,
  subject to applicable complete-thread limits. ISO 4762:2004 and AS 1420-2008
  depict the preferred short lengths threaded to the head. ISO 4014:2011 and
  AS 1110.1:2015 use the applicable reference b to seed the thread span.
  Runout is distinct from the supplied complete thread span.
- A nut’s minor diameter is below its major diameter, which is below the
  wrench width. The bearing diameter lies above the minor diameter and at
  or below the wrench width. Height is positive; the insert is shorter
  than the nut and its ring and collar fit between the major diameter and
  wrench width.
- Washer bore must be at least the nominal fastener diameter and smaller
  than the outside diameter. Thickness is positive and below the outside
  diameter. A chamfer must fit inside the resolved washer body.

Where fitting is supported, illustrative dimensions can yield to preserve
valid geometry. Contradictory explicit or applicable standard constraints
produce validation errors. See the [evidence record](data-validation.md)
for which limits and thread rules are corroborated.

## Illustration and label presentation

Text is stacked above the full-width illustration. Avery L7144 governs the
compact layout. Three specification lines are a design target; the existing
text-fit and legibility rules govern actual content. The standard profile
supplies parameters to shared head, socket, shank, point, nut and washer
composers. Colour reinforces the declared material and finish.

A screw or bolt uses a horizontal side profile at the shared right-hand tip
datum. Nuts and washers use a face view first. A secondary end, side or edge
view appears only when it fits without reducing the primary view's scale.
Nominal scale is 50% of actual size on every layout. The composition scales
uniformly down in five-percentage-point steps, with a percentage mark when
reduced. The minimum is 10%; a primary view that cannot fit fails preflight.
Drawing detail simplifies with size. The ISO 4026–4029:2003 profiles select
engagement and point defaults from the same nominal-length case. ISO 7040:2012
uses the minimum hex-body height and maximum overall height to seed the
illustrated collar. See the
[mechanical visual design](visual-design.md#10-mechanical-fastener-labels) and
[WP-05j evidence record](data-validation.md#mechanical-fasteners).

Title precedence is manufacturer part number, supplier part number, then
intrinsic identity. Intrinsic identity is thread and length for screws,
thread for nuts, and compatible nominal size for washers. If a part number
occupies the title, intrinsic identity leads the specification block. The
designation row combines the selected standard identifier, when present,
with the form or profile's product name. Edition years are retained in data
and omitted from labels. Metric pitch or the supplied Unified TPI and series
(with supplied class) appear on threaded labels; an effective class or form
added by resolution does not overwrite the supplied designation.

Specifications show applicable supplied classification, material and finish,
and available manufacturer and supplier identification. Inch parts format
dimensions in inches, metric parts in millimetres. Thread coverage inherent
to a form or seeded solely for drawing is omitted. An eligible explicit
partial span is printed. Nuts may show eligible wrench width and explicit
height; washers may show explicit, nominal or basic bore, outside diameter
and thickness. The display rules exclude illustrative proportions and
reference spans. An override is a job-supplied dimension, not a measurement
performed by PARTS.

## Coverage limits

The catalogue is selective by form, size, style and edition. Newer editions,
missing dimensional rows, unverified grip or coverage limits, stainless
washer evidence, reduced-loadability markings and ASTM inch socket-screw
properties remain identified in [data validation](data-validation.md) and
the [roadmap](TODO.md). Generic metric fine nuts are supported; fine-pitch
product standards are outside the registered catalogue. UNEF, UNS, constant
pitch UN/UNR, Whitworth, BSF, BA, BSP and NPT are unsupported. Standoffs,
inserts, rivnuts and locking washer forms are outside the current scope.
Physical print commissioning and release acceptance are tracked separately
in the [roadmap](TODO.md).
