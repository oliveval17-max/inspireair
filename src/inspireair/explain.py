"""Traduction des écarts preset ↔ console en langage humain (Hz, dB, ms…).

« /ch/12/eq/2/g : console 0.5333 ≠ preset 0.6167 » devient
« EQ bande 2 — gain : preset +3.5 dB, console +1 dB ». Logique pure, sans
Qt : utilisée par la GUI (Comparer), testable partout.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .codecs import decode_value
from .model import Preset
from .snapshot import WireDifference

BLOCK_NAMES = {"config": "Tranche", "preamp": "HPF", "dyn": "Compresseur", "gate": "Gate"}

FIELD_NAMES = {
    "on": "activé",
    "hpon": "activé",
    "hpf": "fréquence",
    "f": "fréquence",
    "g": "gain",
    "q": "Q",
    "type": "type",
    "thr": "seuil",
    "range": "plage",
    "attack": "attaque",
    "hold": "maintien",
    "release": "relâche",
    "ratio": "ratio",
    "knee": "genou",
    "mgain": "gain de compensation",
    "mix": "dosage",
    "name": "nom",
    "color": "couleur",
}

# Couleurs de tranche X-Air : 0-7, puis 8-15 = versions inversées.
COLORS = ("noir", "rouge", "vert", "jaune", "bleu", "magenta", "cyan", "blanc")


@dataclass(frozen=True)
class Difference:
    label: str  # « EQ bande 2 — gain »
    preset: str  # « +3.5 dB »
    console: str  # « +1 dB », ou « (non lu) »

    def sentence(self) -> str:
        return f"{self.label} : preset {self.preset}, console {self.console}"


def _number(value: float, digits: int = 1) -> str:
    text = f"{value:.{digits}f}"
    if "." in text:  # ne jamais rogner les zéros d'un entier (100 → 1 !)
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def format_value(node: str, field: str, wire) -> str:
    """Valeur filaire -> texte avec unité, tel qu'un sonorisateur le lirait."""
    if field in ("on", "hpon", "name", "color"):
        return format_real(field, wire)
    return format_real(field, decode_value(node, field, wire))


def format_real(field: str, real: Any) -> str:
    """Grandeur réelle (Hz, dB, ms…) -> texte avec unité."""
    if field in ("on", "hpon"):
        return "ON" if float(real) >= 0.5 else "OFF"
    if field == "name":
        return f"« {str(real).strip(chr(34))} »" if str(real).strip('"') else "(sans nom)"
    if field == "color":
        index = int(float(real))
        base = COLORS[index % 8] if 0 <= index < 16 else str(index)
        return base + (" inversé" if index >= 8 else "")
    if field == "type":
        return str(real)
    value = float(real)
    if field in ("hpf", "f"):
        # 999,6 Hz s'arrondit à 1000 : il s'affiche alors en kHz, comme 1000 pile.
        return f"{_number(value / 1000, 2)} kHz" if value >= 999.5 else f"{_number(value, 0)} Hz"
    if field == "g":
        return f"{'+' if value > 0 else ''}{_number(value)} dB"
    if field in ("thr", "range", "mgain"):
        return f"{_number(value)} dB"
    if field in ("attack", "hold", "release"):
        return f"{_number(value, 1 if value < 10 else 0)} ms"
    if field == "ratio":
        return f"{value:g}:1"
    if field == "mix":
        return f"{_number(value, 0)} %"
    if field == "knee":
        return _number(value, 0)
    return _number(value, 2)


# Champ filaire -> attribut du modèle de preset.
_ATTRS = {"hpon": "on", "hpf": "freq", "f": "freq", "g": "gain"}


def preset_value(preset: Preset, diff: WireDifference) -> Any:
    """La valeur telle qu'écrite dans le preset (100 Hz), pas sa version
    arrondie à la grille de la console (101 Hz) ; None si introuvable."""
    attr = _ATTRS.get(diff.field, diff.field)
    if diff.node == "preamp":
        block = preset.hpf
    elif diff.node == "dyn":
        block = preset.comp
    elif diff.node == "gate":
        block = preset.gate
    elif diff.node == "config":
        block = preset.config
    elif diff.node == "eq" and diff.band:
        block = next((b for b in preset.eq or [] if b.band == diff.band), None)
    else:
        block = None
    return getattr(block, attr, None) if block is not None else None


def explain(diff: WireDifference, preset: Preset | None = None) -> Difference:
    block = f"EQ bande {diff.band}" if diff.node == "eq" and diff.band else (
        "EQ" if diff.node == "eq" else BLOCK_NAMES.get(diff.node, diff.node)
    )
    label = f"{block} — {FIELD_NAMES.get(diff.field, diff.field)}"
    real = preset_value(preset, diff) if preset is not None else None
    wanted = format_real(diff.field, real) if real is not None else format_value(
        diff.node, diff.field, diff.wanted
    )
    console = "(non lu)" if diff.missing else format_value(diff.node, diff.field, diff.got)
    return Difference(label, wanted, console)


def explain_all(diffs: list[WireDifference], preset: Preset | None = None) -> list[Difference]:
    return [explain(diff, preset) for diff in diffs]
