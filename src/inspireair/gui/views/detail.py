"""Vue Détail : un preset, ses courbes, ses valeurs et ses notes."""
from __future__ import annotations

from functools import partial
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from inspireair.gui.library import (
    comp_curve_points,
    display_path,
    format_freq,
    format_ratio,
    format_raw_processing,
    gate_curve_points,
)
from inspireair.gui.theme import (
    AZUR_LIGHT,
    MUTED,
    TEXT,
)
from inspireair.gui.widgets import (
    EqCurveWidget,
    TransferCurveWidget,
    WatermarkPage,
    clear_layout,
)
from inspireair.i18n import tr


class DetailViewMixin:
    """Page détail d'un preset (PAGE_DETAIL)."""

    def _build_detail_page(self) -> QWidget:
        page = WatermarkPage()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(8, 8, 8, 8)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QWidget()
        self.detail_layout = QVBoxLayout(inner)
        self.detail_layout.setContentsMargins(4, 4, 16, 16)
        self.detail_layout.setSpacing(10)
        scroll.setWidget(inner)
        outer.addWidget(scroll)
        return page

    def open_detail(self, section: str, path: Path, preset, title: str) -> None:
        self._last_view = ("detail", section, path, preset, title)
        self.set_breadcrumb(
            # partial et pas lambda s=section : le signal clicked transmet un
            # booléen positionnel qui écraserait la valeur par défaut de la
            # lambda (bug constaté : le crumb section restait muet).
            [
                (tr("Accueil"), self._go_home),
                (section, partial(self.open_section, section)),
                (title, None),
            ]
        )
        clear_layout(self.detail_layout)

        head = QLabel(title)
        head.setObjectName("Title")
        self.detail_layout.addWidget(head)
        meta = " · ".join(
            part for part in (
                preset.instrument, preset.element, preset.variant or "",
                preset.tessiture or "", preset.style,
            ) if part
        )
        meta_label = QLabel(meta)
        meta_label.setStyleSheet(f"color: {MUTED};")
        self.detail_layout.addWidget(meta_label)
        # Mode Pro (acté) : choix des blocs envoyés par « Pousser ».
        self.block_checks = {}
        if self.mode == "pro":
            self.detail_layout.addWidget(self.build_block_checks(preset))

        # Courbes pédagogiques (milestone 1.3, acté) — visibles dans les deux
        # modes : ce sont des visualisations de données, pas des explications.
        if preset.eq or (preset.hpf is not None and preset.hpf.on):
            self.detail_layout.addWidget(QLabel(tr("Courbe d'égalisation :")))
            self.detail_layout.addWidget(EqCurveWidget(preset, width=420, height=140, big=True))
        if preset.comp is not None and preset.comp.on:
            self.detail_layout.addWidget(QLabel(tr("Courbe de transfert du compresseur :")))
            self.detail_layout.addWidget(TransferCurveWidget(comp_curve_points(preset.comp), AZUR_LIGHT))
        if preset.gate is not None and preset.gate.on:
            self.detail_layout.addWidget(QLabel(tr("Couloir du gate (fermé = entrée − plage) :")))
            self.detail_layout.addWidget(TransferCurveWidget(gate_curve_points(preset.gate), "#a78bfa"))

        if self.mode == "pro":
            # Données brutes, mêmes valeurs que le YAML, sans explications.
            self.detail_layout.addWidget(QLabel(tr("Valeurs de réglage :")))
            raw = QLabel("\n".join(format_raw_processing(preset)))
            raw.setWordWrap(True)
            raw.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            raw.setStyleSheet(f"font-family: monospace; color: {TEXT}; font-size: 13px;")
            self.detail_layout.addWidget(raw)
        else:
            self.detail_layout.addWidget(QLabel(tr("Traitement de la tranche :")))
            lines = []
            if preset.hpf is not None:  # absent ≠ désactivé (comme le gate et le comp)
                lines.append(
                    tr("• HPF : ON, {freq}").format(freq=format_freq(preset.hpf.freq))
                    if preset.hpf.on
                    else tr("• HPF : OFF")
                )
            if preset.gate is not None:
                lines.append(
                    tr("• Gate : ON, seuil {thr} dB").format(thr=preset.gate.thr)
                    if preset.gate.on
                    else tr("• Gate : OFF")
                )
            if preset.eq:
                bands = []
                for band in preset.eq:
                    sign = "+" if band.gain >= 0 else "−"
                    bands.append(f"{band.type} {format_freq(band.freq)} {sign}{abs(band.gain):g} dB (Q {band.q:g})")
                text = "  |  ".join(bands)
                lines.append(
                    tr("• EQ : OFF ({bands})").format(bands=text)
                    if preset.eq_on is False
                    else tr("• EQ : {bands}").format(bands=text)
                )
            if preset.comp is not None:
                lines.append(
                    tr("• Compresseur : ON, seuil {thr} dB, ratio {ratio}").format(
                        thr=preset.comp.thr, ratio=format_ratio(preset.comp.ratio)
                    )
                    if preset.comp.on
                    else tr("• Compresseur : OFF")
                )
            for line in lines:
                label = QLabel(line)
                label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
                self.detail_layout.addWidget(label)

            if preset.notes:
                self.detail_layout.addWidget(QLabel(tr("Notes de prise de son :")))
                notes = QLabel(preset.notes)
                notes.setWordWrap(True)
                self.detail_layout.addWidget(notes)

        self.detail_layout.addWidget(QLabel(tr("Fichier : {path}").format(path=display_path(path))))
        path_label = self.detail_layout.itemAt(self.detail_layout.count() - 1).widget()
        path_label.setStyleSheet(f"color: {MUTED}; font-size: 12px;")

        self.detail_layout.addStretch(1)
        self.stack.setCurrentIndex(self.PAGE_DETAIL)
