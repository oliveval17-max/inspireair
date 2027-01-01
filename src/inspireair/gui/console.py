"""Contrôleur console de la GUI : connexion, recherche, push et undo.

Tout passe par `inspireair.services` — exactement le même code et les mêmes
garde-fous que le CLI. Le réseau peut prendre plusieurs secondes (attente
de réponse, une quinzaine de millisecondes entre deux messages) : chaque
geste tourne donc dans un fil d'exécution séparé, pour que la fenêtre ne se
fige jamais ; le résultat revient par des signaux Qt.

En test, ``synchronous=True`` exécute tout sur place, avec un faux client.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal

from inspireair import services
from inspireair.client import ConsoleInfo, XAirClient, XAirError, discover
from inspireair.i18n import tr
from inspireair.model import Preset, PresetError
from inspireair.snapshot import find_undo, undo_depth

ClientFactory = Callable[[str], Any]


class _Task(QRunnable):
    def __init__(self, job: Callable[[], None]) -> None:
        super().__init__()
        self._job = job

    def run(self) -> None:
        self._job()


class ConsoleController(QObject):
    """État de la connexion et gestes vers la console, sans aucun widget."""

    connected = Signal(object)  # ConsoleInfo
    disconnected = Signal(str)  # raison, à afficher
    discovered = Signal(list)  # list[ConsoleInfo]
    task_done = Signal(str, object)  # ("push" | "undo", PushReport)
    task_failed = Signal(str, str)  # (geste, message à afficher)
    busy_changed = Signal(bool)
    # object et non dict : Qt convertirait les clés entières (canaux) en texte.
    undo_checked = Signal(str, object)  # ("undo" | "kit_undo", UndoCheck), avant d'annuler
    names_loaded = Signal(object)  # {canal: nom de tranche} lus sur la console
    # Internes : une tâche de fond ne modifie jamais l'état elle-même, elle le
    # DEMANDE au fil de l'interface (revue Mistral n° 4). Émis depuis un autre
    # fil, ces signaux sont mis en file et traités dans l'ordre d'émission,
    # donc toujours avant connected / disconnected émis juste après.
    _state_requested = Signal(object, object)  # (client, info)
    _idle_requested = Signal()

    def __init__(
        self,
        client_factory: ClientFactory = XAirClient,
        *,
        discover_fn: Callable[[], list[ConsoleInfo]] = discover,
        synchronous: bool = False,
        snapshot_dir: Path | None = None,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._client_factory = client_factory
        self._discover = discover_fn
        self._synchronous = synchronous
        self._snapshot_dir = snapshot_dir
        self._pool = QThreadPool.globalInstance()
        self.client: Any = None
        self.info: ConsoleInfo | None = None
        self.busy = False
        self._state_requested.connect(self._apply_state)
        self._idle_requested.connect(self._set_idle)

    # --- État -----------------------------------------------------------------
    @property
    def is_connected(self) -> bool:
        return self.info is not None

    def can_undo(self, channel: int) -> bool:
        return find_undo(channel, self._snapshot_dir) is not None

    def undo_depth(self, channel: int) -> int:
        """Retours encore possibles sur ce canal (Annuler à plusieurs niveaux)."""
        return undo_depth(channel, self._snapshot_dir)

    def _run(self, job: Callable[[], None]) -> None:
        if self._synchronous:
            job()
        else:
            self._pool.start(_Task(job))

    def _apply_state(self, client: Any, info: ConsoleInfo | None) -> None:
        self.client, self.info = client, info

    def _set_idle(self) -> None:
        self._set_busy(False)

    def _set_busy(self, busy: bool) -> None:
        self.busy = busy
        self.busy_changed.emit(busy)

    # --- Connexion ------------------------------------------------------------
    def connect_to(self, host: str) -> None:
        host = host.strip()
        if not host:
            self.disconnected.emit(tr("Aucune adresse IP saisie."))
            return
        self._set_busy(True)

        def job() -> None:
            try:
                client = self._client_factory(host)
                info = services.connect_console(client)
            except (services.ServiceError, OSError, ValueError) as exc:
                self._state_requested.emit(None, None)
                self.disconnected.emit(str(exc))
            else:
                self._state_requested.emit(client, info)
                self.connected.emit(info)
                self.names_loaded.emit(services.read_channel_names(client))
            finally:
                self._idle_requested.emit()

        self._run(job)

    def disconnect(self) -> None:
        self.client, self.info = None, None
        self.disconnected.emit(tr("Déconnecté."))

    def refresh_names(self) -> None:
        """Relit les noms des tranches (bouton ↻) ; résultat par `names_loaded`."""
        if self.busy or not self.is_connected:
            return
        self._set_busy(True)

        def job() -> None:
            try:
                services.ensure_reachable(self.client)  # sinon 17 attentes de 2 s
                names = services.read_channel_names(self.client)
            except services.ConsoleUnreachable as exc:
                self._state_requested.emit(None, None)
                self.task_failed.emit("names", str(exc))
                self.disconnected.emit(str(exc))
            else:
                self.names_loaded.emit(names)
            finally:
                self._idle_requested.emit()

        self._run(job)

    def search(self) -> None:
        """Recherche des consoles sur le réseau ; résultat par `discovered`."""

        def job() -> None:
            try:
                found = self._discover()
            except OSError:
                found = []
            self.discovered.emit(found)

        self._run(job)

    # --- Gestes ---------------------------------------------------------------
    def push(self, preset: Preset, channel: int, blocks: set[str] | None = None) -> None:
        self._gesture(
            "push",
            lambda: services.push_preset(
                self.client, preset, channel, blocks, snapshot_dir=self._snapshot_dir
            ),
        )

    def undo_warning(self, channels: list[int]) -> str | None:
        """Avertissement si une sauvegarde à rejouer vient d'une autre console."""
        current = self.info.name if self.info else None
        for channel in channels:
            warning = services.origin_warning(
                services.undo_origin(channel, self._snapshot_dir), current
            )
            if warning:
                return warning + " " + tr("Restaurer quand même ?")
        return None

    def check_undo(self, kind: str, channels: list[int]) -> None:
        """Relit la console avant d'annuler ; réponse par `undo_checked`, rien n'est envoyé."""
        self._gesture(
            kind,
            lambda: services.check_undo(self.client, channels, snapshot_dir=self._snapshot_dir),
            done=self.undo_checked,
        )

    def undo(self, channel: int) -> None:
        self._gesture(
            "undo",
            lambda: services.undo_channel(self.client, channel, snapshot_dir=self._snapshot_dir),
        )

    def grab(self, channel: int) -> None:
        """« Aspirer » : lit la tranche ; le Preset revient par task_done("grab")."""
        self._gesture("grab", lambda: services.grab_channel(self.client, channel))

    def compare(self, preset: Preset, channel: int, blocks: set[str] | None = None) -> None:
        """« Comparer » : CompareReport lisible par task_done("compare")."""
        self._gesture(
            "compare",
            lambda: services.compare_channel_explained(self.client, preset, channel, blocks),
        )

    def push_kit(self, plan: list[tuple[int, Preset]]) -> None:
        """Kit complet : toutes les sauvegardes, puis tous les envois (services)."""
        self._gesture(
            "kit",
            lambda: services.apply_kit(self.client, plan, snapshot_dir=self._snapshot_dir),
        )

    def undo_kit(self, channels: list[int], group: str | None = None) -> None:
        self._gesture(
            "kit_undo",
            lambda: services.undo_kit(
                self.client, channels, group, snapshot_dir=self._snapshot_dir
            ),
        )

    def can_undo_kit(self, channels: list[int], group: str | None) -> bool:
        if group is None:  # kit envoyé par une version précédente : sans contrôle
            return bool(channels) and all(self.can_undo(channel) for channel in channels)
        return services.kit_undoable(channels, group, self._snapshot_dir)

    def _gesture(self, kind: str, action: Callable[[], Any], done: Any = None) -> None:
        """`done` : signal d'une simple lecture, émis une fois le contrôleur libre
        (la réponse enchaîne aussitôt sur un autre geste)."""
        if self.busy:
            return
        if not self.is_connected:
            self.task_failed.emit(kind, tr("Aucune console connectée."))
            return
        self._set_busy(True)

        def job() -> None:
            checked = None
            try:
                report = action()
            except services.ConsoleUnreachable as exc:
                self._state_requested.emit(None, None)
                self.task_failed.emit(kind, str(exc))
                self.disconnected.emit(str(exc))
            except (services.ServiceError, XAirError, PresetError, OSError, ValueError) as exc:
                self.task_failed.emit(kind, str(exc))
            except Exception as exc:  # noqa: BLE001 — dernier recours : jamais de silence
                self.task_failed.emit(kind, tr("Erreur inattendue : {error}").format(error=exc))
            else:
                if done is not None:
                    checked = report
                    return
                self.task_done.emit(kind, report)
                interrupted = getattr(report, "interrupted", None)
                if interrupted:  # réseau tombé pendant l'envoi : inutile de relire les noms
                    self._state_requested.emit(None, None)
                    self.disconnected.emit(interrupted)
                elif kind in ("push", "undo", "kit", "kit_undo"):
                    self._reload_names(report)
            finally:
                self._idle_requested.emit()
                if checked is not None:
                    done.emit(kind, checked)

        self._run(job)

    def _reload_names(self, report) -> None:
        """Un preset peut renommer les tranches (bloc Nom/couleur) : relire.

        L'envoi a déjà réussi : un échec ici ne l'annule pas, il est seulement
        signalé (revue Mistral n° 3 : la fenêtre ne doit jamais rester muette).
        """
        touched = (
            [report.channel] if hasattr(report, "channel") else [c.channel for c in report.channels]
        )
        try:
            names = services.read_channel_names(self.client, touched)
        except Exception as exc:  # noqa: BLE001
            self.task_failed.emit(
                "names",
                tr(
                    "L'envoi a réussi, mais les noms des tranches n'ont pas pu être relus : {error}"
                ).format(error=exc),
            )
        else:
            self.names_loaded.emit(names)
