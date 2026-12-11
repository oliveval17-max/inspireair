"""Configuration commune des tests.

Les tests GUI sont sautés quand PySide6 n'est pas installé (job « test » de
la CI, machine sans Qt). Mais dans le job « gui » de la CI, la variable
INSPIREAIR_REQUIRE_GUI=1 interdit ce saut silencieux : si Qt ne se charge
pas (bibliothèque système manquante sur le serveur…), le job échoue au lieu
de rester vert avec zéro test GUI exécuté.
"""

from __future__ import annotations

import os

import pytest


def pytest_configure(config: pytest.Config) -> None:
    if os.environ.get("INSPIREAIR_REQUIRE_GUI") != "1":
        return
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    try:
        from PySide6.QtWidgets import QApplication  # noqa: F401
    except ImportError as exc:
        raise pytest.UsageError(
            f"INSPIREAIR_REQUIRE_GUI=1 mais PySide6 ne se charge pas : {exc}"
        ) from exc


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if os.environ.get("INSPIREAIR_REQUIRE_GUI") != "1":
        return
    for item in items:
        marker = item.get_closest_marker("skipif")
        if marker and marker.args and marker.args[0]:
            raise pytest.UsageError(f"test GUI sauté alors que Qt est exigé : {item.nodeid}")
