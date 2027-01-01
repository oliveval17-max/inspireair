"""Services InspireAir : les gestes métier, communs au CLI et à la GUI.

Chaque geste (pousser, annuler, comparer, aspirer, kit) est écrit UNE fois
ici, avec ses garde-fous ; le CLI et la GUI ne font qu'appeler ces fonctions
et afficher le résultat. Aucun print, aucun Qt : tout se teste sans console,
avec un faux client (voir tests/test_services.py).

Ordre de sécurité d'un push :
1. la console répond (ping /info), sauf si l'appelant l'a déjà vérifié ;
2. l'état courant du canal est sauvegardé (undo) — si c'est impossible, on
   n'envoie rien ;
3. la liste OSC (gate en dernier) est envoyée, après contrôle du garde-fou ;
4. la tranche est relue : UDP n'a pas d'accusé de réception, un réglage perdu
   est renvoyé, et ce qui manque encore est signalé (décision du 15/12/2026).

Pour un kit, toutes les étapes 1-2 et le contrôle du garde-fou sont faits
pour TOUS les canaux avant le premier envoi : un kit ne s'arrête jamais
au milieu à cause d'une sauvegarde ratée. Si le réseau tombe PENDANT les
envois, le rapport dit où il s'est arrêté, et ce qui est parti reste annulable.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Protocol

from .client import ConsoleInfo, XAirError, forbidden_reason
from .explain import Difference, explain, explain_all
from .i18n import tr
from .model import Preset
from .oscmap import (
    OscItem,
    channel_prefix,
    preset_to_osc,
    snapshot_to_preset_values,
    unsupported_blocks,
)
from .snapshot import (
    WireDifference,
    capture_snapshot,
    changes_since,
    compare_details,
    compare_items,
    compare_preset,
    find_undo,
    mark_refused,
    pop_undo,
    refused_before,
    restore_items,
    snapshot_console,
    snapshot_group,
    snapshot_time,
    undo_depth,
    undo_path,
)


class ConsoleClient(Protocol):
    """Ce dont les services ont besoin d'un client console (XAirClient ou faux)."""

    host: str

    def ping(self) -> bool: ...

    def push(self, items: list[OscItem]) -> int: ...

    def capture(self, channel: int, nodes: list[str] | None = None) -> dict[str, list[Any]]: ...


class ServiceError(RuntimeError):
    """Geste refusé ou impossible ; le message est destiné à l'utilisateur."""


class ConsoleUnreachable(ServiceError):
    """La console ne répond pas (ping /info, ou relecture après un envoi)."""


@dataclass
class PushReport:
    """Ce qui a été (ou serait, en dry-run) envoyé sur un canal."""

    channel: int
    items: list[OscItem]
    sent: int = 0
    undo_file: Path | None = None
    label: str = ""
    skipped: list[str] = field(default_factory=list)
    """Blocs du preset que ce canal ne possède pas (ex. gate/comp sur 17-18)."""
    remaining: int = 0  # retours encore possibles sur ce canal après ce geste
    unconfirmed: list[str] = field(default_factory=list)
    """Réglages que la console n'a pas pris, même renvoyés (« EQ bande 2 — gain »)."""
    restored: bool = True  # Annuler : faux si la sauvegarde est gardée pour réessayer

    @property
    def gate_last(self) -> bool:
        return bool(self.items) and "/gate/" in self.items[-1][0]


@dataclass
class KitReport:
    channels: list[PushReport] = field(default_factory=list)
    group: str | None = None  # identifiant du kit, porté par ses sauvegardes
    interrupted: str | None = None  # raison, si le réseau est tombé pendant l'envoi
    restored: bool = True  # Annuler le kit : faux si les sauvegardes sont gardées

    @property
    def sent(self) -> int:
        return sum(report.sent for report in self.channels)

    @property
    def planned(self) -> int:
        return sum(len(report.items) for report in self.channels)

    @property
    def unconfirmed(self) -> list[str]:
        return [
            tr("canal {channel} : {setting}").format(channel=report.channel, setting=setting)
            for report in self.channels
            for setting in report.unconfirmed
        ]


# --- Contrôles communs --------------------------------------------------------


def ensure_reachable(client: ConsoleClient) -> None:
    if not client.ping():
        raise ConsoleUnreachable(
            tr("La console {host} ne répond pas (ping /info).").format(host=client.host)
        )


def check_guard(items: list[OscItem]) -> None:
    """Refuse la liste entière si une seule adresse est interdite."""
    for address, _ in items:
        reason = forbidden_reason(address)
        if reason:
            raise ServiceError(f"adresse interdite pour la sécurité ({reason}) : {address}")


def _save_undo(
    client: ConsoleClient,
    channel: int,
    snapshot_dir: Path | None,
    sent: list[OscItem],
    group: str | None = None,
) -> Path:
    try:
        return capture_snapshot(client, channel, snapshot_dir, group, sent)
    except XAirError as exc:
        raise ServiceError(
            tr(
                "Capture du snapshot undo impossible sur le canal {channel} ({error}) "
                "— rien n'a été envoyé, par sécurité."
            ).format(channel=channel, error=exc)
        ) from None


# --- Envoi vérifié --------------------------------------------------------------

RESENDS = 2
"""Renvois des seuls réglages manquants, après l'envoi complet."""


def send_verified(
    client: ConsoleClient, items: list[OscItem], channel: int
) -> tuple[int, list[WireDifference]]:
    """Envoie, relit la tranche, renvoie ce qui s'est perdu ; rend ce qui manque encore.

    XAirError ou OSError si la console ne répond plus : on ne sait alors rien
    de ce qui est arrivé, l'appelant doit garder la sauvegarde.
    """
    sent = client.push(items)
    nodes = list(dict.fromkeys(address.rsplit("/", 1)[0] for address, _ in items))
    missing: list[WireDifference] = []
    for attempt in range(RESENDS + 1):
        time.sleep(getattr(client, "pacing", 0.0))  # le dernier message vient de partir
        missing = compare_items(items, client.capture(channel, nodes), channel)
        if not missing or attempt == RESENDS:
            break
        lost = {diff.address for diff in missing}
        client.push([item for item in items if item[0] in lost])
    return sent, missing


def _labels(missing: list[WireDifference]) -> list[str]:
    return [explain(diff).label for diff in missing]


def _can_forget(path: Path, missing: list[WireDifference]) -> bool:
    """La sauvegarde rejouée peut-elle être retirée de l'historique ?

    Oui si tout est confirmé. Sinon on la garde pour un nouvel essai ; si les
    MÊMES réglages manquent au deuxième, c'est la console qui les refuse : on
    la retire (en le disant), pour ne pas bloquer les retours plus anciens.
    """
    if not missing:
        return True
    addresses = sorted(diff.address for diff in missing)
    if refused_before(path) == addresses:
        return True
    mark_refused(path, addresses)
    return False


# --- Se connecter --------------------------------------------------------------


def connect_console(client: Any) -> ConsoleInfo:
    """Vérifie que la console répond et renvoie son identité (modèle, firmware)."""
    try:
        info = client.info()
    except XAirError:
        raise ConsoleUnreachable(
            tr(
                "La console {host} ne répond pas. Vérifiez l'adresse IP, et que "
                "l'ordinateur et la console sont sur le même réseau."
            ).format(host=client.host)
        ) from None
    client.console_name = info.name or None  # retenu dans les sauvegardes d'annulation
    return info


def read_channel_names(client: Any, channels: list[int] | None = None) -> dict[int, str]:
    """Noms des tranches sur la console ({canal: nom}), pour s'y retrouver.

    Le retour aux (17-18) est une seule tranche stéréo : il est lu sous 17.
    Un canal qui ne répond pas est simplement absent du résultat.
    """
    names: dict[int, str] = {}
    for channel in channels or [*range(1, 17), 17]:
        node = f"{channel_prefix(channel)}/config"
        try:
            values = client.capture(channel, [node]).get(node)
        except (XAirError, OSError):
            continue
        if values:
            names[channel] = str(values[0]).strip().strip('"')
    return names


# --- Pousser ------------------------------------------------------------------


def plan_push(preset: Preset, channel: int, blocks: set[str] | None = None) -> PushReport:
    """Prévisualisation (dry-run) : ce que le push enverrait, sans console."""
    items = preset_to_osc(preset, channel, blocks)
    check_guard(items)
    requested = set(blocks) if blocks else preset.blocks()
    skipped = sorted(requested & unsupported_blocks(channel))
    if not items:
        raise ServiceError(
            tr("Rien à envoyer sur le canal {channel} (pas de {blocks} sur cette tranche).").format(
                channel=channel, blocks=", ".join(skipped)
            )
            if skipped
            else tr("Rien à envoyer sur le canal {channel}.").format(channel=channel)
        )
    return PushReport(channel=channel, items=items, label=preset_label(preset), skipped=skipped)


def push_preset(
    client: ConsoleClient,
    preset: Preset,
    channel: int,
    blocks: set[str] | None = None,
    *,
    undo: bool = True,
    check: bool = True,
    verify: bool = True,
    snapshot_dir: Path | None = None,
) -> PushReport:
    """Applique un preset sur un canal : ping, sauvegarde undo, envoi, relecture."""
    report = plan_push(preset, channel, blocks)
    if check:
        ensure_reachable(client)
    if undo:
        report.undo_file = _save_undo(client, channel, snapshot_dir, report.items)
    if not verify:
        report.sent = client.push(report.items)
        return report
    try:
        report.sent, missing = send_verified(client, report.items, channel)
    except (XAirError, OSError):
        message = tr("La console ne répond plus : l'envoi n'a pas pu être vérifié.")
        if report.undo_file:
            message += " " + tr(
                "La sauvegarde est gardée : une fois reconnecté, « Annuler » remettra la "
                "tranche comme avant."
            )
        raise ConsoleUnreachable(message) from None
    report.unconfirmed = _labels(missing)
    return report


# --- Annuler ------------------------------------------------------------------


def plan_undo(channel: int, snapshot_dir: Path | None = None) -> PushReport:
    """Ce que l'undo renverrait au canal (dry-run)."""
    path = find_undo(channel, snapshot_dir)
    if path is None:
        raise ServiceError(
            tr("Aucun snapshot undo pour le canal {channel} ({path}).").format(
                channel=channel, path=undo_path(channel, snapshot_dir)
            )
        )
    items = restore_items(path, channel)
    check_guard(items)
    return PushReport(channel=channel, items=items, undo_file=path, label="undo")


def _undo_unverified() -> ConsoleUnreachable:
    return ConsoleUnreachable(
        tr(
            "La console ne répond plus : la restauration n'a pas pu être vérifiée. "
            "La sauvegarde est gardée : reconnectez-vous, puis annulez de nouveau."
        )
    )


OLD_AFTER = timedelta(hours=12)
"""Au-delà, ce n'est plus l'envoi qu'on vient de faire (une soirée, balance comprise)."""


@dataclass
class UndoCheck:
    """Ce qu'il faut savoir AVANT d'annuler ; rien n'a encore été envoyé."""

    channels: list[int]
    saved_at: datetime | None = None
    changed: dict[int, list[str]] = field(default_factory=dict)
    """Réglages faits après l'envoi, et qui seraient perdus : {canal: réglages}."""
    unknown: list[int] = field(default_factory=list)
    """Canaux différents, sans pouvoir dire pourquoi (sauvegarde d'une ancienne version)."""

    @property
    def old(self) -> bool:
        return self.saved_at is not None and datetime.now(timezone.utc) - self.saved_at > OLD_AFTER

    @property
    def risky(self) -> bool:
        """Annuler ferait-il perdre (ou peut-être perdre) un travail plus récent ?"""
        return bool(self.changed or self.unknown)


def check_undo(
    client: ConsoleClient,
    channels: list[int],
    *,
    check: bool = True,
    snapshot_dir: Path | None = None,
) -> UndoCheck:
    """Relit la console avant d'annuler : a-t-elle changé depuis l'envoi ?

    Essai du 1er janvier 2027 : un second « Annuler le kit » avait rejoué un kit
    vieux de plusieurs jours, et vidé 16 canaux sans prévenir.
    """
    reports = [plan_undo(channel, snapshot_dir) for channel in channels]
    if check:
        ensure_reachable(client)
    result = UndoCheck(list(channels))
    times = [snapshot_time(report.undo_file) for report in reports]
    result.saved_at = min((time for time in times if time), default=None)
    for report in reports:
        try:
            replies = client.capture(report.channel)
        except (XAirError, OSError):
            raise ConsoleUnreachable(
                tr("La console ne répond plus : rien n'a été envoyé, la sauvegarde est gardée.")
            ) from None
        changes = changes_since(report.undo_file, replies, report.channel)
        if changes is None:
            result.unknown.append(report.channel)
        elif changes:
            result.changed[report.channel] = _labels(changes)
    return result


def undo_channel(
    client: ConsoleClient,
    channel: int,
    *,
    check: bool = True,
    snapshot_dir: Path | None = None,
) -> PushReport:
    """Restaure le canal tel qu'il était avant le dernier push.

    La sauvegarde n'est retirée qu'une fois la restauration vérifiée.
    """
    report = plan_undo(channel, snapshot_dir)
    if check:
        ensure_reachable(client)
    try:
        report.sent, missing = send_verified(client, report.items, channel)
    except (XAirError, OSError):
        raise _undo_unverified() from None
    report.unconfirmed = _labels(missing)
    report.restored = _can_forget(report.undo_file, missing)
    if report.restored:
        pop_undo(report.undo_file)  # rejouée : le prochain Annuler remonte plus loin
    report.remaining = undo_depth(channel, snapshot_dir)
    return report


# --- Comparer / aspirer -------------------------------------------------------


def compare_channel(
    client: ConsoleClient,
    preset: Preset,
    channel: int,
    blocks: set[str] | None = None,
    *,
    check: bool = True,
) -> list[str]:
    """Écarts (au-delà d'un demi-cran) entre le preset et l'état réel du canal."""
    if check:
        ensure_reachable(client)
    return compare_preset(preset, client.capture(channel), channel, blocks)


@dataclass
class CompareReport:
    """Résultat lisible de « Comparer » : écarts en vraies unités."""

    channel: int
    differences: list[Difference]

    @property
    def identical(self) -> bool:
        return not self.differences


def compare_channel_explained(
    client: ConsoleClient,
    preset: Preset,
    channel: int,
    blocks: set[str] | None = None,
    *,
    check: bool = True,
) -> CompareReport:
    """Comme compare_channel, mais chaque écart est traduit (Hz, dB, ms…)."""
    if check:
        ensure_reachable(client)
    replies = client.capture(channel)
    diffs = compare_details(preset, replies, channel, blocks)
    return CompareReport(channel, explain_all(diffs, preset))


def grab_channel(
    client: ConsoleClient,
    channel: int,
    *,
    instrument: str = "Capture",
    element: str | None = None,
    style: str = "Balance capturée",
    variant: str | None = None,
    tessiture: str | None = None,
    notes: str | None = None,
) -> Preset:
    """« Aspirer la tranche » : lit le canal et en fait un preset (jamais le trim)."""
    values = snapshot_to_preset_values(client.capture(channel), channel_prefix(channel))
    return Preset.from_dict(
        {
            "instrument": instrument,
            "element": element or f"Canal {channel}",
            "style": style,
            "variant": variant,
            "tessiture": tessiture,
            "notes": notes,
            **values,
        }
    ).validated()


# --- Kit ----------------------------------------------------------------------


def plan_kit(plan: list[tuple[int, Preset]], blocks: set[str] | None = None) -> KitReport:
    """Prévisualise un kit et refuse un canal visé deux fois (l'undo s'écraserait)."""
    seen: set[int] = set()
    prefixes: dict[str, int] = {}
    report = KitReport()
    for channel, preset in plan:
        prefix = channel_prefix(channel)
        if channel not in seen and prefix in prefixes:
            # 17 et 18 : même tranche (retour aux, /rtn/aux) — même danger qu'un doublon.
            raise ServiceError(
                tr(
                    "Les canaux {first} et {second} sont la même tranche (retour aux) : "
                    "le second envoi écraserait le premier, et son retour arrière aussi."
                ).format(first=prefixes[prefix], second=channel)
            )
        prefixes[prefix] = channel
        if channel in seen:
            raise ServiceError(
                tr(
                    "Le canal {channel} apparaît deux fois dans le kit "
                    "(le second envoi écraserait le premier, et son retour arrière aussi)."
                ).format(channel=channel)
            )
        seen.add(channel)
        report.channels.append(plan_push(preset, channel, blocks))
    return report


def apply_kit(
    client: ConsoleClient,
    plan: list[tuple[int, Preset]],
    blocks: set[str] | None = None,
    *,
    undo: bool = True,
    check: bool = True,
    verify: bool = True,
    snapshot_dir: Path | None = None,
) -> KitReport:
    """Applique un kit en deux temps : toutes les sauvegardes, puis tous les envois.

    - Une sauvegarde rate : rien n'est envoyé et les sauvegardes déjà prises
      sont retirées (sinon Annuler compterait des retours fantômes).
    - Le réseau tombe pendant les envois : le rapport s'arrête au canal en
      cours (`interrupted`) ; ces canaux-là restent annulables ensemble.
    """
    report = plan_kit(plan, blocks)
    report.group = uuid.uuid4().hex[:12]
    if check:
        ensure_reachable(client)
    if undo:
        try:
            for channel_report in report.channels:
                channel_report.undo_file = _save_undo(
                    client,
                    channel_report.channel,
                    snapshot_dir,
                    channel_report.items,
                    report.group,
                )
        except Exception:
            _drop_undo(report.channels)
            raise
    for index, channel_report in enumerate(report.channels):
        try:
            if verify:
                channel_report.sent, missing = send_verified(
                    client, channel_report.items, channel_report.channel
                )
                channel_report.unconfirmed = _labels(missing)
            else:
                channel_report.sent = client.push(channel_report.items)
        except (XAirError, OSError) as exc:
            report.interrupted = str(exc)
            _drop_undo(report.channels[index + 1 :])  # jamais envoyés
            report.channels = report.channels[: index + 1]
            break
    return report


def _drop_undo(reports: list[PushReport]) -> None:
    """Retire les sauvegardes de canaux auxquels rien n'a été envoyé."""
    for report in reports:
        if report.undo_file:
            pop_undo(report.undo_file)
            report.undo_file = None


def undo_kit(
    client: ConsoleClient,
    channels: list[int],
    group: str | None = None,
    *,
    check: bool = True,
    snapshot_dir: Path | None = None,
) -> KitReport:
    """Annule un kit : vérifie TOUTES les sauvegardes avant de restaurer quoi que ce soit.

    Avec son identifiant (group), refuse si un canal a été retouché seul
    APRÈS le kit : sa dernière sauvegarde n'est alors plus celle du kit.
    Les sauvegardes sont retirées toutes ensemble, une fois tout vérifié.
    """
    report = KitReport([plan_undo(channel, snapshot_dir) for channel in channels], group)
    if group is not None:
        for channel_report in report.channels:
            if snapshot_group(channel_report.undo_file) != group:
                raise ServiceError(
                    tr(
                        "Le canal {channel} a été modifié après ce kit (envoi seul) : "
                        "annulez d'abord ce canal avec « Annuler », puis réessayez."
                    ).format(channel=channel_report.channel)
                )
    if check:
        ensure_reachable(client)
    for channel_report in report.channels:
        try:
            channel_report.sent, missing = send_verified(
                client, channel_report.items, channel_report.channel
            )
        except (XAirError, OSError):
            raise _undo_unverified() from None
        channel_report.unconfirmed = _labels(missing)
        channel_report.restored = _can_forget(channel_report.undo_file, missing)
    report.restored = all(channel_report.restored for channel_report in report.channels)
    for channel_report in report.channels:
        if report.restored:
            pop_undo(channel_report.undo_file)
        channel_report.remaining = undo_depth(channel_report.channel, snapshot_dir)
    return report


def undo_origin(channel: int, snapshot_dir: Path | None = None) -> str | None:
    """Nom de la console d'où vient la prochaine sauvegarde à rejouer (None si inconnu)."""
    path = find_undo(channel, snapshot_dir)
    return snapshot_console(path) if path is not None else None


def origin_warning(saved: str | None, current: str | None) -> str | None:
    """Avertissement si la sauvegarde vient d'une AUTRE console (revue Mistral n° 4).

    On ne bloque pas, et on ne compare pas l'adresse IP : une même console peut
    en changer d'un concert à l'autre (box, réseau du lieu). Seul le nom compte,
    et seulement s'il est connu des deux côtés.
    """
    if not saved or not current or saved == current:
        return None
    return tr(
        "Attention : cette sauvegarde vient de la console « {saved} », "
        "vous êtes connecté à « {current} »."
    ).format(saved=saved, current=current)


def kit_undoable(channels: list[int], group: str, snapshot_dir: Path | None = None) -> bool:
    """Ce kit peut-il être annulé maintenant (aucun canal retouché seul depuis) ?"""
    tops = [find_undo(channel, snapshot_dir) for channel in channels]
    return bool(channels) and all(top is not None and snapshot_group(top) == group for top in tops)


def preset_label(preset: Preset) -> str:
    return f"{preset.instrument}/{preset.element}"
