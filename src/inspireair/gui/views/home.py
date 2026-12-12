"""Vue Accueil : bienvenue, carte « Ma salle », raccourcis vers les sections."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from inspireair.gui.library import (
    SECTIONS,
)
from inspireair.gui.theme import (
    MUTED,
)
from inspireair.gui.widgets import (
    PresetCard,
    WatermarkPage,
)
from inspireair.i18n import tr


class HomeViewMixin:
    """Page d'accueil de la fenêtre (PAGE_HOME)."""

    def _build_home_page(self) -> QWidget:
        page = WatermarkPage()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(14)

        title = QLabel(tr("Bienvenue dans InspireAir"))
        title.setObjectName("Title")
        tagline = QLabel(
            tr(
                "Bibliothèque de tranches standards pour X-Air / XR18 — "
                "organisée Instrument → Élément → Style."
            )
        )
        tagline.setObjectName("Tagline")
        tagline.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(tagline)

        room = QFrame()
        room.setObjectName("CardPlaceholder")
        room_layout = QVBoxLayout(room)
        room_title = QLabel(tr("Ma salle"))
        room_title.setObjectName("H2")
        room_text = QLabel(
            tr(
                "Jauge d'environnement acoustique (profil anti-larsen) — à venir. "
                "Stade 1 : manuel, stade 2 : analyse USB, stade 3 : ring-out."
            )
        )
        room_text.setWordWrap(True)
        room_text.setStyleSheet(f"color: {MUTED};")
        room_layout.addWidget(room_title)
        room_layout.addWidget(room_text)
        layout.addWidget(room)

        layout.addWidget(QLabel(tr("Choisissez une section dans le panneau latéral :")))
        chips = QHBoxLayout()
        chips.setSpacing(8)
        for section in SECTIONS:
            count = len(self.library.get(section, []))
            chip = PresetCard(section, (tr("1 preset") if count == 1 else tr("{count} presets").format(count=count)), "", 
                              lambda s=section: self.open_section(s))
            chip.setFixedHeight(64)
            chips.addWidget(chip)
        layout.addLayout(chips)
        layout.addStretch(1)
        return page
