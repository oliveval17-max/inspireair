"""Taxonomie InspireAir : sections, éléments, variantes et facettes.

Principes arrêtés en conception :
- l'arborescence porte l'usage (section -> element -> style) ;
- les variantes (kick batte/résonance) et la tessiture (voix Homme/Femme)
  sont des attributs du preset, pas des branches de menu ;
- les cas multi-canaux (kick in+out, OverHead stéréo, chœurs) utilisent
  le drapeau de paire.

Ce module est la source unique de la taxonomie : le modèle (validation),
le CLI et la GUI (panneau latéral) l'importent, rien n'est recopié ailleurs.
Sans aucune dépendance, il peut être importé par tous les autres modules.
"""

# --- Identifiants neutres (préparation de la traduction fr / en / de) -------------
#
# Les FICHIERS (presets livrés, Mes tranches, futures contributions) stockent
# des identifiants neutres : « drums », « snare-drum », « rock-punchy ». Le
# français reste la langue d'origine du code : à la lecture, l'identifiant
# redevient « Batterie », « Caisse claire », « Rock punchy » (storage.py).
# Les étiquettes anglaises et allemandes viendront s'ajouter à côté, sans
# toucher aux fichiers. Un élément porte un identifiant propre à sa section
# (« Lead » guitare = lead-guitar, « Lead » voix = lead-vocal).

SECTION_IDS: dict[str, str] = {
    "Batterie": "drums",
    "Percussions": "percussion",
    "Guitares": "guitars",
    "Claviers": "keys",
    "Cuivres & Vents": "brass-winds",
    "Voix": "vocals",
    # Hors catalogue d'instruments : tranches utilitaires (tranche neutre…).
    "Divers": "utility",
}

ELEMENT_IDS: dict[str, dict[str, str]] = {
    "Batterie": {
        "Grosse caisse": "kick-drum",
        "Caisse claire": "snare-drum",
        "Tom alto 10": "rack-tom-10",
        "Tom alto 12": "rack-tom-12",
        "Tom médium 13": "mid-tom-13",
        "Tom basse 14": "floor-tom-14",
        "Tom basse 16": "floor-tom-16",
        "Overhead": "overheads",
        "Charley": "hi-hat",
    },
    "Percussions": {
        "Rototoms": "rototoms",
        "Djembés": "djembe",
        "Bongos": "bongos",
        "Congas": "congas",
        "Woodblock": "woodblock",
        "Chimes": "chimes",
        "Shaker": "shaker",
        "Tambourine": "tambourine",
        "Cabasa": "cabasa",
        "Cajón": "cajon",
        "Cowbell": "cowbell",
    },
    "Guitares": {
        "Basse": "bass-guitar",
        "Lead": "lead-guitar",
        "Rythmique": "rhythm-guitar",
        "Acoustique (piezo)": "acoustic-guitar-piezo",
        "Acoustique (micro)": "acoustic-guitar-mic",
        "Banjo": "banjo",
        "Ukulélé": "ukulele",
    },
    "Claviers": {
        "Piano acoustique": "acoustic-piano",
        "Piano électrique": "electric-piano",
        "Orgue": "organ",
        "Synthés": "synth",
        "Clavier polyvalent": "all-round-keyboard",
    },
    "Cuivres & Vents": {
        "Trompette": "trumpet",
        "Trombone": "trombone",
        "Saxophone": "saxophone",
        "Harmonica": "harmonica",
    },
    "Voix": {"Lead": "lead-vocal", "Backing": "backing-vocal", "Chœurs": "choir"},
    "Divers": {"Tranche neutre": "neutral-strip"},
}

VARIANT_IDS: dict[str, str] = {
    "Micro unique": "single-mic",
    "Batte": "beater-side",
    "Résonance": "resonant-head",
    "Top": "top",
    "Top+Bottom": "top-bottom",
    "Mono": "mono",
    "Paire A-B": "spaced-pair-ab",
    "RAZ": "reset",
    # Un preset de voix par micro (décision du 13/12/2026) : le micro est la variante.
    "Micro e835": "mic-e835",
    "Micro SM58": "mic-sm58",
    "Micro e945": "mic-e945",
    "DI simulation d'ampli": "di-amp-sim",
}

TESSITURE_IDS: dict[str, str] = {"Homme": "male", "Femme": "female"}

STYLE_IDS: dict[str, str] = {
    # « Standard » : la base de la base — points de départ neutres, affinés à
    # l'oreille (décision du 13/12/2026). Les autres styles viendront de vrais
    # réglages d'amis musiciens ; ils restent connus pour les fichiers existants.
    "Standard": "standard",
    "Rock punchy": "rock-punchy",
    "Funk sec": "funk-dry",
    "Jazz ouvert": "jazz-open",
    "Disco mat": "disco-matte",
    "Acoustique naturel": "acoustic-natural",
    "Pop moderne": "modern-pop",
    "Métal": "metal",
    "Blues": "blues",
    "Néo-soul": "neo-soul",
    "Utilitaire": "utility",
    "Ma balance": "my-mix",
    "Balance capturée": "captured-mix",
}

SECTIONS: dict[str, list[str]] = {
    section: list(elements) for section, elements in ELEMENT_IDS.items()
}
"""Section -> éléments, en français (langue d'origine), dans l'ordre d'affichage."""

SECTION_NAMES: list[str] = list(SECTIONS)
"""Ordre d'affichage des sections (panneau latéral de la GUI)."""

VARIANTS: dict[str, list[str]] = {
    "Grosse caisse": ["Micro unique", "Batte", "Résonance"],
    "Caisse claire": ["Top", "Top+Bottom"],
    "Overhead": ["Mono", "Paire A-B"],
}

TESSITURES = tuple(TESSITURE_IDS)

STYLES = [label for label in STYLE_IDS if label not in ("Utilitaire", "Ma balance", "Balance capturée")]

PAIR_ELEMENTS = {"Overhead", "Chœurs"}


# --- Conversion identifiant <-> libellé français -------------------------------------

def _reverse(table: dict[str, str]) -> dict[str, str]:
    return {identifier: label for label, identifier in table.items()}


_SECTION_LABELS = _reverse(SECTION_IDS)
_VARIANT_LABELS = _reverse(VARIANT_IDS)
_TESSITURE_LABELS = _reverse(TESSITURE_IDS)
_STYLE_LABELS = _reverse(STYLE_IDS)


def section_label(value: str) -> str:
    """« drums » -> « Batterie » ; un libellé (ancien fichier) ou texte libre est rendu tel quel."""
    return _SECTION_LABELS.get(value, value)


def element_label(section: str, value: str) -> str:
    return _reverse(ELEMENT_IDS.get(section_label(section), {})).get(value, value)


def to_ids(data: dict) -> dict:
    """Champs de taxonomie d'un preset -> identifiants neutres (écriture des fichiers).

    Un texte hors taxonomie (style personnel, section « Capture »…) est gardé tel quel.
    """
    out = dict(data)
    section = section_label(str(data.get("instrument", "")))
    if data.get("instrument"):
        out["instrument"] = SECTION_IDS.get(section, data["instrument"])
    if data.get("element"):
        out["element"] = ELEMENT_IDS.get(section, {}).get(data["element"], data["element"])
    for key, table in (("variant", VARIANT_IDS), ("tessiture", TESSITURE_IDS), ("style", STYLE_IDS)):
        if data.get(key):
            out[key] = table.get(data[key], data[key])
    return out


def from_ids(data: dict) -> dict:
    """Identifiants neutres -> libellés français (lecture des fichiers ; anciens fichiers acceptés)."""
    out = dict(data)
    if data.get("instrument"):
        out["instrument"] = section_label(str(data["instrument"]))
    if data.get("element"):
        out["element"] = element_label(out.get("instrument", ""), str(data["element"]))
    for key, labels in (("variant", _VARIANT_LABELS), ("tessiture", _TESSITURE_LABELS),
                        ("style", _STYLE_LABELS)):
        if data.get(key):
            out[key] = labels.get(str(data[key]), data[key])
    return out
