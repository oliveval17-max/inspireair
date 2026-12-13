"""Convention de couleurs des tranches (décision du mainteneur, 13/12/2026).

Une couleur par famille, la même dans tous les presets livrés, pour qu'un
débutant retrouve une tranche d'un coup d'œil. Numéros de la palette X-Air :
1 rouge, 2 vert, 3 jaune, 4 bleu, 5 magenta, 6 cyan, 7 blanc ; +8 = inversé.
"""

from __future__ import annotations

import pytest

from inspireair.gui.library import PRESETS_ROOT
from inspireair.storage import load_preset

FAMILLES = {
    "Batterie": 1,  # rouge
    "Percussions": 9,  # rouge inversé : proche de la batterie, mais distinct
    "Claviers": 6,  # cyan
    "Voix": 5,  # magenta
    "Cuivres & Vents": 3,  # jaune
}


def couleur_attendue(preset) -> int | None:
    if preset.instrument == "Guitares":
        return 4 if preset.element == "Basse" else 2  # basse bleue, guitares vertes
    return FAMILLES.get(preset.instrument)


@pytest.mark.parametrize("path", sorted(PRESETS_ROOT.rglob("*.yaml")), ids=lambda p: p.stem)
def test_chaque_preset_suit_la_couleur_de_sa_famille(path) -> None:
    preset = load_preset(path)
    attendue = couleur_attendue(preset)
    if attendue is None:  # tranches utilitaires (Tranche neutre) : couleur laissée
        return
    assert preset.config is not None and preset.config.color == attendue, path.name


def test_noms_de_tranche_tiennent_sur_la_console() -> None:
    """La XR18 accepte 12 caractères par nom de tranche."""
    for path in PRESETS_ROOT.rglob("*.yaml"):
        preset = load_preset(path)
        if preset.config and preset.config.name:
            assert len(preset.config.name) <= 12, path.name
