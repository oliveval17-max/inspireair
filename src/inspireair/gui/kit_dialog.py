"""Dialogue « Kit complet » : un élément par ligne, son canal cible, un seul envoi.

Le dialogue ne parle pas à la console : il présente le kit, associe les
canaux d'après les noms lus sur la console (modifiable à la main), signale
les noms qui ne collent pas, et émet push_requested / undo_requested. La
fenêtre (gui/actions.py) confirme et envoie via le contrôleur.
"""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from inspireair.gui.theme import MUTED
from inspireair.kit import KitInfo, auto_assign, name_matches
from inspireair.model import Preset

WARN = "#f59e0b"


def element_label(preset: Preset) -> str:
    return " · ".join(part for part in (preset.element, preset.variant or "") if part)


class KitDialog(QDialog):
    push_requested = Signal()
    undo_requested = Signal()

    def __init__(
        self,
        kits: list[KitInfo],
        channels: list[tuple[str, int]],
        channel_text,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Kit complet")
        self.setMinimumWidth(560)
        self.kits = kits
        self._channels = channels  # [(libellé par défaut, canal)]
        self._channel_text = channel_text  # canal, noms -> « 12 · Lead Guitar »
        self.names: dict[int, str] = {}
        self.rows: list[tuple[Preset, QCheckBox, QComboBox, QLabel]] = []

        layout = QVBoxLayout(self)
        top = QHBoxLayout()
        top.addWidget(QLabel("Kit :"))
        self.kit_combo = QComboBox()
        for kit in kits:
            self.kit_combo.addItem(kit.name)
        self.kit_combo.currentIndexChanged.connect(self._load_kit)
        top.addWidget(self.kit_combo, stretch=1)
        layout.addLayout(top)
        self.kit_notes = QLabel("")
        self.kit_notes.setWordWrap(True)
        self.kit_notes.setStyleSheet(f"color: {MUTED};")
        layout.addWidget(self.kit_notes)

        self.grid_host = QWidget()
        self.grid = QGridLayout(self.grid_host)
        self.grid.setContentsMargins(0, 6, 0, 6)
        self.grid.setColumnStretch(1, 1)
        layout.addWidget(self.grid_host)

        assoc = QHBoxLayout()
        self.assoc_button = QPushButton("Associer d'après les noms de la console")
        self.assoc_button.clicked.connect(self.auto_associate)
        assoc.addWidget(self.assoc_button)
        assoc.addStretch(1)
        layout.addLayout(assoc)

        self.status = QLabel("")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

        buttons = QHBoxLayout()
        self.undo_button = QPushButton("Annuler le kit")
        self.undo_button.setObjectName("MesTranches")
        self.undo_button.setToolTip("Remet tous les canaux du dernier kit comme avant son envoi.")
        self.undo_button.clicked.connect(self.undo_requested)
        buttons.addWidget(self.undo_button)
        buttons.addStretch(1)
        close = QPushButton("Fermer")
        close.clicked.connect(self.reject)
        self.push_button = QPushButton("Pousser le kit")
        self.push_button.setDefault(True)
        self.push_button.clicked.connect(self.push_requested)
        buttons.addWidget(close)
        buttons.addWidget(self.push_button)
        layout.addLayout(buttons)

        if kits:
            self._load_kit(0)

    # --- Contenu ----------------------------------------------------------------
    @property
    def kit(self) -> KitInfo:
        return self.kits[self.kit_combo.currentIndex()]

    def _load_kit(self, _index: int = 0) -> None:
        for preset, check, combo, warn in self.rows:
            for widget in (check, combo, warn):
                self.grid.removeWidget(widget)
                widget.deleteLater()
        self.rows.clear()
        self.kit_notes.setText(self.kit.notes)
        for row, (channel, preset) in enumerate(self.kit.plan):
            check = QCheckBox(element_label(preset))
            check.setChecked(True)
            combo = QComboBox()
            for label, value in self._channels:
                combo.addItem(label, value)
            combo.setCurrentIndex(max(0, combo.findData(channel)))
            warn = QLabel("")
            warn.setStyleSheet(f"color: {WARN};")
            combo.currentIndexChanged.connect(self.refresh_warnings)
            check.toggled.connect(self.refresh_warnings)
            self.grid.addWidget(check, row, 0)
            self.grid.addWidget(combo, row, 1)
            self.grid.addWidget(warn, row, 2)
            self.rows.append((preset, check, combo, warn))
        self.set_names(self.names, associate=bool(self.names))

    def set_names(self, names: dict[int, str], *, associate: bool = False) -> None:
        """Noms lus sur la console : libellés des canaux, puis association éventuelle."""
        self.names = dict(names)
        for _, _, combo, _ in self.rows:
            for index in range(combo.count()):
                combo.setItemText(index, self._channel_text(int(combo.itemData(index)), self.names))
        if associate:
            self.auto_associate()
        self.refresh_warnings()

    def auto_associate(self) -> None:
        presets = [preset for preset, *_ in self.rows]
        current = [self.channel_of(row) for row in range(len(self.rows))]
        for row, channel in enumerate(auto_assign(presets, self.names, current)):
            combo = self.rows[row][2]
            combo.setCurrentIndex(max(0, combo.findData(channel)))
        if self.names:
            self.status.setText("Canaux associés d'après les noms de la console : vérifiez avant d'envoyer.")

    def channel_of(self, row: int) -> int:
        return int(self.rows[row][2].currentData())

    # --- Lecture par la fenêtre --------------------------------------------------
    def plan(self) -> list[tuple[int, Preset]]:
        return [
            (self.channel_of(row), preset)
            for row, (preset, check, _, _) in enumerate(self.rows)
            if check.isChecked()
        ]

    def mismatches(self) -> list[tuple[Preset, int]]:
        """Éléments cochés dont le canal porte un nom qui ne leur ressemble pas."""
        out = []
        for channel, preset in self.plan():
            name = self.names.get(channel, "")
            if name and not name_matches(preset, name):
                out.append((preset, channel))
        return out

    def duplicates(self) -> list[int]:
        channels = [channel for channel, _ in self.plan()]
        return sorted({channel for channel in channels if channels.count(channel) > 1})

    def refresh_warnings(self, *_args) -> None:
        bad = {(id(preset), channel) for preset, channel in self.mismatches()}
        dup = set(self.duplicates())
        for row, (preset, check, combo, warn) in enumerate(self.rows):
            channel = self.channel_of(row)
            combo.setEnabled(check.isChecked())
            if not check.isChecked():
                warn.setText("")
            elif channel in dup:
                warn.setText("⚠ canal en double")
            elif (id(preset), channel) in bad:
                warn.setText("⚠ nom différent")
                warn.setToolTip(
                    f"Le canal s'appelle « {self.names.get(channel, '')} » sur la console : "
                    f"est-ce bien {element_label(preset)} ?"
                )
            else:
                warn.setText("")
                warn.setToolTip("")
        self.push_button.setEnabled(self._can_push and bool(self.plan()) and not dup)

    _can_push = False

    def set_console_ready(self, ready: bool, can_undo: bool) -> None:
        self._can_push = ready
        self.undo_button.setEnabled(ready and can_undo)
        self.assoc_button.setEnabled(bool(self.names))
        self.refresh_warnings()
        if not ready:
            self.push_button.setToolTip("Connectez d'abord la console.")
        else:
            self.push_button.setToolTip("Envoie tous les éléments cochés, chacun sur son canal.")

    def show_status(self, text: str) -> None:
        self.status.setText(text)

