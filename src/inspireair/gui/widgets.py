"""Widgets réutilisables : filigrane, courbes, cartes de preset, gros boutons.

Ils ne connaissent ni la fenêtre ni la navigation : chaque vue les assemble.
"""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from inspireair.gui.library import (
    EQ_DISPLAY_RANGE,
    F_MAX,
    F_MIN,
    ICON_PATH,
    eq_curve_db,
    watermark_side,
)
from inspireair.gui.theme import (
    AZUR_LIGHT,
    CARD_BORDER,
    CARD_HOVER,
    EQ_CURVE_YELLOW,
    MUTED,
    TEXT,
)
from inspireair.i18n import tr


def clear_layout(layout) -> None:
    """Vide un layout (avant de re-rendre une vue), sous-rangées comprises.

    Une sous-rangée (ex. titre de section + bouton « Kit complet… ») n'est
    pas un widget : sans cette descente, ses widgets restaient affichés sous
    ceux de la vue suivante (« Voix » par-dessus « Cuivres & Vents »).
    """
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.setParent(None)  # retiré tout de suite de l'affichage
            widget.deleteLater()
        elif item.layout() is not None:
            clear_layout(item.layout())
            item.layout().deleteLater()


def _icon_pixmap() -> QPixmap | None:
    """Le filigrane : l'icône baptisée, transparence ≤ 8 % (mesuré : 7 %)."""
    if not ICON_PATH.exists():
        return None
    return QPixmap(str(ICON_PATH))


class WatermarkPage(QWidget):
    """Une vue empilée avec le logo en filigrane discret en fond d'image."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._pixmap = _icon_pixmap()

    def paintEvent(self, event) -> None:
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




class EqCurveWidget(QWidget):
    """Miniature de la courbe d'égalisation, dessinée par calcul.

    Pas d'image stockée : la courbe EST celle du preset (échelle log de
    fréquences 20 Hz–20 kHz, échelle ±15 dB). Jaune X-Air Edit (acté).
    """

    def __init__(self, preset, width: int = 96, height: int = 48, big: bool = False) -> None:
        super().__init__()
        self._points = eq_curve_db(preset, n_points=120 if big else 48)
        self._big = big
        self.setFixedSize(width, height)

    def paintEvent(self, event) -> None:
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

    def paintEvent(self, event) -> None:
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
                 curve_widget: QWidget | None = None) -> None:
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

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._on_click()


class BlockChip(QPushButton):
    """Bloc à envoyer (mode Pro) : azur avec ✓ s'il part, gris en contour sinon.

    Même azur que « Pousser » : la couleur veut dire « part vers la console ».
    La coche double la couleur, pour ceux qui distinguent mal les teintes.
    """

    def __init__(self, label: str) -> None:
        super().__init__()
        self.label = label
        self.setObjectName("BlockChip")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setCheckable(True)
        self.toggled.connect(self._render)
        self.setChecked(True)

    def _render(self, checked: bool) -> None:
        self.setText(f"✓ {self.label}" if checked else self.label)
        self.setToolTip(
            tr("Sera envoyé. Cliquer pour ne pas l'envoyer.")
            if checked
            else tr("Ne sera pas envoyé : la console garde ses réglages. Cliquer pour l'envoyer.")
        )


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
        self.setEnabled(False)  # activé dès qu'une console est connectée
