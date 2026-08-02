# Schema-v1 shipped-data migration notes

- All six shipped JSON jobs now use schema version 1 and the relative schema
  reference `../schema/parts-job-v1.schema.json`.
- Legacy package qualifiers were decoded into package fields beside `id`.
  The eight unsupported example package records were removed; label ordering
  and retained null positions were preserved.
- Legacy specification abbreviations, transistor subtype aliases, TVS
  directionality, LED `viewing_angle`, top-level pinouts, and
  `integrated_circuit` labels were migrated without changing quantities.
- `RC5309d4.5` was corrected to `RC5309`. `RC5308` was already verified and
  was retained unchanged.
- Three LED records with slash-separated wavelength values and eleven diode
  records with scalar-incompatible breakdown ranges were retained as null
  positions because the source values could not be verified or safely
  represented by the schema-v1 quantity contract.
- One malformed TO-243 pin mapping was removed rather than guessing how its
  four assignments mapped to the declared package terminals.
