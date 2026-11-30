"""Tests de l'interface InspireAir.

Les tests de logique pure (library.py) tournent partout.
Les tests Qt sont skippés si PySide6 ou un affichage n'est pas disponible.
"""
from __future__ import annotations

import os

import pytest

# --- Logique pure (sans Qt) -------------------------------------------------
from inspireair.gui.library import (  # noqa: E402
    ICON_PATH,
    SECTIONS,
    format_freq,
    format_ratio,
    preset_title,
    scan_library,
)


def test_icon_baptisee_presente():
    """L'icône officielle existe (baptême commit 23056e3)."""
    assert ICON_PATH.exists()


def test_sections_taxonomie():
    assert SECTIONS[:2] == ["Batterie", "Percussions"]
    assert "Voix" in SECTIONS
    assert "Cuivres & Vents" in SECTIONS


def test_scan_library_remplit_batterie():
    library = scan_library()
    assert len(library["Batterie"]) >= 2
    instruments = set()
    for presets in library.values():
        for _path, preset in presets:
            instruments.add(preset.instrument)
    assert "Batterie" in instruments


def test_scan_library_sections_conues():
    library = scan_library()
    assert set(SECTIONS) <= set(library)


def test_format_freq():
    assert format_freq(100) == "100 Hz"
    assert format_freq(3200) == "3.2 kHz"


def test_format_ratio():
    assert format_ratio(3.0) == "3:1"
    assert format_ratio(2.5) == "2.5:1"


def test_preset_title_avec_config():
    path, preset = scan_library()["Batterie"][0]
    if preset.config is not None and preset.config.name:
        assert preset_title(path, preset) == preset.config.name


# --- Fenêtre Qt (skippée sans PySide6 / sans libGL) --------------------------
try:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication  # noqa: E402,F401

    from inspireair.gui.app import InspireAirWindow  # noqa: E402

    _QT_DISPONIBLE = True
except ImportError:
    _QT_DISPONIBLE = False

pytestmark_qt = pytest.mark.skipif(not _QT_DISPONIBLE, reason="PySide6 indisponible ici")


@pytest.fixture(scope="module")
def window():
    app = QApplication.instance() or QApplication([])
    return InspireAirWindow()


@pytest.mark.skipif(not _QT_DISPONIBLE, reason="PySide6 indisponible ici")
def test_panneau_lateral_sections(window):
    labels = [window.nav.item(i).text() for i in range(window.nav.count())]
    assert labels == ["Accueil"] + SECTIONS


@pytest.mark.skipif(not _QT_DISPONIBLE, reason="PySide6 indisponible ici")
def test_navigation_section_batterie(window):
    rows = [window.nav.item(i).text() for i in range(window.nav.count())]
    window.nav.setCurrentRow(rows.index("Batterie"))
    assert window.stack.currentIndex() == InspireAirWindow.PAGE_SECTION
    assert "Batterie" in window.breadcrumb.text()


@pytest.mark.skipif(not _QT_DISPONIBLE, reason="PySide6 indisponible ici")
def test_ouverture_detail_preset(window):
    path, preset = window.library["Batterie"][0]
    window.open_detail("Batterie", path, preset, "Test")
    assert window.stack.currentIndex() == InspireAirWindow.PAGE_DETAIL
    assert "Test" in window.breadcrumb.text()


@pytest.mark.skipif(not _QT_DISPONIBLE, reason="PySide6 indisponible ici")
def test_retour_accueil(window):
    window.nav.setCurrentRow(0)
    assert window.stack.currentIndex() == InspireAirWindow.PAGE_HOME
    assert window.breadcrumb.text() == "Accueil"


@pytest.mark.skipif(not _QT_DISPONIBLE, reason="PySide6 indisponible ici")
def test_gros_boutons_desactives_milestone_1(window):
    """Pousser/Annuler : présents, gros, mais désactivés (pas encore de console)."""
    assert window.btn_push.text() == "Pousser"
    assert window.btn_undo.text() == "Annuler"
    assert not window.btn_push.isEnabled()
    assert not window.btn_undo.isEnabled()
