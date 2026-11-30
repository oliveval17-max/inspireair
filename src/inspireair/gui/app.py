"""Fenêtre principale d'InspireAir — squelette PySide6 (milestone 1).

Ce squelette affiche la bibliothèque de presets dans une fenêtre unique à
vues empilées. Le push/undo GUI et la connexion console viendront dans les
milestones suivants ; les gros boutons sont déjà en place mais désactivés.

Lancement : ``inspireair-gui`` (après ``pip install -e ".[gui]"``).
"""
from __future__ import annotations

import sys
from functools import partial
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QScrollArea,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from inspireair.gui.library import (
    ICON_PATH,
    SECTIONS,
    format_freq,
    format_raw_processing,
    format_ratio,
    other_mode,
    display_path,
    preset_title as _preset_title,
    scan_library as _scan_library,
    watermark_side,
)

# --- Palette de référence (issue de l'icône baptisée, ROADMAP) -------------
BG_DEEP = "#0a1017"
BG_MID = "#16202e"
CARD = "#16202e"
CARD_HOVER = "#1b2a40"
CARD_BORDER = "#24344d"
TEXT = "#e8f0fa"
MUTED = "#8aa0b8"
AZUR = "#0ea5e9"
AZUR_LIGHT = "#67e8f9"

# --- Taxonomie affichée dans le panneau latéral ----------------------------
SECTIONS = [
    "Batterie",
    "Percussions",
    "Guitares",
    "Claviers",
    "Cuivres & Vents",
    "Voix",
    "Divers",
]

REPO_ROOT = Path(__file__).resolve().parents[3]

DARK_QSS = f"""
QMainWindow, QWidget {{ background-color: {BG_MID}; color: {TEXT}; }}
QLabel#Title {{ font-size: 22px; font-weight: 700; }}
QLabel#Tagline {{ color: {MUTED}; font-size: 14px; }}
QWidget#Breadcrumb {{ font-size: 13px; }}
QPushButton#CrumbButton {{
    border: none; background: transparent; color: {AZUR_LIGHT};
    font-size: 13px; padding: 0 2px;
}}
QPushButton#CrumbButton:hover {{ color: {TEXT}; text-decoration: underline; }}
QLabel#H2 {{ font-size: 17px; font-weight: 600; }}
QListWidget#Nav {{
    background-color: transparent; border: none; font-size: 15px;
    outline: none;
}}
QListWidget#Nav::item {{
    padding: 10px 14px; border-radius: 8px; margin: 2px 8px; color: {MUTED};
}}
QListWidget#Nav::item:selected {{ background-color: {CARD_HOVER}; color: {AZUR_LIGHT}; }}
QListWidget#Nav::item:hover {{ color: {TEXT}; }}
QFrame#Card {{
    background-color: {CARD}; border: 1px solid {CARD_BORDER};
    border-radius: 12px;
}}
QFrame#Card:hover {{ background-color: {CARD_HOVER}; border-color: {AZUR}; }}
QFrame#CardPlaceholder {{
    background-color: transparent; border: 1px dashed {CARD_BORDER};
    border-radius: 12px;
}}
QPushButton#ActionBig {{
    background-color: {AZUR}; color: #04121d; font-weight: 700;
    font-size: 16px; border: none; border-radius: 10px; padding: 12px 26px;
}}
QPushButton#ActionBig:disabled {{ background-color: #1d2a3f; color: #63788f; }}
QPushButton#ActionBig[variant="undo"] {{
    background-color: #a78bfa; color: #17102b; font-weight: 600;
}}
QPushButton#ActionBig[variant="undo"]:disabled {{ background-color: #2a2440; color: #7d6f9d; }}
QScrollArea {{ border: none; background: transparent; }}
QStatusBar {{ background-color: {BG_DEEP}; color: {MUTED}; }}
QPushButton#ModeButton {{
    background-color: {CARD_HOVER}; color: {AZUR_LIGHT}; font-weight: 600;
    border: 1px solid {CARD_BORDER}; border-radius: 10px; padding: 3px 14px;
}}
QPushButton#ModeButton:hover {{ border-color: {AZUR}; color: {TEXT}; }}
"""


def _icon_pixmap() -> Optional[QPixmap]:
    """Le filigrane : l'icône baptisée, transparence ≤ 8 % (mesuré : 7 %)."""
    if not ICON_PATH.exists():
        return None
    return QPixmap(str(ICON_PATH))


class WatermarkPage(QWidget):
    """Une vue empilée avec le logo en filigrane discret en fond d'image."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._pixmap = _icon_pixmap()

    def paintEvent(self, event) -> None:  # noqa: N802 (API Qt)
        super().paintEvent(event)
        if self._pixmap is None or self._pixmap.isNull():
            return
        painter = QPainter(self)
        painter.setOpacity(0.07)
        side = watermark_side(self.width(), self.height())
        scaled = self._pixmap.scaled(
            side, side,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        x = (self.width() - scaled.width()) // 2
        y = (self.height() - scaled.height()) // 2
        painter.drawPixmap(x, y, scaled)


class PresetCard(QFrame):
    """Une carte de preset, cliquable — pas d'icône, texte sobre (acté)."""

    def __init__(self, title: str, subtitle: str, notes: str, on_click) -> None:
        super().__init__()
        self.setObjectName("Card")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(4)
        title_label = QLabel(title)
        title_label.setStyleSheet(f"font-weight: 600; font-size: 16px; color: {AZUR_LIGHT}; border: none;")
        subtitle_label = QLabel(subtitle)
        subtitle_label.setStyleSheet(f"color: {MUTED}; font-size: 12px; border: none;")
        notes_label = QLabel(notes)
        notes_label.setWordWrap(True)
        # Retour utilisateur : la première ligne des notes doit être
        # immédiatement lisible — alignée en haut, jamais coupée. La hauteur
        # minimale garantit la place du texte remis en forme (référence 640 px
        # de large, borne haute : à plus large, ilwrappe moins, jamais plus).
        notes_label.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        wrapped_height = notes_label.heightForWidth(640)
        if wrapped_height and wrapped_height > 0:
            notes_label.setMinimumHeight(wrapped_height)
        notes_label.setStyleSheet(f"color: {TEXT}; font-size: 13px; border: none;")
        layout.addWidget(title_label)
        layout.addWidget(subtitle_label)
        if notes:
            layout.addWidget(notes_label)
        self._on_click = on_click

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802 (API Qt)
        if event.button() == Qt.MouseButton.LeftButton:
            self._on_click()


class InspireAirWindow(QMainWindow):
    """Fenêtre unique à vues empilées : Accueil › Section › Détail du preset."""

    PAGE_HOME, PAGE_SECTION, PAGE_DETAIL = 0, 1, 2

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("InspireAir")
        # Retour utilisateur : la fenêtre ne doit jamais dépasser l'écran —
        # sinon le bas est coupé et les boutons de titre deviennent inaccessibles.
        screen = QApplication.primaryScreen()
        if screen is not None:
            available = screen.availableGeometry()
            self.resize(
                min(1120, available.width() - 40),
                min(720, available.height() - 40),
            )
        else:
            self.resize(1120, 720)
        self.library = _scan_library()
        self._current_section = ""
        # Bascule Novice/Pro (milestone 1.2, validée par l'utilisateur) :
        # affichage uniquement — jamais un réglage de la console (règle d'or).
        self._settings = QSettings("InspireAir", "InspireAir")
        saved = str(self._settings.value("affichage/mode", "novice"))
        self.mode = saved if saved in ("novice", "pro") else "novice"
        self._last_view = None  # pour re-rendre la vue courante à la bascule

        central = QWidget()
        central.setObjectName("Root")
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_sidebar())

        content = QVBoxLayout()
        content.setContentsMargins(24, 18, 24, 12)
        content.setSpacing(10)
        root.addLayout(content, stretch=1)

        # Fil d'Ariane cliquable (retour utilisateur) : Accueil › Section › Détail
        self.breadcrumb = QWidget()
        self.breadcrumb.setObjectName("Breadcrumb")
        self.breadcrumb_layout = QHBoxLayout(self.breadcrumb)
        self.breadcrumb_layout.setContentsMargins(0, 0, 0, 0)
        self.breadcrumb_layout.setSpacing(6)
        content.addWidget(self.breadcrumb)
        self._breadcrumb_text = "Accueil"
        self.set_breadcrumb([("Accueil", self._go_home)])

        self.stack = QStackedWidget()
        content.addWidget(self.stack, stretch=1)
        self.stack.addWidget(self._build_home_page())
        self.stack.addWidget(self._build_section_page())
        self.stack.addWidget(self._build_detail_page())

        self._build_status_bar()

    # --- Panneau latéral ---------------------------------------------------
    def _build_sidebar(self) -> QWidget:
        side = QWidget()
        side.setFixedWidth(230)
        layout = QVBoxLayout(side)
        layout.setContentsMargins(16, 20, 8, 16)
        layout.setSpacing(12)
        layout.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        logo_row = QHBoxLayout()
        logo_row.setSpacing(10)
        icon_label = QLabel()
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if ICON_PATH.exists():
            icon_label.setPixmap(
                QPixmap(str(ICON_PATH)).scaled(
                    40, 40,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
        logo_label = QLabel("InspireAir")
        logo_label.setObjectName("Title")
        logo_row.addStretch(1)
        logo_row.addWidget(icon_label)
        logo_row.addWidget(logo_label)
        logo_row.addStretch(1)
        layout.addLayout(logo_row)

        tagline = QLabel("Inspirez vos mixes.\nExpirez vos tranches.")
        tagline.setObjectName("Tagline")
        tagline.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(tagline)

        self.nav = QListWidget()
        self.nav.setObjectName("Nav")
        self.nav.addItem(QListWidgetItem("Accueil"))
        for section in self.library:
            self.nav.addItem(QListWidgetItem(section))
        self.nav.currentRowChanged.connect(self._navigate)
        # Retour utilisateur : cliquer la section déjà sélectionnée (depuis un
        # détail, par exemple) doit remonter à la section — currentRowChanged
        # seul ne déclenche rien quand la ligne ne change pas.
        self.nav.itemClicked.connect(self._nav_item_clicked)
        layout.addWidget(self.nav, stretch=1)

        layout.addSpacing(8)
        self.btn_push = QPushButtonBig("Pousser")
        self.btn_push.setToolTip("Disponible dès la connexion à la console (prochaine étape).")
        self.btn_undo = QPushButtonBig("Annuler", undo=True)
        self.btn_undo.setToolTip("Restaure l'état de la console d'avant le dernier push (prochaine étape).")
        layout.addWidget(self.btn_push)
        layout.addWidget(self.btn_undo)

        credits = QLabel(
            "Conception oliveval17-max\navec Mistral (Vibe Code)\nd'après les travaux de P. Maillot"
        )
        credits.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        credits.setStyleSheet(f"color: {MUTED}; font-size: 11px;")
        credits.setWordWrap(True)
        layout.addWidget(credits)
        return side

    # --- Pages --------------------------------------------------------------
    def _build_home_page(self) -> QWidget:
        page = WatermarkPage()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(14)

        title = QLabel("Bienvenue dans InspireAir")
        title.setObjectName("Title")
        tagline = QLabel(
            "Bibliothèque de tranches standards pour X-Air / XR18 — "
            "organisée Instrument → Élément → Style."
        )
        tagline.setObjectName("Tagline")
        tagline.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(tagline)

        room = QFrame()
        room.setObjectName("CardPlaceholder")
        room_layout = QVBoxLayout(room)
        room_title = QLabel("Ma salle")
        room_title.setObjectName("H2")
        room_text = QLabel(
            "Jauge d'environnement acoustique (profil anti-larsen) — à venir. "
            "Stade 1 : manuel, stade 2 : analyse USB, stade 3 : ring-out."
        )
        room_text.setWordWrap(True)
        room_text.setStyleSheet(f"color: {MUTED};")
        room_layout.addWidget(room_title)
        room_layout.addWidget(room_text)
        layout.addWidget(room)

        layout.addWidget(QLabel("Choisissez une section dans le panneau latéral :"))
        chips = QHBoxLayout()
        chips.setSpacing(8)
        for section in SECTIONS:
            count = len(self.library.get(section, []))
            chip = PresetCard(section, f"{count} preset{'s' if count != 1 else ''}", "", 
                              lambda s=section: self.open_section(s))
            chip.setFixedHeight(64)
            chips.addWidget(chip)
        layout.addLayout(chips)
        layout.addStretch(1)
        return page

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

    # --- Navigation -----------------------------------------------------------
    def set_breadcrumb(self, parts) -> None:
        """Reconstruit le fil d'Ariane : [(label, on_click|None), ...].

        Les éléments avec un handler sont cliquables (bouton plat azur) ;
        le dernier élément (page courante) reste du texte simple.
        """
        self._breadcrumb_text = " › ".join(label for label, _ in parts)
        while self.breadcrumb_layout.count():
            item = self.breadcrumb_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for i, (label, on_click) in enumerate(parts):
            if i > 0:
                sep = QLabel("›")
                sep.setStyleSheet(f"color: {MUTED}; border: none;")
                self.breadcrumb_layout.addWidget(sep)
            if on_click is None:
                current = QLabel(label)
                current.setStyleSheet(f"color: {TEXT}; font-weight: 600; border: none;")
                self.breadcrumb_layout.addWidget(current)
            else:
                crumb = QPushButton(label)
                crumb.setObjectName("CrumbButton")
                crumb.setCursor(Qt.CursorShape.PointingHandCursor)
                crumb.clicked.connect(on_click)
                self.breadcrumb_layout.addWidget(crumb)
        self.breadcrumb_layout.addStretch(1)

    def breadcrumb_text(self) -> str:
        """Texte du fil d'Ariane (pour les tests et la lisibilité)."""
        return self._breadcrumb_text

    def _go_home(self) -> None:
        self.set_breadcrumb([("Accueil", self._go_home)])
        self.nav.blockSignals(True)
        self.nav.setCurrentRow(0)
        self.nav.blockSignals(False)
        self.stack.setCurrentIndex(self.PAGE_HOME)

    def _nav_item_clicked(self, item) -> None:
        """Clic panneau latéral, y compris sur la ligne déjà sélectionnée."""
        row = self.nav.row(item)
        if row <= 0:
            self._go_home()
            return
        self.open_section(item.text())

    def _navigate(self, row: int) -> None:
        if row <= 0:
            self._go_home()
            return
        section = self.nav.item(row).text()
        self.open_section(section)

    def open_section(self, section: str) -> None:
        self._current_section = section
        self.set_breadcrumb([("Accueil", self._go_home), (section, None)])
        self.nav.blockSignals(True)
        rows = [self.nav.item(i).text() for i in range(self.nav.count())]
        self.nav.setCurrentRow(rows.index(section) if section in rows else 0)
        self.nav.blockSignals(False)

        while self.section_layout.count():
            item = self.section_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        title = QLabel(section)
        title.setObjectName("Title")
        self.section_layout.addWidget(title)
        presets = self.library.get(section, [])
        if not presets:
            empty = QLabel("Aucun preset dans cette section pour l'instant — ça vient !")
            empty.setStyleSheet(f"color: {MUTED};")
            self.section_layout.addWidget(empty)
        self._last_view = ("section", section)
        for path, preset in presets:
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
            card = PresetCard(
                _preset_title(path, preset), subtitle, notes,
                lambda p=path, pr=preset, t=_preset_title(path, preset): self.open_detail(section, p, pr, t),
            )
            self.section_layout.addWidget(card)
        self.section_layout.addStretch(1)
        self.stack.setCurrentIndex(self.PAGE_SECTION)

    def open_detail(self, section: str, path: Path, preset, title: str) -> None:
        self._last_view = ("detail", section, path, preset, title)
        self.set_breadcrumb(
            # partial et pas lambda s=section : le signal clicked transmet un
            # booléen positionnel qui écraserait la valeur par défaut de la
            # lambda (bug constaté : le crumb section restait muet).
            [("Accueil", self._go_home), (section, partial(self.open_section, section)), (title, None)]
        )
        while self.detail_layout.count():
            item = self.detail_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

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

        if self.mode == "pro":
            # Données brutes, mêmes valeurs que le YAML, sans explications.
            self.detail_layout.addWidget(QLabel("Valeurs de réglage :"))
            raw = QLabel("\n".join(format_raw_processing(preset)))
            raw.setWordWrap(True)
            raw.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            raw.setStyleSheet(f"font-family: monospace; color: {TEXT}; font-size: 13px;")
            self.detail_layout.addWidget(raw)
        else:
            self.detail_layout.addWidget(QLabel("Traitement de la tranche :"))
            lines = [f"• HPF : {'ON, ' + format_freq(preset.hpf.freq) if preset.hpf and preset.hpf.on else 'OFF'}"]
            if preset.gate is not None:
                lines.append(f"• Gate : {'ON, seuil ' + str(preset.gate.thr) + ' dB' if preset.gate.on else 'OFF'}")
            if preset.eq:
                bands = []
                for band in preset.eq:
                    sign = "+" if band.gain >= 0 else "−"
                    bands.append(f"{band.type} {format_freq(band.freq)} {sign}{abs(band.gain):g} dB (Q {band.q:g})")
                lines.append("• EQ : " + "  |  ".join(bands))
            if preset.comp is not None:
                lines.append(f"• Compresseur : {'ON, seuil ' + str(preset.comp.thr) + ' dB, ratio ' + format_ratio(preset.comp.ratio) if preset.comp.on else 'OFF'}")
            for line in lines:
                label = QLabel(line)
                label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
                self.detail_layout.addWidget(label)

            if preset.notes:
                self.detail_layout.addWidget(QLabel("Notes de prise de son :"))
                notes = QLabel(preset.notes)
                notes.setWordWrap(True)
                self.detail_layout.addWidget(notes)

        self.detail_layout.addWidget(QLabel("Fichier : " + display_path(path)))
        path_label = self.detail_layout.itemAt(self.detail_layout.count() - 1).widget()
        path_label.setStyleSheet(f"color: {MUTED}; font-size: 12px;")

        self.detail_layout.addStretch(1)
        self.stack.setCurrentIndex(self.PAGE_DETAIL)

    # --- Barre d'état -----------------------------------------------------------
    def _build_status_bar(self) -> None:
        bar = QStatusBar()
        self.setStatusBar(bar)
        self.status_console = QLabel("Console : non connectée")
        bar.addWidget(self.status_console)
        self.mode_button = QPushButton(f"Mode : {'Pro' if self.mode == 'pro' else 'Novice'}")
        self.mode_button.setObjectName("ModeButton")
        self.mode_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.mode_button.setToolTip(
            "Bascule Novice (explications) / Pro (données brutes de réglage). "
            "Affichage uniquement : aucun réglage de la console n'est affecté."
        )
        self.mode_button.clicked.connect(self.toggle_mode)
        bar.addPermanentWidget(self.mode_button)
        bar.addPermanentWidget(QLabel("InspireAir 0.1.0"))

    # --- Bascule Novice / Pro (milestone 1.2, validée) ----------------------
    def toggle_mode(self) -> None:
        """Change le mode d'affichage, le mémorise, re-rend la vue courante."""
        self.mode = other_mode(self.mode)
        self._settings.setValue("affichage/mode", self.mode)
        self.mode_button.setText(f"Mode : {'Pro' if self.mode == 'pro' else 'Novice'}")
        if self._last_view is not None:
            if self._last_view[0] == "detail":
                _, section, path, preset, title = self._last_view
                self.open_detail(section, path, preset, title)
            else:
                self.open_section(self._last_view[1])


class QPushButtonBig(QPushButton):
    """Les seuls gros boutons de l'interface (acté : réservés à Push/Undo).

    Taille et forme identiques ; couleurs de fond distinctes :
    Pousser = azur (l'action vers la console), Annuler = violet onde
    (le retour en arrière). Variantes passées par propriété dynamique.
    """

    def __init__(self, text: str, undo: bool = False) -> None:
        super().__init__(text)
        self.setObjectName("ActionBig")
        if undo:
            self.setProperty("variant", "undo")
        self.setFixedHeight(48)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setEnabled(False)  # milestone 2 : connexion console


def format_ratio(ratio: float) -> str:
    return f"{ratio:g}:1"


def main(argv: Optional[list[str]] = None) -> int:
    app = QApplication(argv if argv is not None else sys.argv)
    app.setApplicationName("InspireAir")
    if ICON_PATH.exists():
        app.setWindowIcon(QIcon(str(ICON_PATH)))
    app.setStyleSheet(DARK_QSS)
    window = InspireAirWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
