"""Dialogue « Console » : rechercher la XR18 sur le réseau ou saisir son IP."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
)

from inspireair.client import ConsoleInfo
from inspireair.gui.console import ConsoleController
from inspireair.gui.theme import MUTED
from inspireair.i18n import tr


class ConnectDialog(QDialog):
    """Choix de la console : bouton Rechercher, ou adresse IP tapée à la main."""

    def __init__(self, controller: ConsoleController, host: str = "", parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Connexion à la console"))
        self.setMinimumWidth(420)
        self._controller = controller

        layout = QVBoxLayout(self)
        intro = QLabel(
            tr(
                "L'ordinateur et la console doivent être sur le même réseau. "
                "Cliquez sur « Rechercher », ou tapez l'adresse IP affichée dans "
                "X-Air Edit (menu Setup › Network).\n\n"
                "X-Air Edit n'est pas nécessaire. Le garder ouvert à côté est "
                "toutefois conseillé : on y voit chaque changement d'InspireAir en direct."
            )
        )
        intro.setWordWrap(True)
        intro.setStyleSheet(f"color: {MUTED};")
        layout.addWidget(intro)

        row = QHBoxLayout()
        self.host_edit = QLineEdit(host)
        self.host_edit.setPlaceholderText("ex. 192.168.1.41")
        self.search_button = QPushButton(tr("Rechercher"))
        self.search_button.clicked.connect(self.start_search)
        row.addWidget(QLabel(tr("Adresse IP :")))
        row.addWidget(self.host_edit, stretch=1)
        row.addWidget(self.search_button)
        layout.addLayout(row)

        self.results = QListWidget()
        self.results.setMaximumHeight(110)
        self.results.itemClicked.connect(self._pick)
        self.results.itemDoubleClicked.connect(lambda item: (self._pick(item), self.accept()))
        layout.addWidget(self.results)
        self.search_status = QLabel("")
        self.search_status.setStyleSheet(f"color: {MUTED};")
        layout.addWidget(self.search_status)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        cancel = QPushButton(tr("Fermer"))
        cancel.clicked.connect(self.reject)
        self.connect_button = QPushButton(tr("Connecter"))
        self.connect_button.setDefault(True)
        self.connect_button.clicked.connect(self.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(self.connect_button)
        layout.addLayout(buttons)

        controller.discovered.connect(self.show_results)

    def host(self) -> str:
        return self.host_edit.text().strip()

    def start_search(self) -> None:
        self.search_button.setEnabled(False)
        self.results.clear()
        self.search_status.setText(tr("Recherche en cours…"))
        self._controller.search()

    def show_results(self, found: list[ConsoleInfo]) -> None:
        self.search_button.setEnabled(True)
        self.results.clear()
        for info in found:
            label = info.label() + (f" — {info.name}" if info.name else "")
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, info.host)
            self.results.addItem(item)
        if not found:
            self.search_status.setText(
                tr("Aucune console trouvée. Vérifiez le réseau, ou tapez l'adresse IP.")
            )
        elif len(found) == 1:
            self.search_status.setText(tr("Console trouvée."))
            self.host_edit.setText(found[0].host)
            self.results.setCurrentRow(0)
        else:
            self.search_status.setText(
                tr("{count} consoles trouvées : choisissez-en une.").format(count=len(found))
            )

    def _pick(self, item: QListWidgetItem) -> None:
        self.host_edit.setText(str(item.data(Qt.ItemDataRole.UserRole)))
