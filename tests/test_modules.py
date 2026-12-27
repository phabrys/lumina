"""Frontières entre les parties du contrôleur de pièce."""

import ast
from pathlib import Path

import pytest

SOURCES = Path(__file__).parent.parent / "custom_components" / "lumina"
PARTS = (
    "climate_control",
    "days",
    "daylight",
    "fans",
    "lights",
    "off_delay",
    "overrides",
    "periods",
    "presence",
    "sleep",
)


def _tree(module: str) -> ast.Module:
    return ast.parse((SOURCES / f"{module}.py").read_text(encoding="utf-8"))


def _self_attributes(tree: ast.Module) -> list[ast.Attribute]:
    return [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Attribute)
        and isinstance(node.value, ast.Name)
        and node.value.id == "self"
    ]


def _defined(tree: ast.Module) -> set[str]:
    """Noms qu'un module définit : méthodes, attributs déclarés ou affectés."""
    names = {
        n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef)
    }
    names |= {
        n.target.id
        for n in ast.walk(tree)
        if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name)
    }
    return names | {n.attr for n in _self_attributes(tree) if isinstance(n.ctx, ast.Store)}


@pytest.mark.parametrize("part", PARTS)
def test_part_uses_only_its_own_names_and_the_contract(part: str) -> None:
    """Ce qu'une partie attend d'une autre est déclaré dans RoomBase."""
    tree = _tree(part)
    known = _defined(tree) | _defined(_tree("base"))
    assert {n.attr for n in _self_attributes(tree)} <= known


@pytest.mark.parametrize("part", PARTS)
def test_private_state_is_written_by_its_owner(part: str) -> None:
    """Un attribut privé n'est affecté que par la partie qui le possède."""
    written = {
        n.attr
        for n in _self_attributes(_tree(part))
        if isinstance(n.ctx, ast.Store) and n.attr.startswith("_")
    }
    for other in (*PARTS, "controller"):
        if other != part:
            others = {
                n.attr for n in _self_attributes(_tree(other)) if isinstance(n.ctx, ast.Store)
            }
            assert not written & others, other


@pytest.mark.parametrize("part", PARTS)
def test_parts_do_not_import_each_other(part: str) -> None:
    imported = {n.module for n in ast.walk(_tree(part)) if isinstance(n, ast.ImportFrom)}
    assert not imported & {*PARTS, "controller"}
