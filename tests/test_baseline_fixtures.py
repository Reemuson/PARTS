from pathlib import Path
import re


FIXTURE_DIRECTORY = Path(__file__).parent / "fixtures"


def _media_box(pdf_path: Path) -> tuple[float, float, float, float]:
    data = pdf_path.read_bytes()
    match = re.search(rb"/MediaBox\s*\[([^]]+)\]", data)
    assert match is not None
    values = [float(value) for value in match.group(1).split()]
    assert len(values) == 4
    return tuple(values)  # type: ignore[return-value]


def test_representative_baseline_pdfs_are_non_empty_and_have_stable_dimensions():
    fixtures = sorted(FIXTURE_DIRECTORY.glob("*.pdf"))
    assert [path.name for path in fixtures] == [
        "baseline_leds.pdf",
        "baseline_resistors.pdf",
    ]

    assert all(path.stat().st_size > 0 for path in fixtures)
    assert [_media_box(path) for path in fixtures] == [
        (0.0, 0.0, 595.2756, 841.8898),
        (0.0, 0.0, 595.2756, 841.8898),
    ]
