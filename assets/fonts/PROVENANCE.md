# Bundled font provenance

Both faces come from one pinned upstream build of Arimo.

| Item | Value |
|---|---|
| Upstream | https://github.com/googlefonts/Arimo |
| Pinned commit | `4a6255f269916ae7ad3fc2706b0935e7621396b8` ("Update font build", 2026-04-27) |
| Font version | 1.33 (`1.33;GOOG;Arimo-*`, ttfautohint v1.8.4.16) |
| Licence | SIL Open Font License 1.1 (`OFL.txt`, identical to upstream at the pinned commit) |

Upstream publishes no release tags, so the commit is the pin. The bold face
already shipped with PARTS is byte-identical to upstream at this commit (git
blob `6453fed1dd86ed03fd2a5b4060d26e01ad4f57a4`).

| File | Upstream path at the pinned commit | Git blob | SHA-256 |
|---|---|---|---|
| `Arimo-Bold.ttf` | `fonts/ttf/Arimo-Bold.ttf` | `6453fed1dd86ed03fd2a5b4060d26e01ad4f57a4` | `d7a8b187cf8444d4cfee102e8eae9e3043682fd5106d5d33ed677fe268a0e2ba` |
| `Arimo-Regular.ttf` | `fonts/ttf/Arimo-Regular.ttf` | `d6b78c111a336f8c42e4cf5b6546c7b3386146cd` | `41b22bc8f0b51f932825d37bc55b5eb6ba67dfe599a626e4aff2b43b624f9f8c` |
| `OFL.txt` | `OFL.txt` | — | `c46fda6859efb80c0a3c1faa868908a3d2fcb26eb7fd9602d73bebeec21bca3a` |

Use: bold for label text (`src.core.fonts.FONT_FAMILY`), regular for package
pin captions (`src.core.fonts.REGULAR_FONT`). Both are embedded in every PDF;
no system font is used. `tests/test_fonts.py` verifies the hashes.
