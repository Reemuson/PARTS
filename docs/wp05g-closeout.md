# WP-05g architectural remediation record

Source: the owner-provided WP-05g.1 audit of `132d73e` and the accompanying
uncommitted WP-05e.3 work. This record reconciles the original findings with
the accepted remediation on `feat-fasteners` at `7295381`. Work package
numbers below follow the delivered sequence.

| Work package | Commit | Scope |
| --- | --- | --- |
| WP-05g.2 | `3f819b6` | Bounded geometry, catalogue integrity tests, committed plan manifest and CI comparison |
| WP-05g.3 | `e3b2b2d` | Form-specific catalogue rows, mechanical classification policy and profile-owned hex bolt allowance |
| WP-05g.4 | `7295381` | Typed family ownership, dependency and validation consolidation, shared formatting and explicit edition defaults |

## High and medium findings

| Original finding | Disposition | Evidence and residual |
| --- | --- | --- |
| H1 · Negative countersunk shank | Resolved | `3f819b6` bounds socket and head fitting and validates the final shank and complete-thread span. Screw, nut and washer regression tests cover final envelopes. |
| M1 · Missing standard length ranges | Resolved by policy; evidence outstanding | The [mechanical contract](mechanical-fasteners.md) defines the standard designation as identification, with verified applicable limits enforced. Preferred lengths are distinct from mandatory limits. Unverified length, grip and coverage constraints remain [evidence gaps](data-validation.md). |
| M2 · Invalid catalogue states | Row issue resolved; shared profile fields deferred | `e3b2b2d` separates headed screw, set screw, nut and washer rows and rejects mismatched row types and inapplicable thread-coverage rules. Profiles retain a shared shape, including thread-family data for size lookup and currently unused series on washers. Conditional rule inputs still rely on catalogue invariants and tests. |
| M3 · Parallel inch-grade applicability | Resolved by domain ownership and precedence | `e3b2b2d` moves classification data to `mechanical/properties.py`. Decode uses the profile's grade set when supplied and the generic form policy otherwise. J995 Grade 5 is registered for the ASME hex jam profile while generic `thin_hex_nut` still has no grade registration. |
| M4 · Standard-specific resolver branches | Partly resolved; further isolation deferred | `e3b2b2d` moves the hex bolt drawing allowance into its profile. Coverage rules and B18.3 button gap logic remain in `resolution.py`. The minimum-span diagnostic is inch-specific, the series rejection uses metric coarse/fine wording, and the UN/UNR check is driven by profile data. Review these assumptions when adding new thread rules or series. |
| M5 · Manifest not gated | Resolved with separate replay tests | `3f819b6` commits 100 canonical plan hashes and checks expected membership and malformed or unreadable input. The workflow compares the manifest. Replay tests cover PDF drawing behaviour separately; PDF byte goldens were deferred in the audit for cross-platform stability. |
| M6 · Catalogue integrity untested | Resolved for structural checks | `3f819b6` adds profile and row integrity, dimensional ordering, source presence and resolution tests. `e3b2b2d` adds typed-row checks. These tests verify internal consistency; source corroboration remains in [data validation](data-validation.md). |
| M7 · Dependency direction | Decode cycle resolved; remaining edges documented | `7295381` moves semantic records out of configuration and adds a fresh-process guard that importing config loads no render layers. Preflight still orchestrates typed jobs and family handlers. Drawing primitives use planning geometry, while plans depend on primitives and replay consumes plans. Thyristors reuse the transistor handler. Some historical forbidden import prefixes remain in tests, so guard cleanup is deferred. |

## Low and informational findings

| Original finding | Disposition and evidence |
| --- | --- |
| Repeated form checks | Resolved for duplicate decode check in `7295381`. Standard lookup selects by form; row resolution still validates typed requests at its boundary. |
| Tuple-order edition default | Resolved in `7295381` with explicit defaults and reordering tests. |
| Incomplete washer bands | Outstanding. The band helper skips an incomplete pair; individual sourced limits are also considered by dimension resolution. Review before adding rows with partial bands. |
| Repeated inch conversion | Resolved for production conversion by `7295381` through shared `MM_PER_INCH`. Dimensional data and explanatory text can still contain 25.4. |
| Mechanical resolution and drawing in one namespace | Accepted trade-off in the audit. Resolution and composition have separate modules and use the shared primitive boundary. |
| Repeated electrical formatting | Resolved for shared quantity and decimal formatting in `7295381`. Resistor-specific unit selection and display rules remain family policy. |
| Working-directory paths and exact Unicode snapshots | Deferred. Tests still run from the checkout root and retain exact text assertions for visible presentation. |
| Mechanical document reads as a design log | Resolved in WP-05g.5. The current contract replaces superseded proposals and source records remain in data validation. Some source docstrings still cite the old section numbers; updating source files is outside this documentation pass. |
| Historical `phase1.yml` reference | Resolved in WP-05g.5 by identifying the historical path and the current workflow. |
| Ignored local cache and archive artifacts | Accepted as local artifacts. The audit recorded them as ignored and untracked, and neither path is tracked at the engineering baseline. |
| WP-05e.3 examples missing at audited HEAD | Resolved by `2210f4d`, which commits the feature and both example jobs. The manifest covers both jobs on all four layouts. |

## Release readiness

The owner accepted WP-05g.2–05g.4. WP-05g.5 was accepted for the v0.3.0
release. The [roadmap](TODO.md) tracks actual workshop inventory entry,
physical print commissioning, standards evidence, remote CI and release
integration, and future family expansion.
