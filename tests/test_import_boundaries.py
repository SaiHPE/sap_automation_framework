import ast
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = REPO_ROOT / "src"


@dataclass(frozen=True)
class BoundaryViolation:
    file_path: Path
    imported_module: str
    lineno: int


def _module_name(path: Path) -> str:
    relative = path.relative_to(REPO_ROOT).with_suffix("")
    return ".".join(relative.parts)


def _resolve_relative_import(
    *,
    current_module: str,
    level: int,
    module: str | None,
    imported_name: str | None = None,
) -> str:
    current_package = current_module.split(".")[:-1]
    base_length = max(len(current_package) - (level - 1), 0)
    parts = current_package[:base_length]
    if module:
        parts.extend(module.split("."))
    elif imported_name:
        parts.append(imported_name)
    return ".".join(parts)


def _imported_modules(path: Path) -> list[tuple[int, str]]:
    current_module = _module_name(path)
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    imports: list[tuple[int, str]] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend((node.lineno, alias.name) for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                imports.append((node.lineno, node.module))
                continue
            if node.module:
                imports.append(
                    (
                        node.lineno,
                        _resolve_relative_import(
                            current_module=current_module,
                            level=node.level,
                            module=node.module,
                        ),
                    )
                )
                continue
            for alias in node.names:
                imports.append(
                    (
                        node.lineno,
                        _resolve_relative_import(
                            current_module=current_module,
                            level=node.level,
                            module=None,
                            imported_name=alias.name,
                        ),
                    )
                )

    return imports


def _find_boundary_violations(
    package: str,
    *,
    forbidden_prefixes: tuple[str, ...],
) -> list[BoundaryViolation]:
    package_root = SRC_ROOT / package
    violations: list[BoundaryViolation] = []

    for path in package_root.rglob("*.py"):
        for lineno, imported_module in _imported_modules(path):
            if any(
                imported_module == prefix or imported_module.startswith(f"{prefix}.")
                for prefix in forbidden_prefixes
            ):
                violations.append(
                    BoundaryViolation(
                        file_path=path,
                        imported_module=imported_module,
                        lineno=lineno,
                    )
                )

    return violations


def _format_violations(violations: list[BoundaryViolation]) -> str:
    if not violations:
        return ""
    lines = [
        (
            f"{violation.file_path.relative_to(REPO_ROOT)}:{violation.lineno} "
            f"imports {violation.imported_module}"
        )
        for violation in violations
    ]
    return "\n".join(lines)


def test_domain_does_not_import_infrastructure_or_presentation() -> None:
    violations = _find_boundary_violations(
        "domain",
        forbidden_prefixes=("src.infrastructure", "src.presentation"),
    )
    assert not violations, _format_violations(violations)


def test_application_does_not_import_presentation() -> None:
    violations = _find_boundary_violations(
        "application",
        forbidden_prefixes=("src.presentation",),
    )
    assert not violations, _format_violations(violations)
