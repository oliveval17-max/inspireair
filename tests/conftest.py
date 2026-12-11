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
    # Seuls les sauts « faute de Qt » sont visés (raison mentionnant PySide6) :
    # un futur saut pour une autre raison (version de Python, fichier
    # optionnel…) reste un saut normal — remarque de relecture de Mistral.
    for item in items:
        for marker in item.iter_markers("skipif"):
            active = bool(marker.args and marker.args[0])
            reason = str(marker.kwargs.get("reason", ""))
            if active and "PySide6" in reason:
                raise pytest.UsageError(
                    f"test GUI sauté faute de Qt alors que Qt est exigé : {item.nodeid}"
                )
