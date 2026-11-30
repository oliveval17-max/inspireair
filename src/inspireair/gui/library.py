"""Logique pure de l'interface : scan de la bibliothèque, formatage, taxonomie.

Sans aucune dépendance Qt : testable partout, même sans PySide6.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from inspireair.storage import load_preset

# --- Taxonomie affichée dans le panneau latéral ----------------------------
SECTIONS = [
    "Batterie",
    "Percussions",
    "Guitares",
    "Claviers",
    "Cuivres & Vents",
    "Voix",
    "Divers",
]

REPO_ROOT = Path(__file__).resolve().parents[3]
ICON_PATH = REPO_ROOT / "assets" / "branding" / "inspireair-icon.png"
PRESETS_ROOT = REPO_ROOT / "presets"


def scan_library() -> dict[str, list[tuple[Path, Any]]]:
    """Lit le dossier presets/ et range les presets par section taxonomique."""
    library: dict[str, list[tuple[Path, Any]]] = {name: [] for name in SECTIONS}
    if not PRESETS_ROOT.exists():
        return library
    for path in sorted(PRESETS_ROOT.rglob("*.yaml")) + sorted(
        PRESETS_ROOT.rglob("*.yml")
    ):
        try:
            preset = load_preset(path)
        except Exception:
            continue
        library.setdefault(preset.instrument, []).append((path, preset))
    return library


def preset_title(path: Path, preset: Any) -> str:
    """Nom affiché : nom de tranche (config) sinon dérivé du nom de fichier."""
    if preset.config is not None and preset.config.name:
        return preset.config.name
    return path.stem.replace("-", " ").capitalize()


def format_freq(freq: float) -> str:
    return f"{freq / 1000:g} kHz" if freq >= 1000 else f"{freq:g} Hz"


def format_ratio(ratio: float) -> str:
    return f"{ratio:g}:1"
