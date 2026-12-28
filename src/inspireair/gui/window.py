"""Fenêtre principale : cadre commun (panneau latéral, fil d'Ariane, barre
d'état, bascule Novice/Pro) et pile des vues (gui/views/).
"""
from __future__ import annotations

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from inspireair.gui.actions import ConsoleActionsMixin
from inspireair.gui.console import ConsoleController
from inspireair.gui.library import (
    ICON_PATH,
    other_mode,
    personal_root,
)
from inspireair.gui.library import scan_library as _scan_library
from inspireair.gui.theme import (
    MUTED,
    TEXT,
)
from inspireair.gui.views import DetailViewMixin, HomeViewMixin, SectionViewMixin
from inspireair.gui.widgets import (
    QPushButtonBig,
    clear_layout,
)
from inspireair.i18n import tr
from inspireair.version import version_label


def mode_label(mode: str) -> str:
    return tr("Mode : Pro") if mode == "pro" else tr("Mode : Novice")


class InspireAirWindow(
    ConsoleActionsMixin, HomeViewMixin, SectionViewMixin, DetailViewMixin, QMainWindow
):
    """Fenêtre unique à vues empilées : Accueil › Section › Détail du preset."""

    PAGE_HOME, PAGE_SECTION, PAGE_DETAIL = 0, 1, 2

    def __init__(self, console: ConsoleController | None = None) -> None:
        super().__init__()
        # Contrôleur console (milestone 2) : réseau en arrière-plan, mêmes
        # services et garde-fous que le CLI. Remplaçable en test.
        self.console = console or ConsoleController(parent=self)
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
        self._breadcrumb_text = tr("Accueil")
        self.set_breadcrumb([(tr("Accueil"), self._go_home)])

        self.stack = QStackedWidget()
        content.addWidget(self.stack, stretch=1)
        self.stack.addWidget(self._build_home_page())
        self.stack.addWidget(self._build_section_page())
        self.stack.addWidget(self._build_detail_page())

        self._build_status_bar()
        self._wire_console()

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

        tagline = QLabel(tr("Inspirez vos mixes.\nExpirez vos tranches."))
        tagline.setObjectName("Tagline")
        tagline.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(tagline)

        self.nav = QListWidget()
        self.nav.setObjectName("Nav")
        self.nav.addItem(QListWidgetItem(tr("Accueil")))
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
        self.btn_mes_tranches = QPushButton(tr("Mes tranches"))
        self.btn_mes_tranches.setObjectName("MesTranches")
        self.btn_mes_tranches.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_mes_tranches.setToolTip(
            tr("Vos réglages sauvegardés par instrument — hors dépôt, dans {folder}").format(
                folder=personal_root()
            )
        )
        self.btn_mes_tranches.clicked.connect(self.open_personal)
        layout.addWidget(self.btn_mes_tranches)

        layout.addSpacing(4)
        # Cadre « Console » (retour du mainteneur, 12 décembre 2026) : tout ce
        # qui agit sur le canal cible est regroupé et entouré d'un liseré, pour
        # qu'un débutant voie d'un coup d'œil que ces gestes vont ensemble.
        box = QFrame()
        box.setObjectName("ConsoleBox")
        box_layout = QVBoxLayout(box)
        box_layout.setContentsMargins(10, 8, 10, 10)
        box_layout.setSpacing(8)
        box_title = QLabel(tr("Console"))
        box_title.setObjectName("ConsoleBoxTitle")
        box_layout.addWidget(box_title)
        target = QLabel(tr("Canal cible"))
        target.setStyleSheet(f"color: {MUTED}; font-size: 12px;")
        box_layout.addWidget(target)
        box_layout.addWidget(self._build_channel_selector())
        box_layout.addLayout(self._build_secondary_actions())
        self.btn_push = QPushButtonBig(tr("Pousser"))
        self.btn_undo = QPushButtonBig(tr("Annuler"), undo=True)
        box_layout.addWidget(self.btn_push)
        box_layout.addWidget(self.btn_undo)
        layout.addWidget(box)

        credits = QLabel(
            tr(
                "Conception oliveval17-max\navec Mistral (Vibe Code)\net Claude (Anthropic)\n"
                "d'après les travaux de P. Maillot"
            )
        )
        credits.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        credits.setStyleSheet(f"color: {MUTED}; font-size: 11px;")
        credits.setWordWrap(True)
        layout.addWidget(credits)
        return side

    # --- Navigation -----------------------------------------------------------
    def set_breadcrumb(self, parts) -> None:
        """Reconstruit le fil d'Ariane : [(label, on_click|None), ...].

        Les éléments avec un handler sont cliquables (bouton plat azur) ;
        le dernier élément (page courante) reste du texte simple.
        """
        self._breadcrumb_text = " › ".join(label for label, _ in parts)
        clear_layout(self.breadcrumb_layout)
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
        self.set_breadcrumb([(tr("Accueil"), self._go_home)])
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

    # --- Barre d'état -----------------------------------------------------------
    def _build_status_bar(self) -> None:
        bar = QStatusBar()
        self.setStatusBar(bar)
        self.mode_button = QPushButton(mode_label(self.mode))
        self.mode_button.setObjectName("ModeButton")
        self.mode_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.mode_button.setToolTip(
            tr(
                "Bascule Novice (explications) / Pro (données brutes de réglage). "
                "Affichage uniquement : aucun réglage de la console n'est affecté."
            )
        )
        self.mode_button.clicked.connect(self.toggle_mode)
        self._build_console_status(bar)
        bar.addPermanentWidget(self.mode_button)
        self.version_label = QLabel(f"InspireAir {version_label()}")
        self.version_label.setToolTip(
            tr("Version installée. Le code entre parenthèses change à chaque mise à jour.")
        )
        bar.addPermanentWidget(self.version_label)

    # --- Bascule Novice / Pro (milestone 1.2, validée) ----------------------
    def toggle_mode(self) -> None:
        """Change le mode d'affichage, le mémorise, re-rend la vue courante."""
        self.mode = other_mode(self.mode)
        self._settings.setValue("affichage/mode", self.mode)
        self.mode_button.setText(mode_label(self.mode))
        if self._last_view is not None:
            if self._last_view[0] == "detail":
                _, section, path, preset, title = self._last_view
                self.open_detail(section, path, preset, title)
            elif self._last_view[0] == "personal":
                self.open_personal()
            else:
                self.open_section(self._last_view[1])
