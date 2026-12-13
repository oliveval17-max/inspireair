"""Kit complet : appliquer une cohérence globale sur plusieurs tranches.

Un fichier kit liste des entrées canal -> preset ; chaque canal est
sauvegardé (undo) juste avant son push, chaque élément reste modifiable
séparément. Chemins de presets relatifs au fichier kit.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import yaml

from .i18n import tr
from .model import Preset
from .storage import load_preset

KITS_ROOT = Path(__file__).parent / "kits"


def load_kit(path: Path) -> list[tuple[int, Preset]]:
    data: Any = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("entries"), list) or not data["entries"]:
        raise ValueError(f"kit illisible (clée 'entries' attendue, non vide) : {path}")
    base = Path(path).parent
    plan: list[tuple[int, Preset]] = []
    for entry in data["entries"]:
        try:
            channel = int(entry["channel"])
            preset_path = str(entry["preset"])
        except (KeyError, TypeError):
            raise ValueError(
                f"entrée kit invalide (clés 'channel' et 'preset' attendues) dans {path}"
            ) from None
        if not 1 <= channel <= 18:
            raise ValueError(f"canal {channel} hors plage 1-18 dans {path}")
        preset = load_preset(base / preset_path)
        plan.append((channel, preset))
    return plan


# --- Kits livrés (GUI) ----------------------------------------------------------


@dataclass
class KitInfo:
    path: Path | None
    name: str
    notes: str
    plan: list[tuple[int, Preset]]
    free: bool = False  # « Kit libre » : aucun élément imposé, tous les styles

    @property
    def sections(self) -> set[str]:
        return {preset.instrument for _, preset in self.plan}

    @property
    def style(self) -> str | None:
        """Le style du kit s'il est homogène (Standard), sinon None (styles mêlés)."""
        styles = {preset.style for _, preset in self.plan if preset.instrument != "Divers"}
        return styles.pop() if len(styles) == 1 and not self.free else None


FREE_KIT_NAME = "Kit libre — tous les styles de la bibliothèque"
tr("Kit libre — tous les styles de la bibliothèque")  # repère pour lupdate


def free_kit() -> KitInfo:
    return KitInfo(
        None,
        tr(FREE_KIT_NAME),
        tr(
            "Aucun élément imposé : choisissez, canal par canal, n'importe quel élément "
            "de la bibliothèque, tous styles confondus (ex. grosse caisse et caisse "
            "claire de deux styles différents dans le même kit)."
        ),
        [],
        free=True,
    )


# --- Paires stéréo : « OH G/D » -> « OH G » + « OH D » -----------------------------

PAIR_SIDES = (("G/D", "G", "D"), ("L/R", "L", "R"))


def split_pair(preset: Preset) -> tuple[Preset, Preset] | None:
    """Un preset de paire (nom « OH G/D ») en deux tranches nommées « OH G » et « OH D »."""
    name = preset.config.name if preset.config and preset.config.name else ""
    for both, left, right in PAIR_SIDES:
        if name.endswith(both):
            stem = name[: -len(both)]
            return tuple(  # type: ignore[return-value]
                replace(preset, config=replace(preset.config, name=f"{stem}{side}"))
                for side in (left, right)
            )
    return None


def expand_pairs(presets: list[Preset]) -> list[Preset]:
    """Remplace chaque preset de paire par ses deux côtés (pour les menus)."""
    out: list[Preset] = []
    for preset in presets:
        sides = split_pair(preset)
        out.extend(sides if sides else (preset,))
    return out


def expand_kit_plan(plan: list[tuple[int, Preset]]) -> list[tuple[int, Preset]]:
    """Dans un kit, un preset de paire posé deux fois devient côté gauche puis droit."""
    seen: dict[str, int] = {}
    out: list[tuple[int, Preset]] = []
    for channel, preset in plan:
        sides = split_pair(preset)
        if sides is None:
            out.append((channel, preset))
            continue
        key = preset.config.name
        count = seen.get(key, 0)
        if count >= 2:
            raise ValueError(
                tr(
                    "Le preset de paire « {name} » est posé trois fois dans le kit : une paire "
                    "n'a que deux côtés (gauche puis droit). Retirez la ligne en trop."
                ).format(name=key)
            )
        seen[key] = count + 1
        out.append((channel, sides[count]))
    return out


def load_kit_info(path: Path) -> KitInfo:
    data: Any = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    name = str(data.get("name") or Path(path).stem) if isinstance(data, dict) else Path(path).stem
    notes = str(data.get("notes") or "").strip() if isinstance(data, dict) else ""
    return KitInfo(Path(path), name, notes, load_kit(path))


def list_kits(root: Path = KITS_ROOT, section: str | None = None) -> list[KitInfo]:
    """Kits lisibles du dossier (les fichiers invalides sont ignorés), par nom."""
    kits: list[KitInfo] = []
    for path in sorted(Path(root).glob("*.yaml")):
        try:
            kit = load_kit_info(path)
        except (ValueError, OSError, yaml.YAMLError):
            continue
        if section is None or section in kit.sections:
            kits.append(kit)
    return sorted(kits, key=lambda kit: kit.name)


# --- Association élément -> canal d'après les noms de la console -----------------

# Familles d'éléments et façons courantes de les nommer sur une console.
VOCAL = ("vox", "voix", "chant", "voc", "vocal", "vocals")
GUITAR = ("gtr", "guitar", "guitare", "guit", "gt")
CHORUS = ("choeur", "choeurs", "chorus", "choir", "bv", "backing", "backs")


@dataclass(frozen=True)
class Family:
    """Façons courantes de nommer un élément sur une console.

    `section` limite la famille à une section (None = toutes) ; `aliases` :
    mots qui désignent la famille ; `distinct` : mots qui départagent deux
    éléments d'une même famille (rythmique / lead) ; `exclude` : mots qui
    l'écartent (« Bass Drum » n'est pas une basse, « Lead Guitar » pas une voix).
    """

    section: str | None
    key: str
    aliases: tuple[str, ...]
    distinct: tuple[str, ...] = ()
    exclude: tuple[str, ...] = ()


FAMILIES: list[Family] = [
    Family("Guitares", "basse", ("bass", "basse", "bg"), exclude=("drum", "kick")),
    Family("Guitares", "rythmique", GUITAR,
           distinct=("rhy", "rythm", "rhythm", "rythmique", "rhythmique", "rtm", "rhytm")),
    Family("Guitares", "lead", GUITAR, distinct=("lead", "solo", "ld")),
    Family("Claviers", "", ("keys", "key", "keyboard", "keyboards", "kbd", "kybd", "kb",
                            "clavier", "claviers", "synth", "synthe", "piano", "pno",
                            "orgue", "organ", "pad", "pads")),
    Family("Percussions", "rototoms", ("roto", "rototom", "rototoms", "perc", "percu",
                                       "percus", "percussion", "percussions")),
    Family(None, "grosse caisse", ("kick", "kik", "bd", "gc", "bassdrum", "grossecaisse")),
    Family(None, "caisse claire", ("snare", "sn", "sd", "cc", "caisseclaire", "claire")),
    Family(None, "charley", ("hh", "hihat", "hat", "charley", "charleston", "chh")),
    Family(None, "tom", ("tom", "tm", "floor")),
    Family(None, "overhead", ("oh", "ovh", "overhd", "overhead", "overheads", "cymb",
                              "cymbale", "cymbales")),
    Family("Voix", "choeurs", VOCAL + CHORUS, distinct=CHORUS),
    Family("Voix", "lead", VOCAL, distinct=("lead", "lv", "main"),
           exclude=GUITAR + CHORUS),
]

MATCH_THRESHOLD = 50


def _tokens(text: str) -> list[str]:
    """« Tom12 / OH G-D » -> ['tom', '12', 'oh', 'g', 'd'] (sans accents, minuscules)."""
    text = (text or "").replace("œ", "oe").replace("Œ", "Oe").replace("æ", "ae").replace("Æ", "Ae")
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    out: list[str] = []
    for raw in "".join(c.lower() if c.isalnum() else " " for c in ascii_text).split():
        word = ""
        for char in raw:  # « tom12 » -> « tom », « 12 »
            if word and char.isdigit() != word[-1].isdigit():
                out.append(word)
                word = ""
            word += char
        out.append(word)
    return out


def _digits(text: str) -> set[str]:
    return {token for token in _tokens(text) if token.isdigit()}


def _family(preset: Preset) -> Family | None:
    element = " ".join(_tokens(preset.element))
    for family in FAMILIES:
        if family.section not in (None, preset.instrument):
            continue
        if family.key in element:
            return family
    return None


def match_score(preset: Preset, channel_name: str) -> int:
    """0-100 : à quel point ce nom de tranche ressemble à cet élément du kit."""
    name_tokens = _tokens(channel_name)
    if not name_tokens:
        return 0
    label = preset.config.name if preset.config and preset.config.name else ""
    if label and _tokens(label) == name_tokens:
        return 100
    preset_digits = _digits(f"{preset.element} {label}")
    name_digits = {token for token in name_tokens if token.isdigit()}
    if preset_digits and name_digits and not preset_digits & name_digits:
        return 0  # Tom 14 ≠ Tom 16 : les tailles se contredisent
    family = _family(preset)
    if family is None:
        return 0
    joined = "".join(name_tokens)
    if any(word in name_tokens or (len(word) > 3 and word in joined) for word in family.exclude):
        return 0
    found = [
        alias for alias in family.aliases
        if alias in name_tokens or (len(alias) > 3 and alias in joined)
    ]
    if not found:
        return 0
    # Mots distinctifs en commun (« alto », « medium », « basse »…) : départagent
    # « Tom Alto » et « Tom Medium » quand la console n'indique pas la taille.
    family_words = set(family.aliases)
    element_words = {
        word for word in _tokens(preset.element) if not word.isdigit() and word not in family_words
    }
    bonus = 30 if preset_digits & name_digits else 0
    bonus += 20 if element_words & set(name_tokens) else 0
    bonus += 20 if set(family.distinct) & set(name_tokens) else 0
    return MATCH_THRESHOLD + bonus


def name_matches(preset: Preset, channel_name: str) -> bool:
    return match_score(preset, channel_name) >= MATCH_THRESHOLD


def auto_assign(
    presets: list[Preset], names: dict[int, str], current: list[int]
) -> list[int]:
    """Canal proposé pour chaque élément, d'après les noms lus sur la console.

    Les meilleures correspondances passent d'abord, un canal ne sert qu'une
    fois ; un élément sans correspondance garde son canal actuel.
    """
    candidates = sorted(
        (
            (match_score(preset, name), row, channel)
            for row, preset in enumerate(presets)
            for channel, name in names.items()
        ),
        key=lambda item: (-item[0], item[1], item[2]),
    )
    result: dict[int, int] = {}
    used: set[int] = set()
    for score, row, channel in candidates:
        if score < MATCH_THRESHOLD:
            break
        if row in result or channel in used:
            continue
        result[row] = channel
        used.add(channel)
    return [result.get(row, current[row]) for row in range(len(presets))]
