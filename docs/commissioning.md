# Physical Print Commissioning

## Calibration files

From the repository root, generate the four calibration PDFs:

```powershell
python -m tools.generate_calibration_sheets --output out/calibration
```

The output files are:

- `out/calibration/avery_5260_calibration.pdf`
- `out/calibration/avery_l7157_calibration.pdf`
- `out/calibration/avery_l7144_calibration.pdf`
- `out/calibration/ej_range_24_calibration.pdf`

Select portrait paper dimensions matching the layout:

| Layout | Paper |
|---|---|
| Avery 5260 | US Letter, 215.9 × 279.4 mm |
| Avery L7157 | A4, 210 × 297 mm |
| Avery L7144 | A4, 210 × 297 mm |
| EJ Range 24 | A4, 210 × 297 mm |

Each page uses the production page size and every production cell rectangle.
Every cell has a rounded outline, an `Rnn Cnn` row/column identifier, and a
centre cross. The first cell also has horizontal 25 mm and vertical 15 mm
references with end ticks. These targets are added to the same immutable plan
and replayed through the production drawing route.

## Print preparation

1. Select the PDF matching the layout and paper dimensions being checked.
2. In the print dialog, choose **Actual size** or **100%**. Disable Fit, Shrink,
   Scale to printable area, borderless expansion, and other automatic scaling.
3. Select the paper size and orientation stated by the selected layout. Confirm
   the printer tray feeds the stock in the expected orientation.
4. Initially print the target on ordinary paper. Overlay it on the adhesive
   sheet or backing stock against a light source; do not commit adhesive stock
   until page scale and registration are understood.
5. Measure both reference bars, page margins, cell width and height, horizontal
   and vertical strides, and several cells from first to last. Repeat the print
   at least three times to identify feed variation.
6. Print `config/examples/print_acceptance.json` on the selected layout and
   inspect the electrical text, symbols, polarity, pin annotations, and package
   illustrations at actual size. This file contains representative samples; it
   does not assert that those parts are in workshop inventory. It defaults to
   `AVERY_L7144`; set its top-level `layout` to the selected stock before
   rendering if another layout is being commissioned.

## Interpreting alignment

- Similar displacement of all marks and cells indicates a uniform registration
  error. Check the selected tray, orientation, and leading-edge handling.
- A 25 mm or 15 mm reference that measures consistently long or short indicates
  scaling. If the references measure correctly but cell-edge displacement grows
  across rows or columns, investigate the stock pitch/stride and layout
  dimensions.
- Differences between repeated sheets or irregular displacement within one
  sheet indicate inconsistent feed or skew. Repeat with the same settings and
  inspect the paper path before changing layout geometry.

Do not configure printer offsets from one sheet or an unclassified error.
Correct layout constants only when measurements establish a stock geometry
error. Consider a printer offset only after repeated measurements show a stable
registration error for that printer and stock.

The four layouts have automated page and cell geometry checks. Physical
commissioning of one printer/stock combination is sufficient for the first
release; the other layouts must be reported as physically unverified until
checked.

## Commissioning record

Copy this template for the combination tested:

```text
PARTS physical print commissioning
Date / operator:
PARTS commit:
Printer model:
Operating system / driver version:
Tray / feed orientation:
Label stock manufacturer / SKU:
Layout / nominal paper dimensions:
PDF filename:
Print setting (must be Actual size / 100%):
Automatic scaling disabled (yes/no):
Measured horizontal reference (target 25 mm):
Measured vertical reference (target 15 mm):
Measured page margins (left / right / top / bottom):
Measured cell width / height:
Measured horizontal / vertical stride:
First-to-last-cell drift (horizontal / vertical):
Repeated feed results (at least three):
Error classification (registration / scale or stride / feed variation):
Sample label inspection notes:
Disposition (pass / fail / repeat required):
Evidence filenames or location:
Known limitations / follow-up:
Owner sign-off:
```

No physical print acceptance is claimed by the software checks or this
preparation document.
