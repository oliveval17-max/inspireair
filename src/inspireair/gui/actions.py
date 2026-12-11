"""Gestes vers la console dans la fenêtre : connexion, canal, Pousser, Annuler.

Mixin de InspireAirWindow (milestone 2). Décisions actées avec l'utilisateur
(décembre 2026) :
- connexion : recherche automatique sur le réseau + IP saisissable, mémorisée ;
- mode Novice : confirmation avant chaque envoi (et avant chaque annulation) ;
  mode Pro : envoi direct — l'undo reste toujours disponible ;
- mode Pro : cases à cocher des blocs (HPF, EQ, Comp, Gate, Config) dans la
  vue détail ; en Novice, tout le preset est envoyé.

Toute la logique et les garde-fous viennent de `services` (via le
contrôleur) : la fenêtre ne fait que demander, confirmer et afficher.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QWidget,
)

from inspireair import services
from inspireair.client import ConsoleInfo
from inspireair.gui.connect_dialog import ConnectDialog
from inspireair.gui.console import ConsoleController
from inspireair.model import BLOCKS, Preset

BLOCK_LABELS = {"config": "Nom/couleur", "hpf": "HPF", "eq": "EQ", "comp": "Comp", "gate": "Gate"}
LED_ON, LED_OFF, LED_WAIT = "#22c55e", "#ef4444", "#f59e0b"

CHANNELS: list[tuple[str, int]] = [(f"Canal {n}", n) for n in range(1, 17)] + [
    ("Aux G/D (17-18)", 17)
]


def channel_text(channel: int, names: dict[int, str]) -> str:
    """Libellé d'un canal : « 12 · Lead Guitar » si son nom est connu, sinon « Canal 12 »."""
    name = names.get(channel, "")
    if channel >= 17:
        return f"Aux G/D · {name}" if name else "Aux G/D (17-18)"
    return f"{channel:02d} · {name}" if name else f"Canal {channel}"


class ConsoleActionsMixin:
    """Connexion, sélecteur de canal, Pousser / Annuler, cases de blocs Pro."""

    console: ConsoleController

    # --- Construction ---------------------------------------------------------
    def _build_channel_selector(self) -> QComboBox:
        self.channel_names: dict[int, str] = {}
        self.channel_combo = QComboBox()
        self.channel_combo.setObjectName("ChannelCombo")
        for label, channel in CHANNELS:
            self.channel_combo.addItem(label, channel)
        saved = int(self._settings.value("console/canal", 1) or 1)
        index = next((i for i, (_, ch) in enumerate(CHANNELS) if ch == saved), 0)
        self.channel_combo.setCurrentIndex(index)
        self.channel_combo.setToolTip("Canal de la console qui recevra le preset.")
        self.channel_combo.currentIndexChanged.connect(self._channel_changed)
        return self.channel_combo

    def _build_console_status(self, bar) -> None:
        self.status_led = QLabel("●")
        self.status_console = QLabel("Console : non connectée")
        self.console_button = QPushButton("Console…")
        self.console_button.setObjectName("ModeButton")
        self.console_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.console_button.setToolTip("Rechercher la console sur le réseau ou saisir son adresse IP.")
        self.console_button.clicked.connect(self.open_connect_dialog)
        # Widgets permanents : un message temporaire (« 36 réglages envoyés… »)
        # ne doit jamais masquer le voyant ni le bouton Console.
        bar.addPermanentWidget(self.status_led)
        bar.addPermanentWidget(self.status_console)
        bar.addPermanentWidget(self.console_button)
        self._set_led(LED_OFF)

    def _wire_console(self) -> None:
        self.console.connected.connect(self._on_connected)
        self.console.disconnected.connect(self._on_disconnected)
        self.console.task_done.connect(self._on_task_done)
        self.console.task_failed.connect(self._on_task_failed)
        self.console.busy_changed.connect(lambda _busy: self.refresh_actions())
        self.console.names_loaded.connect(self._on_names_loaded)
        self.btn_push.clicked.connect(self.push_current)
        self.btn_undo.clicked.connect(self.undo_current)
        self.stack.currentChanged.connect(lambda _index: self.refresh_actions())
        # Raccourcis dédiés (ROADMAP) : les deux seuls gestes physiques.
        QShortcut(QKeySequence("Ctrl+Return"), self, activated=self.push_current)
        QShortcut(QKeySequence("Ctrl+Z"), self, activated=self.undo_current)
        self.refresh_actions()

    # --- Connexion ------------------------------------------------------------
    def saved_host(self) -> str:
        return str(self._settings.value("console/hote", "") or "")

    def autoconnect(self) -> None:
        """Au lancement : reconnexion à la dernière console connue, s'il y en a une."""
        if self.saved_host():
            self.connect_console(self.saved_host())

    def open_connect_dialog(self) -> None:
        dialog = ConnectDialog(self.console, self.saved_host(), self)
        if dialog.exec():
            self.connect_console(dialog.host())

    def connect_console(self, host: str) -> None:
        self._set_led(LED_WAIT)
        self.status_console.setText(f"Connexion à {host}…")
        self.console.connect_to(host)

    def _on_connected(self, info: ConsoleInfo) -> None:
        self._settings.setValue("console/hote", info.host)
        self._set_led(LED_ON)
        self.status_console.setText(info.label())
        self.status_console.setToolTip(f"Console connectée : {info.name or info.host}")
        self.refresh_actions()

    def _on_names_loaded(self, names: dict[int, str]) -> None:
        """Affiche le nom de chaque tranche dans le sélecteur : « 12 · Lead Guitar »."""
        self.channel_names.update(names)
        for index in range(self.channel_combo.count()):
            channel = int(self.channel_combo.itemData(index))
            self.channel_combo.setItemText(index, channel_text(channel, self.channel_names))
        self.refresh_actions()

    def _on_disconnected(self, reason: str) -> None:
        # Hors connexion, les noms peuvent être périmés : retour aux numéros.
        self.channel_names.clear()
        for index in range(self.channel_combo.count()):
            channel = int(self.channel_combo.itemData(index))
            self.channel_combo.setItemText(index, channel_text(channel, {}))
        self._set_led(LED_OFF)
        self.status_console.setText("Console : non connectée")
        self.status_console.setToolTip(reason)
        if reason and reason != "Déconnecté.":
            self.statusBar().showMessage(reason, 10000)
        self.refresh_actions()

    def _set_led(self, color: str) -> None:
        self.status_led.setStyleSheet(f"color: {color}; font-size: 15px; padding: 0 2px 0 6px;")

    # --- État des boutons -----------------------------------------------------
    def current_preset(self) -> tuple[Preset, str] | None:
        """Le preset affiché en détail (celui que Pousser enverrait), ou None."""
        view = getattr(self, "_last_view", None)
        if self.stack.currentIndex() != self.PAGE_DETAIL or not view or view[0] != "detail":
            return None
        _, _section, _path, preset, title = view
        return preset, title

    def selected_channel(self) -> int:
        return int(self.channel_combo.currentData())

    def channel_label(self) -> str:
        return self.channel_combo.currentText()

    def refresh_actions(self) -> None:
        console = self.console
        ready = console.is_connected and not console.busy
        has_preset = self.current_preset() is not None
        self.btn_push.setEnabled(ready and has_preset)
        self.btn_undo.setEnabled(ready and console.can_undo(self.selected_channel()))
        if not console.is_connected:
            hint = "Connectez d'abord la console (bouton « Console… » en bas)."
            self.btn_push.setToolTip(hint)
            self.btn_undo.setToolTip(hint)
        else:
            self.btn_push.setToolTip(
                f"Envoie le preset affiché sur {self.channel_label()} (Ctrl+Entrée)."
                if has_preset
                else "Ouvrez un preset pour pouvoir le pousser."
            )
            self.btn_undo.setToolTip(
                f"Remet {self.channel_label()} comme avant le dernier envoi (Ctrl+Z)."
            )

    def _channel_changed(self, _index: int) -> None:
        self._settings.setValue("console/canal", self.selected_channel())
        self.refresh_actions()

    # --- Cases de blocs (mode Pro) --------------------------------------------
    def build_block_checks(self, preset: Preset) -> QWidget:
        """Une case par bloc présent dans le preset, toutes cochées au départ."""
        row_widget = QWidget()
        row = QHBoxLayout(row_widget)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(QLabel("Blocs à envoyer :"))
        self.block_checks: dict[str, QCheckBox] = {}
        for block in BLOCKS:
            if block not in preset.blocks():
                continue
            check = QCheckBox(BLOCK_LABELS[block])
            check.setChecked(True)
            self.block_checks[block] = check
            row.addWidget(check)
        row.addStretch(1)
        return row_widget

    def selected_blocks(self) -> set[str] | None:
        """Blocs cochés en mode Pro ; None = tout le preset (mode Novice)."""
        if self.mode != "pro" or not getattr(self, "block_checks", None):
            return None
        return {block for block, check in self.block_checks.items() if check.isChecked()}

    # --- Pousser / Annuler ----------------------------------------------------
    def push_current(self) -> None:
        current = self.current_preset()
        if current is None or not self.btn_push.isEnabled():
            return
        preset, title = current
        channel = self.selected_channel()
        blocks = self.selected_blocks()
        if blocks is not None and not blocks:
            self.alert("Rien à envoyer", "Cochez au moins un bloc à envoyer.")
            return
        try:
            plan = services.plan_push(preset, channel, blocks)
        except services.ServiceError as exc:
            self.alert("Envoi impossible", str(exc))
            return
        if self.mode == "novice":
            text = (
                f"Pousser « {title} » sur {self.channel_label()} ?\n\n"
                "L'état actuel du canal sera d'abord sauvegardé : le bouton "
                "« Annuler » permettra d'y revenir.\n"
                "Le gain d'entrée et le fader ne sont jamais modifiés."
            )
            if plan.skipped:
                text += (
                    f"\n\nCette tranche n'a pas de {', '.join(plan.skipped)} : "
                    "ces réglages seront ignorés."
                )
            if not self.confirm("Pousser le preset", text, "Pousser"):
                return
        self.statusBar().showMessage(f"Envoi vers {self.channel_label()}…")
        self.console.push(preset, channel, blocks)

    def undo_current(self) -> None:
        if not self.btn_undo.isEnabled():
            return
        if self.mode == "novice" and not self.confirm(
            "Annuler le dernier envoi",
            f"Remettre {self.channel_label()} tel qu'il était avant le dernier envoi ?",
            "Restaurer",
        ):
            return
        self.statusBar().showMessage(f"Restauration de {self.channel_label()}…")
        self.console.undo(self.selected_channel())

    def _on_task_done(self, kind: str, report) -> None:
        where = channel_text(report.channel, self.channel_names)
        if kind == "push":
            message = f"{where} : {report.sent} réglages envoyés, état précédent sauvegardé."
            if report.skipped:
                message += f" Ignorés (absents de cette tranche) : {', '.join(report.skipped)}."
        else:
            message = f"{where} restauré ({report.sent} réglages)."
        self.statusBar().showMessage(message, 15000)
        self.refresh_actions()

    def _on_task_failed(self, kind: str, message: str) -> None:
        self.statusBar().clearMessage()
        title = "Envoi impossible" if kind == "push" else "Annulation impossible"
        self.alert(title, message)
        self.refresh_actions()

    # --- Dialogues (remplaçables en test) -------------------------------------
    def confirm(self, title: str, text: str, yes_label: str = "Oui") -> bool:
        box = QMessageBox(QMessageBox.Icon.Question, title, text, parent=self)
        yes = box.addButton(yes_label, QMessageBox.ButtonRole.AcceptRole)
        no = box.addButton("Non", QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(no)  # Entrée par réflexe ne déclenche pas d'envoi
        box.exec()
        return box.clickedButton() is yes

    def alert(self, title: str, text: str) -> None:
        QMessageBox.warning(self, title, text)

