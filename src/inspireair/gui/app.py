"""Point d'entrée de l'interface graphique d'InspireAir (``inspireair-gui``).

Organisation de la GUI :
- ``theme.py``   : palette et feuille de style (QSS) ;
- ``widgets.py`` : widgets réutilisables (courbes, cartes, gros boutons) ;
- ``views/``     : une vue par fichier (accueil, section, détail) ;
- ``window.py``  : la fenêtre qui assemble les vues ;
- ``library.py`` : logique pure, sans Qt (bibliothèque, courbes, formats).

Les noms historiques restent importables depuis ce module.

Lancement : ``inspireair-gui`` (après ``pip install -e ".[gui]"``).
"""
from __future__ import annotations

import sys

from PySide6.QtCore import QLibraryInfo, QTranslator
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from inspireair.gui.library import ICON_PATH
from inspireair.gui.theme import DARK_QSS
from inspireair.gui.widgets import (
    EqCurveWidget,
    PresetCard,
    QPushButtonBig,
    TransferCurveWidget,
    WatermarkPage,
)
from inspireair.gui.window import InspireAirWindow
from inspireair.i18n import install_translation

__all__ = [
    "DARK_QSS",
    "EqCurveWidget",
    "InspireAirWindow",
    "PresetCard",
    "QPushButtonBig",
    "TransferCurveWidget",
    "WatermarkPage",
    "main",
]


def install_qt_french(app: QApplication, lang: str = "fr") -> bool:
    """Textes standard de Qt dans la langue de l'interface (OK, Afficher les détails…)."""
    translator = QTranslator(app)
    folder = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    if translator.load(f"qtbase_{lang}", folder):
        app.installTranslator(translator)
        return True
    return False


def main(argv: list[str] | None = None) -> int:
    app = QApplication(argv if argv is not None else sys.argv)
    app.setApplicationName("InspireAir")
    # Relie la fenêtre à son entrée de menu (icône correcte dans le dock, Wayland).
    app.setDesktopFileName("inspireair")
    # Langue du système (ou INSPIREAIR_LANG=en) ; français tant qu'elle n'est pas traduite.
    install_qt_french(app, install_translation(app))
    if ICON_PATH.exists():
        app.setWindowIcon(QIcon(str(ICON_PATH)))
    app.setStyleSheet(DARK_QSS)
    window = InspireAirWindow()
    window.show()
    window.autoconnect()  # dernière console connue, en arrière-plan
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
