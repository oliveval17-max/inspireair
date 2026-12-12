"""Textes traduisibles, vérifiés dans le code (sans Qt : tourne dans tous les jobs de la CI).

Chaque appel `tr(...)` reçoit un texte écrit tel quel — jamais une f-string
ni une variable, que l'outil d'extraction (pyside6-lupdate) ne saurait pas lire.
"""

from __future__ import annotations

import ast
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src" / "inspireair"


def test_tr_recoit_toujours_un_texte_litteral():
    fautes = []
    for path in SRC.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "tr":
                arg = node.args[0] if node.args else None
                literal = isinstance(arg, ast.Constant) and isinstance(arg.value, str)
                if not literal and getattr(arg, "id", None) != "FREE_KIT_NAME":
                    fautes.append(f"{path.relative_to(SRC)}:{node.lineno}")
    assert not fautes, "tr() sans texte littéral : " + ", ".join(fautes)


def test_tr_sans_traduction_rend_le_francais():
    from inspireair.i18n import tr

    assert tr("Canal cible") == "Canal cible"
    assert tr("{count} canaux").format(count=3) == "3 canaux"


def test_mots_bannis_absents_de_l_interface():
    """Vocabulaire de « Ma salle » : « jauge » banni du logiciel (décision du 12/12/2026)."""
    bannis = ("jauge", "larsen impossible")
    fautes = []
    for path in SRC.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "tr":
                arg = node.args[0] if node.args else None
                text = arg.value.lower() if isinstance(arg, ast.Constant) else ""
                fautes += [f"{path.relative_to(SRC)}:{node.lineno}" for mot in bannis if mot in text]
    assert not fautes, "Mot banni à l'écran : " + ", ".join(fautes)
