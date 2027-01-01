"""Gestes vers la console dans la fenêtre : connexion, canal, Pousser, Annuler.

Mixin de InspireAirWindow (milestone 2). Décisions actées avec l'utilisateur
(décembre 2026) :
- connexion : recherche automatique sur le réseau + IP saisissable, mémorisée ;
- mode Novice : confirmation avant chaque envoi (et avant chaque annulation) ;
  mode Pro : envoi direct — l'undo reste toujours disponible ;
- mode Pro : petits boutons des blocs (HPF, EQ, Comp, Gate, Config) dans la
  vue détail ; en Novice, tout le preset est envoyé.

Toute la logique et les garde-fous viennent de `services` (via le
contrôleur) : la fenêtre ne fait que demander, confirmer et afficher.
"""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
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
from inspireair.gui.grab_dialog import GrabDialog
from inspireair.gui.kit_dialog import KitDialog, element_label
from inspireair.gui.library import personal_preset_path
from inspireair.gui.widgets import BlockChip
from inspireair.i18n import tr
from inspireair.kit import list_kits
from inspireair.model import BLOCKS, Preset
from inspireair.snapshot import UNDO_DEPTH
from inspireair.storage import save_preset

LED_ON, LED_OFF, LED_WAIT = "#22c55e", "#ef4444", "#f59e0b"
COMPARE_SHOWN = 8  # écarts affichés d'emblée ; la liste complète est dans les détails

# Canaux de la XR18 : 1 à 16, puis le retour aux stéréo (17-18) sous 17.
CHANNELS: list[tuple[str, int]] = [(f"{n:02d}", n) for n in range(1, 17)] + [("Aux", 17)]


def block_label(block: str) -> str:
    """Nom affiché d'un bloc de réglages (cases du mode Pro)."""
    return {
        "config": tr("Nom/couleur"),
        "hpf": tr("HPF"),
        "eq": tr("EQ"),
        "comp": tr("Comp"),
        "gate": tr("Gate"),
    }.get(block, block)


def remaining_text(depth: int, kit: bool = False) -> str:
    """Ce qu'il reste à annuler, pour la confirmation (« 3 retours possibles… »)."""
    if kit:
        if depth <= 1:
            return tr("C'est le dernier kit annulable.")
        return tr("{count} kits annulables à la suite, celui-ci compris.").format(count=depth)
    if depth <= 1:
        return tr("C'est le dernier retour possible : le canal retrouvera le plus ancien état connu.")
    return tr("{count} retours possibles sur ce canal, celui-ci compris.").format(count=depth)


def kit_duration(plan: list[tuple[int, Preset]]) -> int:
    """Durée approximative d'un envoi de kit sur une vraie console, en secondes.

    Un réglage toutes les 15 ms (rythme qui ne sature pas la console), plus la
    lecture de chaque canal, avant (sauvegarde) et après (vérification).
    """
    messages = sum(len(services.plan_push(preset, channel).items) for channel, preset in plan)
    return max(2, round(messages * 0.015 + len(plan) * 0.6 + 1))


def undo_hint(where: str, depth: int) -> str:
    """Infobulle d'Annuler : combien de retours restent sur ce canal."""
    if depth == 0:
        return tr("Rien à annuler sur {where}.").format(where=where)
    if depth == 1:
        return tr(
            "Remet {where} comme avant le dernier envoi (Ctrl+Z) — c'est le dernier retour possible."
        ).format(where=where)
    return tr(
        "Remet {where} comme avant le dernier envoi (Ctrl+Z) — encore {count} retours possibles "
        "(clics successifs)."
    ).format(where=where, count=depth)


def canaux(count: int) -> str:
    return tr("1 canal") if count == 1 else tr("{count} canaux").format(count=count)


def channel_text(channel: int, names: dict[int, str]) -> str:
    """Libellé d'un canal : « 12 · Lead Guitar » si son nom est connu, sinon « Canal 12 »."""
    name = names.get(channel, "")
    if channel >= 17:
        return tr("Aux G/D · {name}").format(name=name) if name else tr("Aux G/D (17-18)")
    if name:
        return f"{channel:02d} · {name}"
    return tr("Canal {number}").format(number=channel)


class ConsoleActionsMixin:
    """Connexion, sélecteur de canal, Pousser / Annuler, cases de blocs Pro."""

    console: ConsoleController

    # --- Construction ---------------------------------------------------------
    def _build_channel_selector(self) -> QWidget:
        """Sélecteur de canal cible + bouton ↻ pour relire les noms des tranches."""
        row_widget = QWidget()
        row = QHBoxLayout(row_widget)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        row.addWidget(self._build_channel_combo(), stretch=1)
        self.btn_refresh = QPushButton("↻")
        self.btn_refresh.setObjectName("MesTranches")
        self.btn_refresh.setFixedWidth(34)
        self.btn_refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_refresh.setEnabled(False)
        self.btn_refresh.clicked.connect(self.refresh_channel_names)
        row.addWidget(self.btn_refresh)
        return row_widget

    def _build_channel_combo(self) -> QComboBox:
        self.channel_names: dict[int, str] = {}
        self.channel_combo = QComboBox()
        self.channel_combo.setObjectName("ChannelCombo")
        for _, channel in CHANNELS:
            self.channel_combo.addItem(channel_text(channel, {}), channel)
        saved = int(self._settings.value("console/canal", 1) or 1)
        index = next((i for i, (_, ch) in enumerate(CHANNELS) if ch == saved), 0)
        self.channel_combo.setCurrentIndex(index)
        self.channel_combo.setToolTip(tr("Canal de la console qui recevra le preset."))
        self.channel_combo.currentIndexChanged.connect(self._channel_changed)
        return self.channel_combo

    def _build_secondary_actions(self) -> QHBoxLayout:
        """Aspirer / Comparer : boutons normaux (les gros sont réservés à Pousser/Annuler)."""
        row = QHBoxLayout()
        row.setSpacing(6)
        self.btn_grab = QPushButton(tr("Aspirer…"))
        self.btn_compare = QPushButton(tr("Comparer"))
        for button in (self.btn_grab, self.btn_compare):
            button.setObjectName("MesTranches")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setEnabled(False)
            row.addWidget(button)
        return row

    def _build_console_status(self, bar) -> None:
        self.status_led = QLabel("●")
        self.status_console = QLabel(tr("Console : non connectée"))
        self.console_button = QPushButton(tr("Console…"))
        self.console_button.setObjectName("ModeButton")
        self.console_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.console_button.setToolTip(
            tr("Rechercher la console sur le réseau ou saisir son adresse IP.")
        )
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
        self.console.undo_checked.connect(self._on_undo_checked)
        self.console.busy_changed.connect(lambda _busy: self.refresh_actions())
        self.console.names_loaded.connect(self._on_names_loaded)
        self.btn_push.clicked.connect(self.push_current)
        self.btn_undo.clicked.connect(self.undo_current)
        self.btn_grab.clicked.connect(self.grab_current)
        self.btn_compare.clicked.connect(self.compare_current)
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
        self.status_console.setText(tr("Connexion à {host}…").format(host=host))
        self.console.connect_to(host)

    def _on_connected(self, info: ConsoleInfo) -> None:
        self._settings.setValue("console/hote", info.host)
        self._set_led(LED_ON)
        self.status_console.setText(info.label())
        self.status_console.setToolTip(
            tr("Console connectée : {name}").format(name=info.name or info.host)
        )
        self.refresh_actions()

    def _on_names_loaded(self, names: dict[int, str]) -> None:
        """Affiche le nom de chaque tranche dans le sélecteur : « 12 · Lead Guitar »."""
        self.channel_names.update(names)
        # Après un envoi ou une annulation, la colonne « Sur la console » du
        # dialogue Kit suit l'état réel (sinon ⚠ et confirmation divergeaient).
        if getattr(self, "kit_dialog", None) is not None:
            self.kit_dialog.update_names(self.channel_names)
        if len(names) > 1:  # relecture complète (connexion ou bouton ↻)
            self.statusBar().showMessage(tr("Noms des tranches à jour."), 4000)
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
        self.status_console.setText(tr("Console : non connectée"))
        self.status_console.setToolTip(reason)
        if reason and reason != tr("Déconnecté."):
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
        self._refresh_kit_dialog()
        console = self.console
        ready = console.is_connected and not console.busy
        has_preset = self.current_preset() is not None
        self.btn_push.setEnabled(ready and has_preset)
        self.btn_undo.setEnabled(ready and console.can_undo(self.selected_channel()))
        self.btn_grab.setEnabled(ready)
        self.btn_compare.setEnabled(ready and has_preset)
        self.btn_refresh.setEnabled(ready)
        self.btn_refresh.setToolTip(
            tr(
                "Relire les noms des tranches sur la console (après un renommage "
                "dans X-Air Edit, par exemple)."
            )
            if console.is_connected
            else tr("Connectez d'abord la console (bouton « Console… » en bas).")
        )
        if not console.is_connected:
            hint = tr("Connectez d'abord la console (bouton « Console… » en bas).")
            for button in (self.btn_push, self.btn_undo, self.btn_grab, self.btn_compare):
                button.setToolTip(hint)
        else:
            self.btn_grab.setToolTip(
                tr("Lit le réglage de {where} et le range dans « Mes tranches ».").format(
                    where=self.channel_label()
                )
            )
            self.btn_compare.setToolTip(
                tr("Montre ce qui diffère entre le preset affiché et {where}.").format(
                    where=self.channel_label()
                )
                if has_preset
                else tr("Ouvrez un preset pour le comparer à la console.")
            )
            self.btn_push.setToolTip(
                tr("Envoie le preset affiché sur {where} (Ctrl+Entrée).").format(
                    where=self.channel_label()
                )
                if has_preset
                else tr("Ouvrez un preset pour pouvoir le pousser.")
            )
            self.btn_undo.setToolTip(
                undo_hint(self.channel_label(), console.undo_depth(self.selected_channel()))
            )

    def _channel_changed(self, _index: int) -> None:
        self._settings.setValue("console/canal", self.selected_channel())
        self.refresh_actions()

    # --- Cases de blocs (mode Pro) --------------------------------------------
    def build_block_checks(self, preset: Preset) -> QWidget:
        """Un bouton par bloc présent dans le preset, tous actifs au départ."""
        row_widget = QWidget()
        row = QHBoxLayout(row_widget)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(QLabel(tr("Blocs à envoyer :")))
        self.block_checks: dict[str, BlockChip] = {}
        for block in BLOCKS:
            if block not in preset.blocks():
                continue
            check = BlockChip(block_label(block))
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
            self.alert(tr("Rien à envoyer"), tr("Cochez au moins un bloc à envoyer."))
            return
        try:
            plan = services.plan_push(preset, channel, blocks)
        except services.ServiceError as exc:
            self.alert(tr("Envoi impossible"), str(exc))
            return
        if self.mode == "novice":
            text = (
                tr(
                    "Pousser « {title} » sur {where} ?\n\n"
                    "L'état actuel du canal sera d'abord sauvegardé : le bouton "
                    "« Annuler » permettra d'y revenir.\n"
                    "Le gain d'entrée et le fader ne sont jamais modifiés."
                ).format(title=title, where=self.channel_label())
            )
            if plan.skipped:
                text += (
                    "\n\n"
                    + tr("Cette tranche n'a pas de {blocks} : ces réglages seront ignorés.").format(
                        blocks=", ".join(plan.skipped)
                    )
                )
            if not self.confirm(tr("Pousser le preset"), text, tr("Pousser")):
                return
        self.statusBar().showMessage(tr("Envoi vers {where}…").format(where=self.channel_label()))
        self.console.push(preset, channel, blocks)

    def undo_current(self) -> None:
        if not self.btn_undo.isEnabled():
            return
        self.statusBar().showMessage(
            tr("Vérification de {where} avant d'annuler…").format(where=self.channel_label())
        )
        self.console.check_undo("undo", [self.selected_channel()])

    def _on_undo_checked(self, kind: str, check: services.UndoCheck) -> None:
        """La console a été relue : demander confirmation si besoin, puis annuler."""
        self.statusBar().clearMessage()
        if kind == "kit_undo":
            self._confirm_undo_kit(check)
        else:
            self._confirm_undo(check)

    def _undo_warnings(self, check: services.UndoCheck) -> list[str]:
        """Ce qui doit être lu avant d'annuler, même en mode Pro."""
        warnings = []
        # Sauvegarde venue d'une autre console : on prévient, même en Pro.
        origin = self.console.undo_warning(check.channels)
        if origin:
            warnings.append(origin)
        if check.old:
            sent = check.saved_at.astimezone()
            warnings.append(
                tr("Envoi ancien : {date} à {hour}. Ce n'est pas un envoi récent.").format(
                    date=f"{sent:%d/%m/%Y}", hour=f"{sent:%H:%M}"
                )
            )
        if check.changed:
            lines = self._changed_lines(check)
            shown = lines[:COMPARE_SHOWN] + (["…"] if len(lines) > COMPARE_SHOWN else [])
            warnings.append(
                tr("La console a changé depuis cet envoi. Ces réglages plus récents seront perdus :")
                + "".join(f"\n• {line}" for line in shown)
            )
        if check.unknown:
            where = ", ".join(channel_text(ch, self.channel_names) for ch in check.unknown)
            warnings.append(
                tr(
                    "Impossible de vérifier si la console a changé depuis ({where}) : cette "
                    "sauvegarde vient d'une version précédente d'InspireAir."
                ).format(where=where)
            )
        return warnings

    def _changed_lines(self, check: services.UndoCheck) -> list[str]:
        """Un seul canal : ses réglages ; un kit : les canaux, et combien de réglages."""
        if len(check.channels) == 1:
            return check.changed[check.channels[0]]
        return [
            f"{channel_text(channel, self.channel_names)} ("
            + (
                tr("1 réglage")
                if len(settings) == 1
                else tr("{count} réglages").format(count=len(settings))
            )
            + ")"
            for channel, settings in check.changed.items()
        ]

    def _confirm_restore(self, title: str, check: services.UndoCheck, question: str) -> bool:
        """Confirmation commune aux deux Annuler ; en Pro, seulement s'il y a un risque."""
        warnings = self._undo_warnings(check)
        if self.mode != "novice" and not warnings:
            return True
        text = "".join(f"⚠ {warning}\n\n" for warning in warnings) + question
        if check.saved_at and not check.old:
            sent = check.saved_at.astimezone()
            today = sent.date() == datetime.now().astimezone().date()
            text += "\n\n" + (
                tr("Envoyé aujourd'hui à {hour}.").format(hour=f"{sent:%H:%M}")
                if today
                else tr("Envoyé le {date} à {hour}.").format(
                    date=f"{sent:%d/%m/%Y}", hour=f"{sent:%H:%M}"
                )
            )
        return self.confirm(
            title, text, tr("Restaurer quand même") if warnings else tr("Restaurer")
        )

    def _confirm_undo(self, check: services.UndoCheck) -> None:
        channel = check.channels[0]
        where = channel_text(channel, self.channel_names)
        question = (
            tr("Remettre {where} tel qu'il était avant le dernier envoi ?").format(where=where)
            + "\n\n"
            + remaining_text(self.console.undo_depth(channel))
        )
        if not self._confirm_restore(tr("Annuler le dernier envoi"), check, question):
            return
        self.statusBar().showMessage(tr("Restauration de {where}…").format(where=where))
        self.console.undo(channel)

    def refresh_channel_names(self) -> None:
        if not self.btn_refresh.isEnabled():
            return
        self.statusBar().showMessage(tr("Lecture des noms des tranches…"))
        self.console.refresh_names()

    # --- Kit complet -----------------------------------------------------------
    kit_dialog: KitDialog | None = None

    # Pile des kits envoyés (le plus récent en dernier) : Annuler le kit les
    # remonte un par un, comme Annuler remonte l'historique d'un canal.
    def kit_history(self) -> list[dict]:
        raw = self._settings.value("console/kits", "") or ""
        try:
            history = json.loads(str(raw)) if raw else []
        except ValueError:
            history = []
        if not history:  # réglage d'une version précédente : un seul kit, sans identifiant
            legacy = str(self._settings.value("console/dernier_kit", "") or "")
            channels = [int(p) for p in legacy.split(",") if p.strip().isdigit()]
            history = [{"group": None, "channels": channels}] if channels else []
        return [entry for entry in history if entry.get("channels")]

    def _save_kit_history(self, history: list[dict]) -> None:
        self._settings.setValue("console/kits", json.dumps(history[-UNDO_DEPTH:]))
        self._settings.remove("console/dernier_kit")

    def last_kit(self) -> dict | None:
        history = self.kit_history()
        return history[-1] if history else None

    def last_kit_channels(self) -> list[int]:
        kit = self.last_kit()
        return list(kit["channels"]) if kit else []

    def open_kit_dialog(self, section: str | None = None) -> None:
        kits = list_kits(section=section)
        if not kits:
            self.alert(tr("Kit complet"), tr("Aucun kit disponible pour cette section."))
            return
        sections = {s for kit in kits for s in kit.sections}
        elements = [p for s in sorted(sections) for _, p in self.library.get(s, [])]
        neutral = next(
            (p for _, p in self.library.get("Divers", []) if p.element == "Tranche neutre"), None
        )
        self.kit_dialog = KitDialog(
            kits,
            elements,
            [channel for _, channel in CHANNELS],
            dict(self.channel_names),  # état de la console avant envoi
            neutral,
            self,
        )
        self.kit_dialog.push_requested.connect(self.push_kit)
        self.kit_dialog.undo_requested.connect(self.undo_kit)
        self.kit_dialog.finished.connect(lambda _result: setattr(self, "kit_dialog", None))
        self._refresh_kit_dialog()
        self.run_kit_dialog(self.kit_dialog)

    def run_kit_dialog(self, dialog: KitDialog) -> None:
        """Affiche le dialogue (remplaçable en test, où il reste ouvert sans bloquer)."""
        dialog.exec()

    def _refresh_kit_dialog(self) -> None:
        dialog = getattr(self, "kit_dialog", None)
        if dialog is None:
            return
        ready = self.console.is_connected and not self.console.busy
        kit = self.last_kit()
        can_undo = bool(kit) and self.console.can_undo_kit(kit["channels"], kit.get("group"))
        dialog.set_console_ready(
            ready,
            can_undo,
            len(self.kit_history()),
            busy=self.console.is_connected and self.console.busy,
        )

    def push_kit(self) -> None:
        dialog = self.kit_dialog
        plan = dialog.plan()
        if not plan or not dialog.push_button.isEnabled():
            return
        try:
            services.plan_kit(plan)
        except services.ServiceError as exc:
            self.alert(tr("Envoi impossible"), str(exc))
            return
        mismatches = dialog.mismatches()
        if self.mode == "novice" or mismatches:
            names = dialog.names  # mêmes noms que le tableau et que les ⚠
            lines = "\n".join(
                f"• {element_label(preset)} → {channel_text(channel, names)}"
                for channel, preset in plan
            )
            untouched = len(dialog.rows) - len(plan)
            text = (
                tr("Pousser le kit « {kit} » sur {channels} ?").format(
                    kit=dialog.kit.name, channels=canaux(len(plan))
                )
                + f"\n\n{lines}\n\n"
                + tr("Les {count} autres canaux ne sont pas touchés.").format(count=untouched)
                + "\n"
                + tr(
                    "L'état actuel de ces canaux sera d'abord sauvegardé : « Annuler le kit » "
                    "permettra d'y revenir. Le gain d'entrée et les faders ne sont jamais modifiés."
                )
            )
            if mismatches:
                text += "\n\n⚠ " + tr("Nom différent sur la console :") + "\n" + "\n".join(
                    f"• {element_label(preset)} → « {names.get(channel, '')} »"
                    for preset, channel in mismatches
                )
            # En Pro, la confirmation n'apparaît qu'en cas de nom suspect.
            if not self.confirm(tr("Pousser le kit"), text, tr("Pousser le kit")):
                return
        seconds = kit_duration(plan)
        dialog.show_status(
            tr("Envoi du kit en cours sur {channels}… environ {seconds} secondes, patientez.").format(
                channels=canaux(len(plan)), seconds=seconds
            )
        )
        self.console.push_kit(plan)

    def undo_kit(self) -> None:
        kit = self.last_kit()
        if kit is None:
            return
        channels = list(kit["channels"])
        if not self.console.can_undo_kit(channels, kit.get("group")):
            self.alert(
                tr("Annuler le kit"),
                tr(
                    "Un canal de ce kit a été modifié seul après le kit : annulez d'abord ce "
                    "canal avec « Annuler » (panneau de gauche), puis réessayez."
                ),
            )
            return
        if self.kit_dialog is not None:
            self.kit_dialog.show_status(tr("Vérification de la console avant d'annuler…"))
        self.console.check_undo("kit_undo", channels)

    def _confirm_undo_kit(self, check: services.UndoCheck) -> None:
        if self.kit_dialog is not None:
            self.kit_dialog.show_status("")
        kit = self.last_kit()
        if kit is None or list(kit["channels"]) != check.channels:
            return
        channels = check.channels
        where = ", ".join(channel_text(channel, self.channel_names) for channel in channels)
        question = (
            (
                tr("Remettre ce canal comme avant le kit ?")
                if len(channels) == 1
                else tr("Remettre ces {count} canaux comme avant le kit ?").format(
                    count=len(channels)
                )
            )
            + f"\n\n{where}\n\n"
            + remaining_text(len(self.kit_history()), kit=True)
        )
        title = tr("Annuler un kit ancien") if check.old else tr("Annuler le kit")
        if not self._confirm_restore(title, check, question):
            return
        if self.kit_dialog is not None:
            self.kit_dialog.show_status(
                tr("Restauration du kit en cours sur {channels}… patientez.").format(
                    channels=canaux(len(channels))
                )
            )
        self.console.undo_kit(channels, kit.get("group"))

    # --- Aspirer / Comparer ---------------------------------------------------
    def grab_current(self) -> None:
        if not self.btn_grab.isEnabled():
            return
        self._grab_channel = self.selected_channel()
        self.statusBar().showMessage(tr("Lecture de {where}…").format(where=self.channel_label()))
        self.console.grab(self._grab_channel)

    def compare_current(self) -> None:
        current = self.current_preset()
        if current is None or not self.btn_compare.isEnabled():
            return
        self._compare_title = current[1]
        self.statusBar().showMessage(tr("Lecture de {where}…").format(where=self.channel_label()))
        self.console.compare(current[0], self.selected_channel(), self.selected_blocks())

    def ask_grab_details(self, captured: Preset, where: str) -> dict | None:
        """Dialogue de rangement ; None si l'utilisateur renonce (remplaçable en test)."""
        name = self.channel_names.get(self._grab_channel, "")
        dialog = GrabDialog(
            captured,
            where,
            section=getattr(self, "_current_section", ""),
            element=name,
            source=self.console.info.label() if self.console.info else "",
            parent=self,
        )
        return dialog.values() if dialog.exec() else None

    def _save_grabbed(self, captured: Preset) -> None:
        where = channel_text(self._grab_channel, self.channel_names)
        self.statusBar().clearMessage()
        details = self.ask_grab_details(captured, where)
        if details is None:
            return
        preset = replace(captured, **details)
        path = personal_preset_path(preset)
        if path.exists() and not self.confirm(
            tr("Remplacer la tranche ?"),
            tr(
                "« Mes tranches » contient déjà {file}.\nLa remplacer par ce nouveau réglage ?"
            ).format(file=path.name),
            tr("Remplacer"),
        ):
            return
        save_preset(preset, path)
        self.open_personal()
        self.statusBar().showMessage(
            tr("{where} aspirée → Mes tranches › {element}").format(
                where=where, element=preset.element
            ),
            15000,
        )

    def _show_comparison(self, report) -> None:
        where = channel_text(report.channel, self.channel_names)
        self.statusBar().clearMessage()
        title = getattr(self, "_compare_title", "le preset")
        if report.identical:
            self.inform(
                tr("Comparer"),
                "✓ "
                + tr("{where} correspond au preset « {title} »\n(à un demi-cran de console près).").format(
                    where=where, title=title
                ),
            )
            return
        sentences = [f"• {d.sentence()}" for d in report.differences]
        count = len(sentences)
        head = (
            tr("1 écart entre « {title} » et {where} :")
            if count == 1
            else tr("{count} écarts entre « {title} » et {where} :")
        )
        text = head.format(count=count, title=title, where=where) + "\n\n"
        text += "\n".join(sentences[:COMPARE_SHOWN])
        details = ""
        if count > COMPARE_SHOWN:
            rest = count - COMPARE_SHOWN
            text += "\n" + (
                tr("… et 1 autre (voir les détails).")
                if rest == 1
                else tr("… et {count} autres (voir les détails).").format(count=rest)
            )
            details = "\n".join(sentences)
        self.inform(tr("Comparer"), text, details)

    def _on_task_done(self, kind: str, report) -> None:
        if kind in ("kit", "kit_undo"):
            channels = [c.channel for c in report.channels]
            history = self.kit_history()
            if kind == "kit" and report.interrupted:
                history.append({"group": report.group, "channels": channels})
                message = tr(
                    "Envoi interrompu : le kit n'a touché que {channels}, le dernier peut-être "
                    "en partie. Reconnectez la console, puis « Annuler le kit » les remettra "
                    "comme avant."
                ).format(channels=canaux(len(channels)))
            elif kind == "kit_undo" and not report.restored:
                message = self._undo_incomplete_text()
            elif kind == "kit":
                history.append({"group": report.group, "channels": channels})
                message = tr(
                    "Kit envoyé : {channels}, {count} réglages, état précédent sauvegardé."
                ).format(channels=canaux(len(channels)), count=report.sent)
            else:
                history = history[:-1]
                message = (
                    tr("Kit annulé : 1 canal restauré.")
                    if len(channels) == 1
                    else tr("Kit annulé : {count} canaux restaurés.").format(count=len(channels))
                )
                if history:
                    message += " " + (
                        tr("Encore 1 kit annulable.")
                        if len(history) == 1
                        else tr("Encore {count} kits annulables.").format(count=len(history))
                    )
            self._save_kit_history(history)
            self.statusBar().showMessage(message, 15000)
            if getattr(self, "kit_dialog", None) is not None:
                self.kit_dialog.show_status(message)
            self.refresh_actions()
            self._warn_unconfirmed(report, message)
            return
        if kind == "grab":
            self._save_grabbed(report)
            return
        if kind == "compare":
            self._show_comparison(report)
            return
        where = channel_text(report.channel, self.channel_names)
        if kind == "push":
            message = tr("{where} : {count} réglages envoyés, état précédent sauvegardé.").format(
                where=where, count=report.sent
            )
            if report.skipped:
                message += " " + tr("Ignorés (absents de cette tranche) : {blocks}.").format(
                    blocks=", ".join(report.skipped)
                )
        elif not report.restored:
            message = self._undo_incomplete_text()
        else:
            message = tr("{where} restauré ({count} réglages).").format(
                where=where, count=report.sent
            ) + " " + (
                tr("C'était le plus ancien retour : le canal est à son état d'origine.")
                if not report.remaining
                else tr("Encore 1 retour possible.")
                if report.remaining == 1
                else tr("Encore {count} retours possibles.").format(count=report.remaining)
            )
        self.statusBar().showMessage(message, 15000)
        self.refresh_actions()
        self._warn_unconfirmed(report, message)

    @staticmethod
    def _undo_incomplete_text() -> str:
        return tr(
            "Restauration incomplète : la sauvegarde est gardée, annulez de nouveau pour réessayer."
        )

    def _warn_unconfirmed(self, report, message: str) -> None:
        """Un envoi incomplet ou interrompu ne doit jamais passer pour réussi."""
        interrupted = getattr(report, "interrupted", None)
        if not report.unconfirmed and not interrupted:
            return
        parts = [message]
        if report.unconfirmed:
            shown = report.unconfirmed[:COMPARE_SHOWN]
            lines = "\n".join(f"• {setting}" for setting in shown)
            if len(report.unconfirmed) > len(shown):
                lines += "\n• …"
            parts.append(
                tr("La console n'a pas confirmé ces réglages, malgré plusieurs envois :")
                + f"\n{lines}"
            )
        self.alert(tr("Envoi à vérifier"), "\n\n".join(parts))

    def _on_task_failed(self, kind: str, message: str) -> None:
        self.statusBar().clearMessage()
        title = {
            "push": tr("Envoi impossible"),
            "undo": tr("Annulation impossible"),
            "grab": tr("Lecture impossible"),
            "compare": tr("Comparaison impossible"),
            "names": tr("Lecture impossible"),
            "kit": tr("Envoi du kit impossible"),
            "kit_undo": tr("Annulation du kit impossible"),
        }.get(kind, tr("Console"))
        if kind in ("kit", "kit_undo") and getattr(self, "kit_dialog", None) is not None:
            self.kit_dialog.show_status(f"✖ {title} : {message}")  # sinon restait « en cours »
        self.alert(title, message)
        self.refresh_actions()

    # --- Dialogues (remplaçables en test) -------------------------------------
    def dialog_parent(self) -> QWidget:
        """Fenêtre au-dessus de laquelle afficher un message : la fenêtre modale
        active (ex. Kit complet) s'il y en a une — sinon le message s'ouvrait
        DERRIÈRE elle et « Pousser le kit » semblait ne rien faire."""
        return QApplication.activeModalWidget() or self

    def confirm(self, title: str, text: str, yes_label: str | None = None) -> bool:
        box = QMessageBox(QMessageBox.Icon.Question, title, text, parent=self.dialog_parent())
        yes = box.addButton(yes_label or tr("Oui"), QMessageBox.ButtonRole.AcceptRole)
        no = box.addButton(tr("Non"), QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(no)  # Entrée par réflexe ne déclenche pas d'envoi
        box.exec()
        return box.clickedButton() is yes

    def alert(self, title: str, text: str) -> None:
        QMessageBox.warning(self.dialog_parent(), title, text)

    def inform(self, title: str, text: str, details: str = "") -> None:
        box = QMessageBox(QMessageBox.Icon.Information, title, text, parent=self.dialog_parent())
        if details:
            box.setDetailedText(details)  # bouton « Montrer les détails… » (Qt en français)
        box.exec()

