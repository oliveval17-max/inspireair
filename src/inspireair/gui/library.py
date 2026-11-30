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


def _card_sort_key(path: Path) -> tuple[int, int, str]:
    """Ordre logique des cartes dans une section.

    Les presets sans numéro (caisse claire, charley, overhead...) passent
    d'abord, par ordre alphabétique ; puis ceux qui portent un diamètre ou
    une taille (tom-alto-12, tom-medium-13, tom-basse-14, tom-basse-16)
    triés par ce numéro — le tom 13 retrouve sa place logique.
    """
    numbers = [int(n) for n in path.stem.split("-") if n.isdigit()]
    if not numbers:
        return (0, 0, path.stem)
    return (1, numbers[0], path.stem)


def scan_library() -> dict[str, list[tuple[Path, Any]]]:
    """Lit le dossier presets/ et range les presets par section taxonomique."""
    library: dict[str, list[tuple[Path, Any]]] = {name: [] for name in SECTIONS}
    if not PRESETS_ROOT.exists():
        return library
    paths = list(PRESETS_ROOT.rglob("*.yaml")) + list(PRESETS_ROOT.rglob("*.yml"))
    for path in sorted(paths, key=_card_sort_key):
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


WATERMARK_RATIO = 0.85  # opacité 0.07 validée ; taille : remplir la vue (retour utilisateur)


def watermark_side(width: int, height: int, ratio: float = WATERMARK_RATIO) -> int:
    """Côté du filigrane dessiné au centre d'une vue (logique pure, testable).

    Retour utilisateur milestone 1.1 : « vraiment plus grand, du genre de la
    largeur cumulée des 7 boutons instruments » → le logo occupe désormais
    l'essentiel de la zone de contenu au lieu de 55 % du petit côté.
    """
    if width <= 0 or height <= 0:
        return 0
    return int(min(width, height) * ratio)


def format_freq(freq: float) -> str:
    return f"{freq / 1000:g} kHz" if freq >= 1000 else f"{freq:g} Hz"


def format_ratio(ratio: float) -> str:
    return f"{ratio:g}:1"
