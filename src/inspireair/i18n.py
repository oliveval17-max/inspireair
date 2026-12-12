"""Textes traduisibles d'InspireAir (règle de la ROADMAP : « jamais de texte en dur »).

Tout texte montré à l'utilisateur passe par `tr()` :

    from inspireair.i18n import tr
    label.setText(tr("Canal cible"))
    tr("Remet {where} comme avant le dernier envoi.").format(where=...)

- Le français est la langue d'origine : sans traduction chargée, `tr()` rend
  le texte tel quel (CLI, tests, machine sans Qt).
- `pyside6-lupdate` extrait chaque `tr("…")` dans `translations/inspireair_<langue>.ts`
  (fichiers que les traducteurs remplissent, avec Qt Linguist par exemple).
- Les emplacements `{nom}` restent tels quels dans la traduction : on les
  remplit avec `.format()` APRÈS `tr()` (jamais de f-string dans `tr()`, que
  l'outil ne saurait pas extraire).
- Contexte VIDE pour `QCoreApplication.translate` : c'est là que
  pyside6-lupdate range les appels à une fonction `tr()` de module (vérifié ;
  avec un autre contexte, les traductions ne seraient jamais trouvées).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

I18N_DIR = Path(__file__).parent / "translations"
SOURCE_LANG = "fr"

_translate: Any = None


def tr(text: str) -> str:
    """Le texte dans la langue de l'utilisateur (le texte lui-même s'il n'y a pas de traduction)."""
    global _translate
    if _translate is None:
        try:
            from PySide6.QtCore import QCoreApplication

            _translate = QCoreApplication.translate
        except ImportError:  # CLI sans Qt : le français d'origine
            _translate = False
    return _translate("", text) if _translate else text


def ui_language() -> str:
    """Langue voulue : INSPIREAIR_LANG (ex. « en »), sinon celle du système."""
    forced = os.environ.get("INSPIREAIR_LANG", "").strip().lower()
    if forced:
        return forced[:2]
    try:
        from PySide6.QtCore import QLocale

        return QLocale.system().name()[:2].lower() or SOURCE_LANG
    except ImportError:
        return SOURCE_LANG


def install_translation(app: Any, lang: str | None = None, folder: Path | None = None) -> str:
    """Charge translations/inspireair_<langue>.qm s'il existe ; renvoie la langue réellement active."""
    lang = (lang or ui_language())[:2]
    if lang == SOURCE_LANG:
        return SOURCE_LANG
    from PySide6.QtCore import QTranslator

    translator = QTranslator(app)
    if translator.load(str((folder or I18N_DIR) / f"inspireair_{lang}.qm")):
        app.installTranslator(translator)
        return lang
    return SOURCE_LANG  # langue pas encore traduite : on reste en français
