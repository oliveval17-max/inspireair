"""Le numéro de version est le même partout (seuil de licence : voir NOTICE)."""

from __future__ import annotations

import re
from pathlib import Path

import inspireair

ROOT = Path(__file__).resolve().parents[1]


def test_version_identique_dans_pyproject_et_le_paquet():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    declared = re.search(r'^version = "([^"]+)"', pyproject, re.MULTILINE).group(1)
    assert declared == inspireair.__version__


def test_version_posterieure_au_changement_de_licence():
    """0.1.1 désigne la version MIT (NOTICE) : le code GPL doit porter un autre numéro."""
    parts = tuple(int(x) for x in inspireair.__version__.split(".")[:3])
    assert parts >= (0, 1, 2)
