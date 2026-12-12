"""Vue Section : les cartes de presets d'une section, et « Mes tranches »."""
from __future__ import annotations

from functools import partial
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from inspireair.gui.library import (
    personal_root,
    scan_personal_library,
)
from inspireair.gui.library import preset_title as _preset_title
from inspireair.gui.theme import (
    MUTED,
)
from inspireair.gui.widgets import (
    EqCurveWidget,
    PresetCard,
    WatermarkPage,
    clear_layout,
)
from inspireair.i18n import tr
from inspireair.kit import list_kits


class SectionViewMixin:
    """Page section (PAGE_SECTION), partagée avec « Mes tranches »."""

    def _build_section_page(self) -> QWidget:
        # Retour utilisateur : la section Batterie dépassait l'écran sans
        # ascenseur — comme la page détail, la page section est défilable.
        outer = QWidget()
        page = WatermarkPage()
        self.section_layout = QVBoxLayout(page)
        self.section_layout.setContentsMargins(8, 8, 8, 8)
        self.section_layout.setSpacing(12)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(page)
        outer_layout = QVBoxLayout(outer)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addWidget(scroll)
        return outer

    # --- Fabrique de cartes ---------------------------------------------------
    def _make_card(self, section: str, path: Path, preset) -> PresetCard:
        subtitle = " · ".join(
            part for part in (
                preset.element,
                preset.variant or "",
                preset.tessiture or "",
                preset.style,
            ) if part
        )
        # Mode Pro : les notes pédagogiques cèdent la place — cartes sèches.
        notes = "" if self.mode == "pro" else (preset.notes or "")
        # Mini-courbe d'EQ si la tranche en a une (EQ ou HPF actif).
        curve = None
        if preset.eq or (preset.hpf is not None and preset.hpf.on):
            curve = EqCurveWidget(preset)
        title = _preset_title(path, preset)
        return PresetCard(
            title, subtitle, notes,
            lambda p=path, pr=preset, t=title: self.open_detail(section, p, pr, t),
            curve_widget=curve,
        )

    # --- Vue « Mes tranches » (milestone 1.3, acté) --------------------------
    def open_personal(self) -> None:
        """La bibliothèque personnelle, même taxonomie, hors dépôt."""
        self._last_view = ("personal",)
        self._current_section = ""
        self.set_breadcrumb([(tr("Accueil"), self._go_home), (tr("Mes tranches"), None)])
        self.nav.blockSignals(True)
        self.nav.setCurrentRow(-1)
        self.nav.blockSignals(False)

        clear_layout(self.section_layout)

        title = QLabel(tr("Mes tranches"))
        title.setObjectName("Title")
        self.section_layout.addWidget(title)

        library = scan_personal_library()
        total = sum(len(v) for v in library.values())
        if total == 0:
            empty = QLabel(
                tr(
                    "Aucune tranche sauvegardée pour l'instant.\n\n"
                    "Pour y ranger un réglage de la console : connectez-la, choisissez le "
                    "canal cible, puis cliquez sur « Aspirer… ». Vos tranches restent hors "
                    "dépôt, dans :\n{folder}\n\n"
                    "Les standards InspireAir ne sont jamais pollués par vos essais — "
                    "et vos tranches gardent leur propre espace."
                ).format(folder=personal_root())
            )
            empty.setWordWrap(True)
            empty.setStyleSheet(f"color: {MUTED};")
            self.section_layout.addWidget(empty)
        else:
            for section, presets in library.items():
                if not presets:
                    continue
                head = QLabel(section)
                head.setObjectName("H2")
                self.section_layout.addWidget(head)
                for path, preset in presets:
                    self.section_layout.addWidget(self._make_card(section, path, preset))
        self.section_layout.addStretch(1)
        self.stack.setCurrentIndex(self.PAGE_SECTION)

    def open_section(self, section: str) -> None:
        self._current_section = section
        self.set_breadcrumb([(tr("Accueil"), self._go_home), (section, None)])
        self.nav.blockSignals(True)
        rows = [self.nav.item(i).text() for i in range(self.nav.count())]
        self.nav.setCurrentRow(rows.index(section) if section in rows else 0)
        self.nav.blockSignals(False)

        clear_layout(self.section_layout)

        title = QLabel(section)
        title.setObjectName("Title")
        header = QHBoxLayout()
        header.addWidget(title)
        header.addStretch(1)
        self.kit_button = None
        if list_kits(section=section):
            self.kit_button = QPushButton(tr("Kit complet…"))
            self.kit_button.setObjectName("MesTranches")
            self.kit_button.setCursor(Qt.CursorShape.PointingHandCursor)
            self.kit_button.setToolTip(
                tr(
                    "Pousser plusieurs éléments d'un coup, chacun sur son canal "
                    "(associés d'après les noms de la console)."
                )
            )
            self.kit_button.clicked.connect(partial(self.open_kit_dialog, section))
            header.addWidget(self.kit_button)
        self.section_layout.addLayout(header)
        presets = self.library.get(section, [])
        if not presets:
            empty = QLabel(tr("Aucun preset dans cette section pour l'instant — ça vient !"))
            empty.setStyleSheet(f"color: {MUTED};")
            self.section_layout.addWidget(empty)
        self._last_view = ("section", section)
        for path, preset in presets:
            self.section_layout.addWidget(self._make_card(section, path, preset))
        self.section_layout.addStretch(1)
        self.stack.setCurrentIndex(self.PAGE_SECTION)
