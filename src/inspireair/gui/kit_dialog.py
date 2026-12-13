"""Dialogue « Kit complet », organisé PAR CANAL (retours terrain du 12 décembre 2026).

Une ligne par canal de la console, dans l'ordre de la table :

    Canal | Sur la console | Élément à envoyer                              |
    01    | Kick 22       | Grosse caisse · Micro unique · Standard ▾      |
    08    | OH G/D        | Overhead G · Paire A-B · Standard « OH G » ▾    |
    12    | Lead Guitar   | — rien (canal non touché) — ▾                  | non touché

Le numéro et le nom lu sur la console restent fixes ; seul l'élément se
choisit. Menus :
- « — rien — » : le canal n'est pas touché (et c'est affiché) ;
- « ↺ Tranche neutre » : remise à zéro propre (EQ plat, dynamiques coupées) ;
- les éléments du STYLE du kit (Standard…) ; « Kit libre » ou kit aux
  styles mêlés : toute la bibliothèque de la section ;
- une paire stéréo (« OH G/D ») apparaît en deux côtés, G et D.

Le dialogue ne parle pas à la console : il émet push_requested /
undo_requested ; la fenêtre (gui/actions.py) confirme et envoie.
"""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from inspireair.gui.theme import MUTED
from inspireair.i18n import tr
from inspireair.kit import (
    KitInfo,
    auto_assign,
    expand_kit_plan,
    expand_pairs,
    free_kit,
    name_matches,
)
from inspireair.model import Preset

WARN = "#f59e0b"


def is_utility(preset: Preset) -> bool:
    return preset.instrument == "Divers"


def element_label(preset: Preset) -> str:
    """« Overhead G · Paire A-B » : l'élément, et le côté pour une paire."""
    element = preset.element
    name = preset.config.name if preset.config and preset.config.name else ""
    if name[-2:] in (" G", " D", " L", " R") and "/" not in name:
        element = f"{element} {name[-1]}"
    return " · ".join(part for part in (element, preset.variant or "") if part)


def element_choice_label(preset: Preset) -> str:
    """Libellé du menu : élément, variante, style, et le nom donné à la tranche."""
    label = " · ".join(part for part in (element_label(preset), preset.style) if part)
    name = preset.config.name if preset.config and preset.config.name else ""
    return f"{label}  « {name} »" if name else label


def channel_number(channel: int) -> str:
    return tr("Aux") if channel >= 17 else f"{channel:02d}"


class KitDialog(QDialog):
    push_requested = Signal()
    undo_requested = Signal()

    def __init__(
        self,
        kits: list[KitInfo],
        elements: list[Preset],
        channels: list[int],
        names: dict[int, str],
        neutral: Preset | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Kit complet"))
        self.setMinimumSize(760, 540)
        self.resize(860, 700)
        # « Kit libre » en premier et par défaut : InspireAir reste neutre et
        # n'oriente personne vers un style (décision du mainteneur).
        self.kits = [free_kit(), *kits]
        self.library = list(elements)  # toute la section, avant filtrage par style
        self.neutral = neutral
        self.menu: list[Preset] = []  # éléments proposés pour le kit affiché
        self.names = dict(names)  # état de la console avant le prochain envoi
        self._can_push = False
        self._busy = False  # envoi ou restauration en cours
        self.rows: dict[int, tuple[QComboBox, QLabel, QLabel]] = {}

        layout = QVBoxLayout(self)
        top = QHBoxLayout()
        top.addWidget(QLabel(tr("Partir du kit :")))
        self.kit_combo = QComboBox()
        for kit in self.kits:
            self.kit_combo.addItem(kit.name)
        top.addWidget(self.kit_combo, stretch=1)
        layout.addLayout(top)
        self.kit_notes = QLabel("")
        self.kit_notes.setWordWrap(True)
        self.kit_notes.setStyleSheet(f"color: {MUTED};")
        layout.addWidget(self.kit_notes)

        # --- Tableau par canal, défilable ---------------------------------------
        host = QWidget()
        self.grid = QGridLayout(host)
        self.grid.setContentsMargins(4, 4, 4, 4)
        self.grid.setHorizontalSpacing(12)
        self.grid.setVerticalSpacing(6)
        self.grid.setColumnStretch(2, 1)
        for column, title in enumerate((tr("Canal"), tr("Sur la console"), tr("Élément à envoyer"))):
            head = QLabel(title)
            head.setStyleSheet(f"color: {MUTED}; font-weight: 600;")
            self.grid.addWidget(head, 0, column)
        for row, channel in enumerate(channels, start=1):
            number = QLabel(channel_number(channel))
            number.setStyleSheet("font-weight: 700;")
            console_name = QLabel("")
            combo = QComboBox()
            combo.currentIndexChanged.connect(self.refresh)
            state = QLabel("")
            self.grid.addWidget(number, row, 0)
            self.grid.addWidget(console_name, row, 1)
            self.grid.addWidget(combo, row, 2)
            self.grid.addWidget(state, row, 3)
            self.rows[channel] = (combo, state, console_name)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(host)
        layout.addWidget(scroll, stretch=1)

        tools = QHBoxLayout()
        self.assoc_button = QPushButton(tr("Associer d'après les noms de la console"))
        self.assoc_button.clicked.connect(self.apply_kit)
        self.clear_button = QPushButton(tr("Tout mettre à « rien »"))
        self.clear_button.clicked.connect(self.clear)
        tools.addWidget(self.assoc_button)
        tools.addWidget(self.clear_button)
        tools.addStretch(1)
        layout.addLayout(tools)

        # Deux lignes : ce qui va partir (toujours à jour), et le dernier événement.
        self.hint = QLabel("")
        self.hint.setWordWrap(True)
        layout.addWidget(self.hint)
        self.status = QLabel("")
        self.status.setWordWrap(True)
        self.status.setStyleSheet(f"color: {MUTED};")
        layout.addWidget(self.status)

        buttons = QHBoxLayout()
        self.undo_button = QPushButton(tr("Annuler le kit"))
        self.undo_button.setObjectName("MesTranches")
        self.undo_button.clicked.connect(self.undo_requested)
        buttons.addWidget(self.undo_button)
        buttons.addStretch(1)
        close = QPushButton(tr("Fermer"))
        close.clicked.connect(self.reject)
        self.push_button = QPushButton(tr("Pousser le kit"))
        self.push_button.setDefault(True)
        self.push_button.clicked.connect(self.push_requested)
        buttons.addWidget(close)
        buttons.addWidget(self.push_button)
        layout.addLayout(buttons)

        self.update_names(self.names)
        self.kit_combo.currentIndexChanged.connect(self.apply_kit)
        self.apply_kit()

    # --- Menus --------------------------------------------------------------------
    @property
    def kit(self) -> KitInfo:
        return self.kits[self.kit_combo.currentIndex()]

    def _build_menus(self) -> None:
        """Éléments du style du kit (ou toute la section), paires en G et D."""
        style = self.kit.style
        pool = [p for p in self.library if style is None or p.style == style]
        self.menu = expand_pairs(pool)
        for combo, _, _ in self.rows.values():
            combo.blockSignals(True)
            combo.clear()
            combo.addItem(tr("— rien (canal non touché) —"), None)
            if self.neutral is not None:
                combo.addItem(tr("↺ Tranche neutre (remise à zéro)"), "neutral")
            for index, preset in enumerate(self.menu):
                combo.addItem(element_choice_label(preset), index)
            combo.blockSignals(False)

    def _data_of(self, preset: Preset) -> object:
        if self.neutral is not None and preset == self.neutral:
            return "neutral"
        for index, element in enumerate(self.menu):
            if element == preset:
                return index
        self.menu.append(preset)  # élément du kit hors bibliothèque : ajouté au menu
        index = len(self.menu) - 1
        for combo, _, _ in self.rows.values():
            combo.addItem(element_choice_label(preset), index)
        return index

    def _set_all(self, assignments: dict[int, Preset]) -> None:
        for combo, _, _ in self.rows.values():
            combo.blockSignals(True)
            combo.setCurrentIndex(0)
        for channel, preset in assignments.items():
            if channel in self.rows:
                combo = self.rows[channel][0]
                combo.setCurrentIndex(combo.findData(self._data_of(preset)))
        for combo, _, _ in self.rows.values():
            combo.blockSignals(False)
        self.refresh()

    # --- Remplissage --------------------------------------------------------------
    def clear(self) -> None:
        self._set_all({})
        self.status.setText("")

    def apply_kit(self, *_args) -> None:
        """Menus du kit, puis placement : canaux du fichier, ou noms de la console."""
        self.kit_notes.setText(self.kit.notes)
        self._build_menus()
        plan = expand_kit_plan(self.kit.plan)
        if not plan:
            self._set_all({})
            self.status.setText(tr("Kit libre : choisissez l'élément de chaque canal."))
            return
        presets = [preset for _, preset in plan]
        # Console sans aucun nom de tranche (neuve, ou tout juste remise à zéro) :
        # rien à reconnaître, on suit le fichier du kit (retour terrain du 13/12).
        if not any(str(name).strip() for name in self.names.values()):
            self._set_all({channel: preset for channel, preset in plan})
            self.status.setText(tr("Éléments placés d'après le fichier du kit."))
            return
        # Avec les noms de la console : d'abord les éléments reconnus ; un élément
        # non reconnu reprend le canal du fichier SEULEMENT s'il est resté libre
        # (sinon il écraserait un élément reconnu — retour terrain du 13/12).
        channels = auto_assign(presets, self.names, [0] * len(presets))
        used = {channel for channel in channels if channel}
        for row, (file_channel, _) in enumerate(plan):
            if not channels[row] and file_channel not in used:
                channels[row] = file_channel
                used.add(file_channel)
        pairs = list(zip(channels, presets, strict=True))
        self._set_all({ch: p for ch, p in pairs if ch in self.rows})
        missing = [element_label(p) for ch, p in pairs if ch not in self.rows]
        text = tr("Éléments placés d'après les noms de la console : vérifiez chaque ligne.")
        if missing:
            text += "\n" + tr(
                "Non placés (aucun nom ne correspond) : {elements} — choisissez leur canal à la main."
            ).format(elements=", ".join(missing))
        self.status.setText(text)

    def choose(self, channel: int, preset: Preset | None) -> None:
        """Place un élément sur un canal (None = rien)."""
        combo = self.rows[channel][0]
        combo.setCurrentIndex(0 if preset is None else combo.findData(self._data_of(preset)))

    def update_names(self, names: dict[int, str]) -> None:
        """Noms lus sur la console (à l'ouverture, puis après chaque envoi/annulation)."""
        self.names = dict(names)
        for channel, (_, _, label) in self.rows.items():
            name = self.names.get(channel, "")
            label.setText(name or (tr("(sans nom)") if self.names else "—"))
            label.setStyleSheet("" if name else f"color: {MUTED};")
        self.refresh()

    # --- Lecture par la fenêtre --------------------------------------------------
    def element_on(self, channel: int) -> Preset | None:
        data = self.rows[channel][0].currentData()
        if data is None:
            return None
        return self.neutral if data == "neutral" else self.menu[int(data)]

    def plan(self) -> list[tuple[int, Preset]]:
        return [
            (channel, preset)
            for channel in self.rows
            if (preset := self.element_on(channel)) is not None
        ]

    def mismatches(self) -> list[tuple[Preset, int]]:
        """Éléments placés sur un canal dont le nom ne leur ressemble pas."""
        return [
            (preset, channel)
            for channel, preset in self.plan()
            if not is_utility(preset)
            and self.names.get(channel)
            and not name_matches(preset, self.names[channel])
        ]

    def refresh(self, *_args) -> None:
        suspicious = {channel for _, channel in self.mismatches()}
        for channel, (_, state, _) in self.rows.items():
            preset = self.element_on(channel)
            if channel in suspicious:
                state.setText("⚠ " + tr("nom différent"))
                state.setStyleSheet(f"color: {WARN};")
                state.setToolTip(
                    tr("Ce canal s'appelle « {name} » sur la console : est-ce bien {element} ?").format(
                        name=self.names.get(channel, ""), element=element_label(preset)
                    )
                )
            elif preset is None:
                state.setText(tr("non touché"))
                state.setStyleSheet(f"color: {MUTED};")
                state.setToolTip(tr("Ce canal ne recevra rien : ses réglages actuels restent."))
            elif is_utility(preset):
                state.setText(tr("remise à zéro"))
                state.setStyleSheet(f"color: {MUTED};")
                state.setToolTip(
                    tr("EQ plat, HPF, gate et compresseur coupés ; nom de la tranche effacé.")
                )
            else:
                state.setText("")
                state.setToolTip("")
        count = len(self.plan())
        untouched = len(self.rows) - count
        self.push_button.setEnabled(self._can_push and count > 0)
        if self._busy:
            # Retour terrain : pendant un envoi (10-15 s pour 17 canaux), la
            # fenêtre affichait « Connectez d'abord la console » — trompeur.
            hint = tr("Envoi en cours vers la console… patientez.")
        elif not self._can_push:
            hint = tr("Connectez d'abord la console pour pouvoir envoyer.")
        elif count == 0:
            hint = tr("Choisissez au moins un élément à envoyer.")
        else:
            sent = (
                tr("1 canal à envoyer")
                if count == 1
                else tr("{count} canaux à envoyer").format(count=count)
            )
            kept = (
                tr("1 non touché")
                if untouched == 1
                else tr("{count} non touchés").format(count=untouched)
            )
            hint = f"{sent}, {kept}."
            if suspicious:
                n = len(suspicious)
                hint += "  ⚠ " + (
                    tr("1 nom à vérifier.") if n == 1 else tr("{count} noms à vérifier.").format(count=n)
                )
        self.hint.setText(hint)
        self.push_button.setToolTip(hint)

    def set_console_ready(
        self, ready: bool, can_undo: bool, kits: int = 0, *, busy: bool = False
    ) -> None:
        self._can_push = ready
        self._busy = busy
        self.undo_button.setEnabled(ready and can_undo)
        if can_undo:
            tip = tr("Remet tous les canaux du dernier kit comme avant son envoi.")
            if kits == 2:
                tip += " " + tr("Encore 1 kit avant lui.")
            elif kits > 2:
                tip += " " + tr("Encore {count} kits avant lui.").format(count=kits - 1)
        elif kits:
            tip = tr("Un canal du dernier kit a été retouché seul : annulez-le d'abord.")
        else:
            tip = tr("Aucun kit envoyé pour l'instant : rien à annuler.")
        self.undo_button.setToolTip(tip)
        self.assoc_button.setEnabled(bool(self.names))
        self.refresh()

    def show_status(self, text: str) -> None:
        self.status.setText(text)
