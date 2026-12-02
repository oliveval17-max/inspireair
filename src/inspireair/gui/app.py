"""Fenêtre principale d'InspireAir — squelette PySide6 (milestone 1).

Ce squelette affiche la bibliothèque de presets dans une fenêtre unique à
vues empilées. Le push/undo GUI et la connexion console viendront dans les
milestones suivants ; les gros boutons sont déjà en place mais désactivés.

Lancement : ``inspireair-gui`` (après ``pip install -e ".[gui]"``).
"""
from __future__ import annotations

import math
import sys
from functools import partial
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QPointF, QRectF, QSettings, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap, QPolygonF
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
    EQ_DISPLAY_RANGE,
    F_MAX,
    F_MIN,
    ICON_PATH,
    SECTIONS,
    comp_curve_points,
    display_path,
    eq_curve_db,
    format_freq,
    format_raw_processing,
    format_ratio,
    gate_curve_points,
    other_mode,
    personal_root,
    preset_title as _preset_title,
    scan_library as _scan_library,
    scan_personal_library,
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
QPushButton#MesTranches {{
    background-color: {CARD}; color: {AZUR_LIGHT}; font-weight: 600;
    border: 1px solid {CARD_BORDER}; border-radius: 8px; padding: 8px 12px;
}}
QPushButton#MesTranches:hover {{ border-color: {AZUR}; }}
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


EQ_CURVE_YELLOW = "#ffd54a"  # continuité visuelle avec X-Air Edit (acté)


class EqCurveWidget(QWidget):
    """Miniature de la courbe d'égalisation, dessinée par calcul.

    Pas d'image stockée : la courbe EST celle du preset (écrelle log de
    fréquences 20 Hz–20 kHz, échelle ±15 dB). Jaune X-Air Edit (acté).
    """

    def __init__(self, preset, width: int = 96, height: int = 48, big: bool = False) -> None:
        super().__init__()
        self._points = eq_curve_db(preset, n_points=120 if big else 48)
        self._big = big
        self.setFixedSize(width, height)

    def paintEvent(self, event) -> None:  # noqa: N802 (API Qt)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        log_span = math.log(F_MAX / F_MIN)
        # Retour utilisateur : échelles avec unités sur les grandes courbes
        # du détail ; les miniatures restent épurées (la forme est le message).
        # Géométrie : plot de (pad_left, 1) à (w-2, h-17) ; étiquettes SOUS le
        # graphe (jamais dedans), centrées sur leur position réelle.
        pad_left = 40 if self._big else 2
        plot_left, plot_top = pad_left, 1
        plot_w = w - pad_left - 2
        plot_h = h - 17 - plot_top

        def _xy(f: float, g: float) -> QPointF:
            x = plot_left + plot_w * math.log(f / F_MIN) / log_span
            y = plot_top + plot_h / 2 - (g / EQ_DISPLAY_RANGE) * (plot_h / 2 - 1)
            return QPointF(max(plot_left, min(w - 2.0, x)), max(2.0, min(plot_top + plot_h - 1.0, y)))

        painter.setPen(QPen(QColor(CARD_BORDER), 1))
        painter.drawRect(plot_left, plot_top, plot_w, plot_h)
        painter.setPen(QPen(QColor(CARD_HOVER), 1))
        painter.drawLine(plot_left, plot_top + plot_h // 2, plot_left + plot_w, plot_top + plot_h // 2)
        painter.setPen(QPen(QColor(EQ_CURVE_YELLOW), 1.8))
        painter.drawPolyline(QPolygonF([_xy(f, g) for f, g in self._points]))

        if self._big:
            painter.setFont(QFont("Sans"))
            painter.font().setPixelSize(9)
            painter.setPen(QPen(QColor(MUTED), 1))
            for freq, label in ((100, "100 Hz"), (1000, "1k"), (10000, "10k")):
                x = plot_left + plot_w * math.log(freq / F_MIN) / log_span
                painter.drawText(
                    QRectF(x - 30, h - 15, 60, 13),
                    Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom,
                    label,
                )
            for gain, label in ((EQ_DISPLAY_RANGE, "+15"), (0, "0"), (-EQ_DISPLAY_RANGE, "−15")):
                y = plot_top + plot_h / 2 - (gain / EQ_DISPLAY_RANGE) * (plot_h / 2 - 1)
                painter.drawText(
                    QRectF(2, y - 7, plot_left - 6, 14),
                    Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                    f"{label} dB",
                )


class TransferCurveWidget(QWidget):
    """Courbe de transfert (compresseur ou gate) pour la vue détail.

    Axes entrée/sortie en dB (−60 → 0) ; diagonale de référence en sourdine.
    """

    def __init__(self, points: list[tuple[float, float]], color: str,
                 width: int = 260, height: int = 130) -> None:
        super().__init__()
        self._points = points
        self._color = color
        self.setFixedSize(width, height)

    def paintEvent(self, event) -> None:  # noqa: N802 (API Qt)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        in_min, in_max = -60.0, 0.0
        # Géométrie identique à l'EQ en grand : étiquettes SOUS le graphe,
        # centrées sur leur position réelle (correctif du décalage).
        pad_left = 40
        plot_left, plot_top = pad_left, 1
        plot_w = w - pad_left - 2
        plot_h = h - 17 - plot_top

        def _xy(x: float, y: float) -> QPointF:
            px = plot_left + plot_w * (x - in_min) / (in_max - in_min)
            py = plot_top + plot_h * (1.0 - (y - in_min) / (in_max - in_min))
            return QPointF(max(plot_left, min(w - 2.0, px)), max(2.0, min(plot_top + plot_h - 1.0, py)))

        painter.setPen(QPen(QColor(CARD_BORDER), 1))
        painter.drawRect(plot_left, plot_top, plot_w, plot_h)
        # référence unité (y = x) en sourdine
        painter.setPen(QPen(QColor(CARD_HOVER), 1))
        painter.drawLine(_xy(in_min, in_min), _xy(in_max, in_max))
        painter.setPen(QPen(QColor(self._color), 1.8))
        painter.drawPolyline(QPolygonF([_xy(x, y) for x, y in self._points]))

        # échelles avec unités (retour utilisateur milestone 1.3)
        painter.setFont(QFont("Sans"))
        painter.font().setPixelSize(9)
        painter.setPen(QPen(QColor(MUTED), 1))
        for value in (in_min, -30, 0):
            px = plot_left + plot_w * (value - in_min) / (in_max - in_min)
            painter.drawText(
                QRectF(px - 25, h - 15, 50, 13),
                Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom,
                f"{value:g}",
            )
            py = plot_top + plot_h * (1.0 - (value - in_min) / (in_max - in_min))
            label_y = max(py, 9)  # l'étiquette du haut ne doit pas être coupée
            painter.drawText(
                QRectF(2, label_y - 7, plot_left - 6, 14),
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                f"{value:g}",
            )


class PresetCard(QFrame):
    """Une carte de preset, cliquable — pas d'icône, texte sobre (acté)."""

    def __init__(self, title: str, subtitle: str, notes: str, on_click,
                 curve_widget: Optional[QWidget] = None) -> None:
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
        if notes or curve_widget is not None:
            # Notes à gauche, mini-courbe d'EQ à droite (milestone 1.3, acté) :
            # le coup d'œil voit ce qu'on va charger.
            row = QHBoxLayout()
            row.setSpacing(10)
            if notes:
                row.addWidget(notes_label, stretch=1)
            if curve_widget is not None:
                row.addWidget(curve_widget, 0, Qt.AlignmentFlag.AlignVCenter)
            layout.addLayout(row)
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
        # « Mes tranches » (milestone 1.3, acté) : bouton normal — les gros
        # boutons restent réservés à Pousser/Annuler.
        self.btn_mes_tranches = QPushButton("Mes tranches")
        self.btn_mes_tranches.setObjectName("MesTranches")
        self.btn_mes_tranches.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_mes_tranches.setToolTip(
            f"Vos réglages sauvegardés par instrument — hors dépôt, dans {personal_root()}"
        )
        self.btn_mes_tranches.clicked.connect(self.open_personal)
        layout.addWidget(self.btn_mes_tranches)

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
        return PresetCard(
            _preset_title(path, preset), subtitle, notes,
            lambda p=path, pr=preset, t=_preset_title(path, preset): self.open_detail(section, p, pr, t),
            curve_widget=curve,
        )

    # --- Vue « Mes tranches » (milestone 1.3, acté) --------------------------
    def open_personal(self) -> None:
        """La bibliothèque personnelle, même taxonomie, hors dépôt."""
        self._last_view = ("personal",)
        self._current_section = ""
        self.set_breadcrumb([("Accueil", self._go_home), ("Mes tranches", None)])
        self.nav.blockSignals(True)
        self.nav.setCurrentRow(-1)
        self.nav.blockSignals(False)

        while self.section_layout.count():
            item = self.section_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        title = QLabel("Mes tranches")
        title.setObjectName("Title")
        self.section_layout.addWidget(title)

        library = scan_personal_library()
        total = sum(len(v) for v in library.values())
        if total == 0:
            empty = QLabel(
                "Aucune tranche sauvegardée pour l'instant.\n\n"
                "La sauvegarde de vos propres réglages depuis la console arrivera "
                "avec la connexion (milestone 2). Vos tranches resteront hors dépôt, "
                "dans :\n" + str(personal_root()) + "\n\n"
                "Les standards InspireAir ne sont jamais pollués par vos essais — "
                "et vos tranches gardent leur propre espace."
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
            self.section_layout.addWidget(self._make_card(section, path, preset))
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

        # Courbes pédagogiques (milestone 1.3, acté) — visibles dans les deux
        # modes : ce sont des visualisations de données, pas des explications.
        if preset.eq or (preset.hpf is not None and preset.hpf.on):
            self.detail_layout.addWidget(QLabel("Courbe d'égalisation :"))
            self.detail_layout.addWidget(EqCurveWidget(preset, width=420, height=140, big=True))
        if preset.comp is not None and preset.comp.on:
            self.detail_layout.addWidget(QLabel("Courbe de transfert du compresseur :"))
            self.detail_layout.addWidget(TransferCurveWidget(comp_curve_points(preset.comp), AZUR_LIGHT))
        if preset.gate is not None and preset.gate.on:
            self.detail_layout.addWidget(QLabel("Couloir du gate (fermé = entrée − plage) :"))
            self.detail_layout.addWidget(TransferCurveWidget(gate_curve_points(preset.gate), "#a78bfa"))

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
            elif self._last_view[0] == "personal":
                self.open_personal()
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
