import ast
import subprocess
import sys
from pathlib import Path


def test_replay_renderer_has_no_semantic_dependencies():
    path = Path("src/drawing/replay.py")
    tree = ast.parse(path.read_text(encoding="utf-8"))
    imports = {
        node.module
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module is not None
    }
    for forbidden in (
        "src.config",
        "src.components",
        "src.packages",
        "src.presentation",
        "src.preflight",
        "src.render_engine",
    ):
        assert not any(
            module == forbidden or module.startswith(f"{forbidden}.")
            for module in imports
        )


def test_only_replay_layer_imports_reportlab_canvas():
    new_modules = tuple(Path("src/planning").glob("*.py")) + (
        Path("src/drawing/primitives.py"),
        Path("src/drawing/styles.py"),
    )
    for path in new_modules:
        assert "reportlab.pdfgen.canvas" not in path.read_text(encoding="utf-8")


def test_package_composers_have_only_typed_planning_dependencies():
    forbidden = (
        "src.config",
        "src.components",
        "src.presentation",
        "src.preflight",
        "src.render_engine",
        "src.packages.registry",
        "src.packages.schema_v1",
        "reportlab",
    )
    paths = tuple(Path("src/packages/composers").glob("*.py")) + tuple(
        Path("src/packages/helpers").glob("*.py")
    )
    for path in paths:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        imports = {
            node.module
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom) and node.module is not None
        }
        assert not any(
            module == prefix or module.startswith(f"{prefix}.")
            for module in imports
            for prefix in forbidden
        )
        assert "stringWidth" not in source
        assert "pdfmetrics" not in source


def test_presenters_have_no_measurement_layout_or_drawing_dependencies():
    forbidden = (
        "src.config",
        "src.drawing",
        "src.layout",
        "src.planning",
        "src.preflight",
        "src.render_engine",
        "reportlab",
    )
    paths = [
        *Path("src/presentation").glob("*.py"),
        *Path("src/families").glob("*/presentation.py"),
    ]
    assert Path("src/families/capacitor/presentation.py") in paths
    for path in paths:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        imports = {
            node.module
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom) and node.module is not None
        }
        assert not any(
            module == prefix or module.startswith(f"{prefix}.")
            for module in imports
            for prefix in forbidden
        ), path
        assert "stringWidth" not in source
        assert "pdfmetrics" not in source


def test_new_symbol_modules_have_only_typed_geometry_dependencies():
    forbidden = (
        "src.config",
        "src.components",
        "src.packages",
        "src.presentation",
        "src.preflight",
        "src.render_engine",
        "src.symbols.diode",
        "src.symbols.transistor",
        "src.symbols.capacitor",
        "reportlab",
    )
    paths = (
        Path("src/symbols/models.py"),
        Path("src/symbols/catalogue.py"),
        Path("src/symbols/resolution.py"),
        *Path("src/symbols/composers").glob("*.py"),
    )
    for path in paths:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        imports = {
            node.module
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom) and node.module is not None
        }
        assert not any(
            module == prefix or module.startswith(f"{prefix}.")
            for module in imports
            for prefix in forbidden
        )
        assert "Canvas" not in source
        assert "pdfmetrics" not in source


def test_configuration_import_does_not_load_render_layers():
    subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; import src.config.models; "
            "assert not any(name.startswith(('src.drawing.', 'src.planning.', "
            "'src.presentation.', 'reportlab.')) for name in sys.modules)",
        ],
        check=True,
    )
