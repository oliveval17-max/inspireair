"""Dialogue « Aspirer la tranche » : ranger le réglage lu dans Mes tranches.

La console a été lue ; l'utilisateur dit ce que c'est (section, élément,
style…) et ajoute ses notes de prise de son. Même taxonomie que les
standards, pour que « Mes tranches » se parcoure comme la bibliothèque.
"""

from __future__ import annotations

from datetime import datetime

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)

from inspireair.gui.theme import MUTED
from inspireair.model import Preset
from inspireair.taxonomy import SECTION_NAMES, SECTIONS, STYLES, TESSITURES

BLOCK_SUMMARY = {"config": "Nom/couleur", "hpf": "HPF", "eq": "EQ", "comp": "Comp", "gate": "Gate"}


def blocks_summary(preset: Preset) -> str:
    parts = []
    for block, label in BLOCK_SUMMARY.items():
        if block in preset.blocks():
            if block == "eq":
                count = len(preset.eq)
                label = f"EQ ({count} bande{'s' if count > 1 else ''})"
            parts.append(label)
    return ", ".join(parts) or "aucun réglage lu"


class GrabDialog(QDialog):
    """Champs de taxonomie et notes pour une tranche aspirée."""

    def __init__(
        self,
        captured: Preset,
        where: str,
        *,
        section: str = "",
        element: str = "",
        source: str = "",
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Aspirer la tranche")
        self.setMinimumWidth(440)
        layout = QVBoxLayout(self)

        head = QLabel(f"Réglage lu sur {where} : {blocks_summary(captured)}.")
        head.setWordWrap(True)
        layout.addWidget(head)
        hint = QLabel(
            "Rangez-le dans « Mes tranches » : il restera sur cet ordinateur, "
            "hors des standards InspireAir. Le gain d'entrée et le fader ne "
            "sont jamais aspirés."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet(f"color: {MUTED};")
        layout.addWidget(hint)

        form = QFormLayout()
        self.section_combo = QComboBox()
        self.section_combo.addItems(SECTION_NAMES)
        if section in SECTION_NAMES:
            self.section_combo.setCurrentText(section)
        self.element_combo = QComboBox()
        self.element_combo.setEditable(True)
        self._fill_elements()
        self.element_combo.setCurrentText(element)
        self.section_combo.currentTextChanged.connect(self._fill_elements)
        self.variant_edit = QLineEdit()
        self.variant_edit.setPlaceholderText("facultatif (ex. Top, Batte, Micro unique)")
        self.tessiture_combo = QComboBox()
        self.tessiture_combo.addItems(["", *TESSITURES])
        self.style_combo = QComboBox()
        self.style_combo.setEditable(True)
        self.style_combo.addItems(["Ma balance", *STYLES])
        self.notes_edit = QPlainTextEdit(
            f"Aspirée depuis {source or 'la console'} ({where}) le {datetime.now().astimezone():%d/%m/%Y}."
        )
        self.notes_edit.setFixedHeight(70)
        form.addRow("Section :", self.section_combo)
        form.addRow("Élément :", self.element_combo)
        form.addRow("Variante :", self.variant_edit)
        form.addRow("Tessiture :", self.tessiture_combo)
        form.addRow("Style :", self.style_combo)
        form.addRow("Notes :", self.notes_edit)
        layout.addLayout(form)

        self.error = QLabel("")
        self.error.setStyleSheet("color: #ef4444;")
        layout.addWidget(self.error)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        cancel = QPushButton("Ne pas enregistrer")
        cancel.clicked.connect(self.reject)
        save = QPushButton("Enregistrer dans Mes tranches")
        save.setDefault(True)
        save.clicked.connect(self._accept_if_valid)
        buttons.addWidget(cancel)
        buttons.addWidget(save)
        layout.addLayout(buttons)

    def _fill_elements(self, *_args) -> None:
        current = self.element_combo.currentText()
        self.element_combo.clear()
        self.element_combo.addItems(SECTIONS.get(self.section_combo.currentText(), []))
        self.element_combo.setCurrentText(current)

    def values(self) -> dict[str, str | None]:
        return {
            "instrument": self.section_combo.currentText(),
            "element": self.element_combo.currentText().strip(),
            "variant": self.variant_edit.text().strip() or None,
            "tessiture": self.tessiture_combo.currentText() or None,
            "style": self.style_combo.currentText().strip() or "Ma balance",
            "notes": self.notes_edit.toPlainText().strip() or None,
        }

    def _accept_if_valid(self) -> None:
        if not self.values()["element"]:
            self.error.setText("Indiquez au moins l'élément (ex. Caisse claire, Lead).")
            return
        self.accept()
