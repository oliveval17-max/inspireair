"""Logique pure de l'interface : scan de la bibliothèque, formatage, taxonomie.

Sans aucune dépendance Qt : testable partout, même sans PySide6.
"""
from __future__ import annotations

import math
import sys
import unicodedata
from pathlib import Path
from typing import Any

from inspireair.i18n import tr
from inspireair.paths import personal_root
from inspireair.storage import load_preset
from inspireair.taxonomy import SECTION_NAMES

# --- Taxonomie affichée dans le panneau latéral ----------------------------
# Source unique : inspireair.taxonomy (plus de liste recopiée ici).
SECTIONS = SECTION_NAMES

# Bibliothèque, kits et icône vivent dans le paquet : mêmes chemins en
# checkout dev (src/inspireair) qu'après un pip install (site-packages).
PACKAGE_ROOT = Path(__file__).resolve().parents[1]
ICON_PATH = PACKAGE_ROOT / "assets" / "branding" / "inspireair-icon.png"
PRESETS_ROOT = PACKAGE_ROOT / "presets"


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


def scan_library(root: Path = PRESETS_ROOT) -> dict[str, list[tuple[Path, Any]]]:
    """Lit un dossier de presets et range les presets par section taxonomique."""
    library: dict[str, list[tuple[Path, Any]]] = {name: [] for name in SECTIONS}
    if not root.exists():
        return library
    paths = list(root.rglob("*.yaml")) + list(root.rglob("*.yml"))
    for path in sorted(paths, key=_card_sort_key):
        try:
            preset = load_preset(path)
        except Exception as exc:  # noqa: BLE001 — tout preset illisible est écarté, avec avertissement
            print(f"preset ignoré ({path}) : {exc}", file=sys.stderr)
            continue
        library.setdefault(preset.instrument, []).append((path, preset))
    return library


# --- Bibliothèque personnelle (« Mes tranches », milestone 1.3) --------------
# Hors dépôt (XDG) : les standards restent versionnés Git, les réglages
# personnels vivent sur la machine de l'utilisateur — jamais pollués.

def slugify(text: str) -> str:
    """« Caisse claire » -> « caisse-claire » (noms de fichiers sûrs, sans accents)."""
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    words = "".join(c.lower() if c.isalnum() else " " for c in ascii_text).split()
    return "-".join(words) or "tranche"


def personal_preset_path(preset, root: Path | None = None) -> Path:
    """Où ranger une tranche aspirée : Mes tranches/<section>/<élément-variante-style>.yaml."""
    base = root or personal_root()
    stem = slugify(" ".join(p for p in (preset.element, preset.variant or "", preset.style) if p))
    return base / slugify(preset.instrument) / f"{stem}.yaml"


def scan_personal_library() -> dict[str, list[tuple[Path, Any]]]:
    """La même taxonomie, appliquée aux tranches personnelles."""
    return scan_library(root=personal_root())


def display_path(path: Path) -> str:
    """Chemin affiché dans la vue détail : relatif au dépôt quand c'est
    possible (identique chez tous les utilisateurs — et pas de nom de
    machine personnel dans les captures d'écran), sinon chemin complet."""
    try:
        return "presets/" + str(path.relative_to(PRESETS_ROOT))
    except ValueError:
        return str(path)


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


VALID_MODES = ("novice", "pro")


def other_mode(mode: str) -> str:
    """Bascule Novice/Pro (logique pure, testable sans Qt)."""
    return "pro" if mode == "novice" else "novice"


def format_raw_processing(preset) -> list[str]:
    """Mode Pro : les données brutes de réglage, sans aucune explication.

    Mêmes valeurs que le YAML, juste formatées — le détail ressemble à
    une tranche X-Air Edit en texte. Aucune valeur n'est modifiée : c'est
    de l'affichage, jamais de la console (règle d'or).
    """
    lines: list[str] = []
    if preset.hpf is not None:
        state = tr("ON") if preset.hpf.on else tr("OFF")
        lines.append(tr("HPF : {state} {freq}").format(state=state, freq=format_freq(preset.hpf.freq)))
    if preset.gate is not None:
        g = preset.gate
        lines.append(
            tr(
                "GATE : {state} seuil {thr} dB plage {range} dB attaque {attack} ms "
                "maintien {hold} ms relâche {release} ms"
            ).format(
                state=tr("ON") if g.on else tr("OFF"),
                thr=f"{g.thr:g}", range=f"{g.range:g}", attack=f"{g.attack:g}",
                hold=f"{g.hold:g}", release=f"{g.release:g}",
            )
        )
    if preset.eq:
        parts = [f"{b.type} {b.freq:g} Hz {b.gain:+g} dB Q{b.q:g}" for b in preset.eq]
        bands = "  |  ".join(parts)
        lines.append(
            tr("EQ : OFF ({bands})").format(bands=bands)
            if preset.eq_on is False
            else tr("EQ : {bands}").format(bands=bands)
        )
    if preset.comp is not None:
        c = preset.comp
        lines.append(
            tr(
                "COMP : {state} seuil {thr} dB ratio {ratio} attaque {attack} ms "
                "maintien {hold} ms relâche {release} ms genou {knee} dB gain {gain} dB mix {mix} %"
            ).format(
                state=tr("ON") if c.on else tr("OFF"),
                thr=f"{c.thr:g}", ratio=format_ratio(c.ratio), attack=f"{c.attack:g}",
                hold=f"{c.hold:g}", release=f"{c.release:g}", knee=f"{c.knee:g}",
                gain=f"{c.mgain:+g}", mix=f"{c.mix:g}",
            )
        )
    return lines


# --- Courbes calculées (milestone 1.3, acté : feu vert utilisateur) ----------
# Pas d'images stockées : la miniature EST la courbe du preset, calculée à
# partir des données. Approximation visuelle (réponse polynomiale), pas une
# simulation DSP — suffisant pour un coup d'œil pédagogique.

F_MIN, F_MAX = 20.0, 20000.0
EQ_DISPLAY_RANGE = 15.0  # ± dB affiché sur la miniature


def _band_gain_db(band_type: str, freq: float, gain: float, q: float, f: float) -> float:
    """Réponse en dB d'une bande à la fréquence f (approximation visuelle)."""
    if band_type in ("PEQ", "VEQ"):
        sigma = 1.0 / (q * 1.2)
        d = math.log(f / freq)
        return gain * math.exp(-0.5 * (d / sigma) ** 2)
    if band_type == "HShv":
        if f >= freq:
            return gain
        d = math.log(freq / f)
        return gain / (1.0 + 1.5 * d * d)
    if band_type == "LShv":
        if f <= freq:
            return gain
        d = math.log(f / freq)
        return gain / (1.0 + 1.5 * d * d)
    if band_type == "LCut":
        if f >= freq:
            return 0.0
        return -18.0 * math.log2(freq / f)
    if band_type == "HCut":
        if f <= freq:
            return 0.0
        return -18.0 * math.log2(f / freq)
    return 0.0


def eq_curve_db(preset, n_points: int = 64, fmin: float = F_MIN, fmax: float = F_MAX) -> list[tuple[float, float]]:
    """Courbe d'égalisation globale [(fréquence, dB), ...], HPF inclus."""
    points: list[tuple[float, float]] = []
    for i in range(n_points):
        f = fmin * (fmax / fmin) ** (i / (n_points - 1))
        g = 0.0
        if preset.hpf is not None and preset.hpf.on:
            g += _band_gain_db("LCut", preset.hpf.freq, 0.0, 1.0, f)
        for band in (preset.eq or []) if preset.eq_on is not False else []:
            g += _band_gain_db(band.type, band.freq, band.gain, band.q, f)
        points.append((f, g))
    return points


def comp_curve_points(comp, n_points: int = 32, in_min: float = -60.0, in_max: float = 0.0) -> list[tuple[float, float]]:
    """Courbe de transfert du compresseur [(entrée dB, sortie dB), ...].

    Unité sous le seuil, genou doux, pente 1/ratio au-dessus, makeup ajouté.
    """
    thr, knee, ratio = comp.thr, comp.knee, comp.ratio
    x1, y1 = thr - knee / 2, thr - knee / 2
    x2 = thr + knee / 2
    y2 = thr + (knee / 2) / ratio
    points: list[tuple[float, float]] = []
    for i in range(n_points):
        x = in_min + (in_max - in_min) * i / (n_points - 1)
        if x <= x1:
            y = x
        elif x >= x2:
            y = thr + (x - thr) / ratio
        else:
            t = (x - x1) / knee
            smooth = t * t * (3 - 2 * t)  # smoothstep : genou doux
            y = y1 + (y2 - y1) * smooth
        points.append((x, y + comp.mgain))
    return points


def gate_curve_points(gate, n_points: int = 32, in_min: float = -60.0, in_max: float = 0.0) -> list[tuple[float, float]]:
    """Couloir du gate : fermé = entrée − plage, ouvert = entrée (1:1)."""
    points: list[tuple[float, float]] = []
    for i in range(n_points):
        x = in_min + (in_max - in_min) * i / (n_points - 1)
        if x <= gate.thr:
            y = x - gate.range
        else:
            y = x
        points.append((x, y))
    return points
