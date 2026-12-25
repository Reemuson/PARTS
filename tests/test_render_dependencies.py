"""The layering of ``docs/architecture.md`` section 3, read from the imports."""

import ast
import subprocess
import sys
from collections.abc import Iterator, Mapping
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

# Each layer: the modules it owns and the layers it may import. A module belongs
# to the longest matching prefix; ``*`` stands for one component family. Every
# layer may import itself and the standard library.
LAYERS: dict[str, tuple[tuple[str, ...], frozenset[str]]] = {
    "core": (("src.core",), frozenset()),
    "geometry": (("src.planning.geometry",), frozenset()),
    "primitives": (
        ("src.drawing.primitives", "src.drawing.styles"),
        frozenset({"core", "geometry"}),
    ),
    "plan models": (
        ("src.planning.models",),
        frozenset({"core", "geometry", "primitives"}),
    ),
    "text metrics": (
        ("src.planning.text_metrics",),
        frozenset({"core", "geometry", "primitives", "plan models"}),
    ),
    "package models": (
        (
            "src.packages.models",
            "src.packages.orientation",
            "src.packages.reference_artwork",
        ),
        frozenset(),
    ),
    "package catalogue": (
        ("src.packages.catalogue", "src.packages.resolution"),
        frozenset({"package models"}),
    ),
    "package composers": (
        (
            "src.packages.annotations",
            "src.packages.composers",
            "src.packages.helpers",
            "src.packages.materials",
            "src.packages.visual_profiles",
        ),
        frozenset({"geometry", "primitives", "plan models", "package models"}),
    ),
    "symbol models": (("src.symbols.models",), frozenset()),
    "symbol catalogue": (
        ("src.symbols.catalogue", "src.symbols.resolution"),
        frozenset({"symbol models"}),
    ),
    "symbol composers": (
        ("src.symbols.composers",),
        frozenset({"geometry", "primitives", "plan models", "symbol models"}),
    ),
    "mechanical": (
        ("src.mechanical",),
        frozenset({"core", "geometry", "primitives", "plan models", "text metrics"}),
    ),
    "presentation": (
        ("src.presentation", "src.families.*.presentation"),
        frozenset(
            {"core", "families", "mechanical", "package models", "symbol models"}
        ),
    ),
    "families": (
        ("src.families",),
        frozenset(
            {
                "core",
                "geometry",
                "primitives",
                "plan models",
                "text metrics",
                "package models",
                "package catalogue",
                "package composers",
                "symbol models",
                "symbol catalogue",
                "symbol composers",
                "mechanical",
                "presentation",
                "label text",
            }
        ),
    ),
    "label text": (
        ("src.planning.label_text", "src.planning.text_policy"),
        frozenset(
            {
                "core",
                "geometry",
                "primitives",
                "plan models",
                "text metrics",
                "presentation",
            }
        ),
    ),
    "configuration": (
        ("src.config",),
        frozenset(
            {
                "core",
                "families",
                "mechanical",
                "package models",
                "package catalogue",
                "symbol models",
            }
        ),
    ),
    "planning": (
        ("src.planning",),
        frozenset(
            {
                "core",
                "geometry",
                "primitives",
                "plan models",
                "text metrics",
                "label text",
                "package models",
                "presentation",
                "families",
                "configuration",
            }
        ),
    ),
    "replay": (
        ("src.drawing.replay", "src.drawing.svg"),
        frozenset({"core", "geometry", "primitives", "plan models"}),
    ),
}
# These assemble the layers for callers and may import any of them; no layer may
# import them.
ENTRY_POINTS = ("src.api", "src.artwork", "src.capabilities")

# Where ReportLab may be imported, by module prefix.
REPORTLAB = {
    "reportlab.pdfgen": ("src.drawing.replay",),
    # Arc arithmetic only, so that both outputs draw the same curve.
    "reportlab.pdfgen.pdfgeom": ("src.drawing.svg",),
    "reportlab.lib.colors": ("src.drawing.replay",),
    "reportlab.pdfbase": ("src.core.fonts", "src.planning.text_metrics"),
    "reportlab.lib.pagesizes": ("src.planning.paper_layouts",),
    "reportlab.lib.units": ("src.planning.paper_layouts",),
}


def _source_modules() -> dict[str, str]:
    """Every module of ``src`` by dotted name; a package has its own name."""
    modules = {}
    for path in sorted((ROOT / "src").rglob("*.py")):
        parts = path.relative_to(ROOT).with_suffix("").parts
        name = ".".join(parts[:-1] if parts[-1] == "__init__" else parts)
        modules[name] = path.read_text(encoding="utf-8")
    return modules


SOURCES = _source_modules()
PACKAGE_INITS = {
    ".".join(path.parent.relative_to(ROOT).parts)
    for path in (ROOT / "src").rglob("__init__.py")
}


def _imports(
    name: str, source: str, modules: Mapping[str, str], *, is_package: bool = False
) -> Iterator[str]:
    """Every imported module, for all forms of the import statement.

    ``from package import module`` names the module, not only the package.
    """
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                parts = name.split(".")
                kept = len(parts) - node.level + (1 if is_package else 0)
                base = ".".join([*parts[:kept], *([base] if base else [])])
            for alias in node.names:
                inner = f"{base}.{alias.name}"
                known = inner in modules or any(
                    m.startswith(inner + ".") for m in modules
                )
                yield inner if known or base == "reportlab" else base


def _within(module: str, prefix: str) -> bool:
    """Whether ``module`` is ``prefix`` or inside it; ``*`` matches one part."""
    parts, wanted = module.split("."), prefix.split(".")
    return len(parts) >= len(wanted) and all(
        want in ("*", part) for part, want in zip(parts, wanted)
    )


def _layer(module: str) -> str | None:
    matches = [
        (len(prefix.split(".")), layer)
        for layer, (prefixes, _) in LAYERS.items()
        for prefix in prefixes
        if _within(module, prefix)
    ]
    return max(matches)[1] if matches else None


def layer_violations(modules: Mapping[str, str]) -> list[str]:
    found = []
    for name, source in modules.items():
        is_entry = name in ENTRY_POINTS
        own = _layer(name)
        if own is None and not is_entry:
            found.append(f"{name} belongs to no layer")
            continue
        for target in _imports(name, source, modules, is_package=name in PACKAGE_INITS):
            if target.split(".")[0] == "reportlab":
                if not any(
                    _within(target, prefix) and name in allowed
                    for prefix, allowed in REPORTLAB.items()
                ):
                    found.append(f"{name} imports {target}")
            elif target.split(".")[0] == "src" and not is_entry:
                layer = _layer(target)
                assert own is not None
                if layer is None or layer not in LAYERS[own][1] | {own}:
                    found.append(f"{name} ({own}) imports {target} ({layer})")
    return found


def import_cycles(modules: Mapping[str, str]) -> list[list[str]]:
    """Groups of modules that import each other, directly or not.

    Importing a module also runs every package above it, except the packages
    that the importing module is itself inside: those are already being run.
    """
    graph: dict[str, set[str]] = {}
    for name, source in modules.items():
        graph[name] = set()
        for target in _imports(name, source, modules, is_package=name in PACKAGE_INITS):
            parts = target.split(".")
            parents = {".".join(parts[:end]) for end in range(1, len(parts))}
            graph[name] |= {target} & modules.keys()
            graph[name] |= {
                parent
                for parent in parents & modules.keys()
                if not _within(name, parent)
            }
    reach: dict[str, set[str]] = {}
    for start in graph:
        seen: set[str] = set()
        waiting = list(graph[start])
        while waiting:
            module = waiting.pop()
            if module not in seen:
                seen.add(module)
                waiting.extend(graph[module])
        reach[start] = seen
    groups = {
        tuple(sorted(other for other in reach[name] if name in reach[other]))
        for name in graph
        if name in reach[name]
    }
    return [list(group) for group in sorted(groups)]


def test_every_named_module_exists():
    """A rule about a module that is gone can never fail, so it must not stay."""
    named = [
        *(prefix for prefixes, _ in LAYERS.values() for prefix in prefixes),
        *ENTRY_POINTS,
        *(name for names in REPORTLAB.values() for name in names),
    ]
    missing = [
        prefix
        for prefix in named
        if not any(_within(module, prefix) for module in SOURCES)
    ]
    assert missing == []
    assert {name for _, allowed in LAYERS.values() for name in allowed} <= set(LAYERS)


def test_modules_import_only_the_layers_they_may():
    assert layer_violations(SOURCES) == []


def test_modules_do_not_import_each_other_in_a_cycle():
    assert import_cycles(SOURCES) == []


@pytest.mark.parametrize(
    ("module", "statement"),
    [
        ("src.packages.composers.axial", "from src.config.models import x"),
        ("src.packages.composers.axial", "import src.config.models"),
        ("src.packages.composers.axial", "import src.config.models as models"),
        ("src.packages.composers.axial", "from src.config import models"),
        ("src.packages.composers.axial", "from src import config"),
        ("src.packages.composers.axial", "from ...config import models"),
        ("src.packages.composers.axial", "def f():\n    import src.config.models"),
        ("src.packages.composers.axial", "from src.packages import catalogue"),
        ("src.families.diode.presentation", "import src.planning.text_metrics"),
        ("src.symbols.composers.diode", "from src.packages.models import x"),
        ("src.drawing.replay", "import src.families.registry"),
        ("src.config.models", "import src.api"),
        ("src.mechanical.nuts", "from reportlab.pdfgen.canvas import Canvas"),
        ("src.mechanical.nuts", "from reportlab.pdfgen import canvas"),
        ("src.families.diode.handler", "import reportlab.pdfgen.canvas"),
        ("src.families.diode.handler", "import reportlab"),
        ("src.newcomer", "import json"),
    ],
)
def test_the_layer_check_finds_a_planted_import(module, statement):
    planted = {**SOURCES, module: statement}
    assert [found for found in layer_violations(planted) if module in found]


@pytest.mark.parametrize(
    "statement",
    [
        "import src.planning.models",
        "from src.planning import models",
        "from src.planning.models import x",
    ],
)
def test_the_cycle_check_finds_a_planted_cycle(statement):
    planted = {**SOURCES, "src.core.units": statement}
    # Plan models reach the units through nothing today, so close the loop.
    planted["src.planning.geometry"] = "from src.core import units"
    cycles = import_cycles(planted)
    assert any({"src.core.units", "src.planning.models"} <= set(c) for c in cycles)


def test_the_cycle_check_follows_the_package_of_an_imported_module():
    # The package runs first, and it imports the module that led here.
    package, inner = "src.families.diode", "src.families.diode.semantics"
    assert inner in set(_imports(package, SOURCES[package], SOURCES, is_package=True))
    planted = {
        **SOURCES,
        inner: f"{SOURCES[inner]}\nimport src.core.units\n",
        "src.core.units": f"{SOURCES['src.core.units']}\n"
        "import src.families.diode.models\n",
    }
    assert any(
        {package, inner, "src.core.units"} <= set(c) for c in import_cycles(planted)
    )


def test_composers_and_presenters_do_not_measure_text():
    layers = {"package composers", "symbol composers", "presentation"}
    checked = [module for module in SOURCES if _layer(module) in layers]
    assert "src.families.capacitor.presentation" in checked
    for module in checked:
        assert "stringWidth" not in SOURCES[module], module
        assert "pdfmetrics" not in SOURCES[module], module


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
