"""Identifiants neutres de la taxonomie (préparation de la traduction fr / en / de).

Les fichiers stockent « drums / snare-drum / rock-punchy » ; le programme
affiche « Batterie / Caisse claire / Rock punchy ». Les anciens fichiers en
français restent lisibles.
"""

from __future__ import annotations

from pathlib import Path

import yaml

from inspireair.gui.library import PRESETS_ROOT
from inspireair.storage import load_preset, load_raw, save_preset
from inspireair.taxonomy import (
    ELEMENT_IDS,
    SECTION_IDS,
    SECTIONS,
    STYLE_IDS,
    TESSITURE_IDS,
    VARIANT_IDS,
    from_ids,
    to_ids,
)

IDENTIFIER = set("abcdefghijklmnopqrstuvwxyz0123456789-")


def test_identifiants_uniques_et_bien_formes() -> None:
    tables = [SECTION_IDS, VARIANT_IDS, TESSITURE_IDS, STYLE_IDS, *ELEMENT_IDS.values()]
    for table in tables:
        assert len(set(table.values())) == len(table)
        for identifier in table.values():
            assert identifier and set(identifier) <= IDENTIFIER, identifier
    all_elements = [i for table in ELEMENT_IDS.values() for i in table.values()]
    assert len(set(all_elements)) == len(all_elements)  # uniques toutes sections confondues
    assert set(SECTIONS) == set(SECTION_IDS) == set(ELEMENT_IDS)


def test_les_presets_livres_sont_neutres() -> None:
    """Aucun libellé français dans les champs de taxonomie des fichiers livrés."""
    section_ids = set(SECTION_IDS.values())
    for path in PRESETS_ROOT.rglob("*.yaml"):
        raw = load_raw(path)
        assert raw["instrument"] in section_ids, path
        assert raw["element"] in {i for t in ELEMENT_IDS.values() for i in t.values()}, path
        assert raw["style"] in STYLE_IDS.values(), path
        for key, table in (("variant", VARIANT_IDS), ("tessiture", TESSITURE_IDS)):
            if raw.get(key):
                assert raw[key] in table.values(), (path, key)


def test_le_programme_voit_toujours_du_francais() -> None:
    preset = load_preset(PRESETS_ROOT / "voix" / "lead-femme-sm58-standard.yaml")
    assert (preset.instrument, preset.element, preset.variant, preset.tessiture, preset.style) == (
        "Voix", "Lead", "Micro SM58", "Femme", "Standard",
    )


def test_aller_retour_et_texte_libre(tmp_path: Path) -> None:
    preset = load_preset(PRESETS_ROOT / "batterie" / "caisse-claire-top-standard.yaml")
    preset.style = "Soirée jazz du jeudi"  # style personnel : gardé tel quel
    path = save_preset(preset, tmp_path / "ma-caisse.yaml")
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert (raw["instrument"], raw["element"], raw["variant"]) == ("drums", "snare-drum", "top")
    assert raw["style"] == "Soirée jazz du jeudi"
    again = load_preset(path)
    assert (again.instrument, again.element, again.style) == (
        "Batterie", "Caisse claire", "Soirée jazz du jeudi",
    )


def test_ancien_fichier_en_francais_toujours_lisible(tmp_path: Path) -> None:
    """Les « Mes tranches » enregistrées avant ce changement restent lisibles."""
    old = tmp_path / "ancienne.yaml"
    old.write_text(
        "instrument: Guitares\nelement: Lead\nstyle: Ma balance\ntessiture: Homme\n",
        encoding="utf-8",
    )
    preset = load_preset(old)
    assert (preset.instrument, preset.element, preset.style) == ("Guitares", "Lead", "Ma balance")


def test_meme_libelle_deux_sections() -> None:
    """« Lead » guitare et « Lead » voix ont des identifiants différents."""
    guitar = to_ids({"instrument": "Guitares", "element": "Lead", "style": "Rock punchy"})
    voice = to_ids({"instrument": "Voix", "element": "Lead", "style": "Rock punchy"})
    assert (guitar["element"], voice["element"]) == ("lead-guitar", "lead-vocal")
    assert from_ids(guitar)["element"] == from_ids(voice)["element"] == "Lead"


def test_section_hors_taxonomie_gardee() -> None:
    data = {"instrument": "Capture", "element": "Canal 3", "style": "Balance capturée"}
    assert to_ids(data)["instrument"] == "Capture" and to_ids(data)["element"] == "Canal 3"
    assert from_ids(to_ids(data)) == data
