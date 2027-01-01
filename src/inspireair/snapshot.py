"""Annuler / Comparer : snapshot d'une tranche avant push, restauration, diff.

Sécurité live : chaque push sauvegarde d'abord l'état courant du canal
(« undo ») ; `inspireair undo` le rejoue tel quel, `inspireair compare`
explique les écarts entre un preset et la console. Les comparaisons se font
en valeurs filaires avec une tolérance d'un demi-cran (quantisation console).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

import yaml

from .client import XAirError
from .codecs import wire_epsilon
from .i18n import tr
from .model import Preset
from .oscmap import (
    NODE_FIELDS,
    OscItem,
    channel_prefix,
    incomplete_nodes,
    preset_to_osc,
    snapshot_to_preset_values,
)
from .paths import LEGACY_SNAPSHOT_DIR, snapshot_dir


class CapturingClient(Protocol):
    host: str

    def capture(self, channel: int, nodes: list[str] | None = None) -> dict[str, list[Any]]: ...


# --- Historique d'annulation (12 décembre 2026) ------------------------------------
#
# Chaque envoi EMPILE l'état d'avant dans undo-chNN-0001.yaml, -0002… ;
# chaque Annuler rejoue le plus récent puis le RETIRE. Un débutant qui essaie
# un style, puis un autre, retrouve son réglage d'origine en deux Annuler.
# L'ancien fichier unique undo-chNN.yaml (versions précédentes, y compris dans
# ~/.inspireair/snapshots) compte comme l'entrée la plus ancienne.

UNDO_DEPTH = 20
"""Retours possibles par canal ; au-delà, les plus anciens sont oubliés."""


def undo_path(channel: int, directory: Path | None = None) -> Path:
    """Ancien fichier unique du canal (format d'avant l'historique)."""
    base = Path(directory) if directory else snapshot_dir()
    return base / f"undo-ch{channel:02d}.yaml"


def _numbered(channel: int, base: Path) -> list[Path]:
    return sorted(Path(base).glob(f"undo-ch{channel:02d}-[0-9][0-9][0-9][0-9].yaml"))


def _history_in(channel: int, base: Path) -> list[Path]:
    legacy = undo_path(channel, base)
    return ([legacy] if legacy.exists() else []) + _numbered(channel, base)


def undo_history(channel: int, directory: Path | None = None) -> list[Path]:
    """Sauvegardes du canal, de la plus ancienne à la plus récente.

    Sans dossier explicite, l'ancien emplacement (~/.inspireair/snapshots,
    des premières versions) passe en premier : un envoi fait avant la mise à jour
    reste annulable après.
    """
    if directory is not None:
        return _history_in(channel, Path(directory))
    return _history_in(channel, LEGACY_SNAPSHOT_DIR) + _history_in(channel, snapshot_dir())


def undo_depth(channel: int, directory: Path | None = None) -> int:
    """Nombre de retours encore possibles sur ce canal."""
    return len(undo_history(channel, directory))


def find_undo(channel: int, directory: Path | None = None) -> Path | None:
    """Sauvegarde que le prochain Annuler rejouera (la plus récente), ou None."""
    history = undo_history(channel, directory)
    return history[-1] if history else None


def pop_undo(path: Path) -> None:
    """Retire une sauvegarde de l'historique, une fois rejouée."""
    Path(path).unlink(missing_ok=True)


def snapshot_console(path: Path) -> str | None:
    """Nom de la console sur laquelle cette sauvegarde a été prise (None si inconnu)."""
    try:
        name = load_snapshot(path).get("console")
    except (OSError, ValueError, yaml.YAMLError):
        return None
    return str(name) if name else None


def snapshot_group(path: Path) -> str | None:
    """Identifiant du kit qui a créé cette sauvegarde (None pour un envoi seul)."""
    try:
        group = load_snapshot(path).get("group")
    except (OSError, ValueError, yaml.YAMLError):
        return None
    return str(group) if group else None


def snapshot_time(path: Path) -> datetime | None:
    """Date de l'envoi qui a créé cette sauvegarde (None si illisible)."""
    try:
        return datetime.fromisoformat(str(load_snapshot(path).get("saved_at")))
    except (OSError, ValueError, yaml.YAMLError):
        return None


def snapshot_sent(path: Path) -> list[OscItem] | None:
    """Ce que l'envoi a mis sur la console ; None pour une sauvegarde d'avant janvier 2027."""
    sent = load_snapshot(path).get("sent")
    if not isinstance(sent, list):
        return None
    return [(str(address), value) for address, value in sent]


def changes_since(path: Path, replies: dict[str, list[Any]], channel: int) -> list[WireDifference] | None:
    """Réglages faits APRÈS l'envoi, qu'Annuler écraserait ; None si on ne peut pas savoir.

    Rien à perdre si la console a encore la valeur d'avant l'envoi (elle est déjà
    comme Annuler la remettrait), ou exactement la valeur envoyée.
    """
    unlike_before = compare_items(restore_items(path, channel), replies, channel)
    if not unlike_before:
        return []
    sent = snapshot_sent(path)
    if sent is None:
        return None
    unlike_sent = {diff.address for diff in compare_items(sent, replies, channel)}
    as_sent = {address for address, _ in sent} - unlike_sent
    return [diff for diff in unlike_before if diff.address not in as_sent]


def capture_snapshot(
    client: CapturingClient,
    channel: int,
    directory: Path | None = None,
    group: str | None = None,
    sent: list[OscItem] | None = None,
) -> Path:
    """Capture l'état courant du canal et l'EMPILE dans son historique.

    XAirError si la console n'a pas tout rendu : mieux vaut refuser l'envoi que
    promettre un Annuler qui inventerait les réglages manquants.
    `sent` est ce qui va partir : Annuler s'en sert pour voir si la console a
    changé depuis cet envoi.
    """
    replies = client.capture(channel)
    if incomplete := incomplete_nodes(replies, channel):
        raise XAirError(
            tr("réponse incomplète de la console : {nodes}").format(nodes=", ".join(incomplete))
        )
    values = snapshot_to_preset_values(replies, channel_prefix(channel), include_eq_on=True)
    payload = {
        "channel": channel,
        "host": client.host,
        "console": getattr(client, "console_name", None),  # nom (/info), si connu
        "saved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "group": group,
        "values": values,
    }
    if sent is not None:
        payload["sent"] = [list(item) for item in sent]
    base = Path(directory) if directory else snapshot_dir()
    base.mkdir(parents=True, exist_ok=True)
    numbered = _numbered(channel, base)
    sequence = int(numbered[-1].stem.rsplit("-", 1)[1]) + 1 if numbered else 1
    path = base / f"undo-ch{channel:02d}-{sequence:04d}.yaml"
    path.write_text(yaml.safe_dump(payload, allow_unicode=True, sort_keys=False), encoding="utf-8")
    history = undo_history(channel, directory)
    for old in history[: max(0, len(history) - UNDO_DEPTH)]:
        pop_undo(old)  # au-delà de UNDO_DEPTH, les plus anciennes sont oubliées
    return path


def load_snapshot(path: Path) -> dict[str, Any]:
    payload = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or "values" not in payload:
        raise ValueError(f"snapshot illisible : {path}")
    return payload


def restore_items(path: Path, channel: int | None = None) -> list[OscItem]:
    """Construit la liste OSC pour rejouer le snapshot (gate en dernier)."""
    payload = load_snapshot(path)
    ch = int(channel if channel is not None else payload.get("channel", 0))
    if not 1 <= ch <= 18:
        raise ValueError(f"canal {ch} hors plage 1-18 dans {path}")
    preset = Preset.from_dict(
        {
            "instrument": "Undo",
            "element": f"Canal {ch}",
            "style": "Snapshot",
            **payload["values"],
        }
    ).validated()
    return preset_to_osc(preset, ch)


def refused_before(path: Path) -> list[str]:
    """Réglages que la console n'a pas confirmés au dernier essai d'Annuler."""
    try:
        return [str(a) for a in load_snapshot(path).get("refused") or []]
    except (OSError, ValueError, yaml.YAMLError):
        return []


def mark_refused(path: Path, addresses: list[str]) -> None:
    """Retient les réglages non confirmés : deux échecs identiques de suite sont
    un refus de la console, pas une perte — l'historique ne doit pas rester bloqué."""
    payload = load_snapshot(path)
    payload["refused"] = addresses
    Path(path).write_text(
        yaml.safe_dump(payload, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )


def capture_leaf_values(replies: dict[str, list[Any]], prefix: str) -> dict[str, Any]:
    """Aplatit les réponses de nœuds en {adresse feuille OSC : valeur filaire}."""
    leaves: dict[str, Any] = {}
    for node_address, values in replies.items():
        rel = node_address.removeprefix(prefix).strip("/")
        if rel.startswith("eq/") and rel.count("/") == 1:
            fields = NODE_FIELDS["eq/{band}"]
        else:
            fields = NODE_FIELDS.get(rel)
        if not fields:
            continue
        for name, value in zip(fields, values):
            leaves[f"{node_address}/{name}"] = value
    return leaves


def _node_field(address: str, prefix: str) -> tuple[str, str]:
    parts = address.removeprefix(prefix).strip("/").split("/")
    if parts[0] == "eq":
        return "eq", parts[-1]
    return parts[0], parts[1]


@dataclass(frozen=True)
class WireDifference:
    """Un écart entre le preset et la console, en valeurs filaires."""

    address: str
    node: str  # preamp, eq, dyn, gate, config
    field: str  # f, g, thr, name...
    band: int | None  # numéro de bande EQ, sinon None
    wanted: Any  # ce que le preset enverrait
    got: Any = None  # ce que la console a ; None si absent de la capture
    epsilon: float = 0.0

    @property
    def missing(self) -> bool:
        return self.got is None


def compare_details(
    preset: Preset,
    replies: dict[str, list[Any]],
    channel: int,
    blocks: set[str] | None = None,
) -> list[WireDifference]:
    """Écarts entre ce que le preset enverrait et l'état capturé de la console.

    Comparaison filaire, tolérance = demi-cran : en dessous, c'est de la
    quantisation console, pas une différence réelle.
    """
    return compare_items(preset_to_osc(preset, channel, blocks), replies, channel)


def compare_items(
    items: list[OscItem], replies: dict[str, list[Any]], channel: int
) -> list[WireDifference]:
    """Écarts entre une liste d'envois et l'état capturé (Comparer, et vérification d'un envoi)."""
    prefix = channel_prefix(channel)
    leaves = capture_leaf_values(replies, prefix)
    diffs: list[WireDifference] = []
    for address, wanted in items:
        node, field = _node_field(address, prefix)
        parts = address.removeprefix(prefix).strip("/").split("/")
        band = int(parts[1]) if parts[0] == "eq" and len(parts) == 3 else None
        if address not in leaves:
            diffs.append(WireDifference(address, node, field, band, wanted))
            continue
        got = leaves[address]
        try:
            if field == "name":
                raise ValueError  # un nom se compare en texte (« 01 » ≠ « 1 »)
            got_num = float(got)
            want_num = float(wanted)
        except (TypeError, ValueError):
            if str(got).strip('"') != str(wanted):
                diffs.append(WireDifference(address, node, field, band, wanted, got))
            continue
        epsilon = wire_epsilon(node, field)
        if abs(got_num - want_num) > epsilon:
            diffs.append(WireDifference(address, node, field, band, wanted, got, epsilon))
    return diffs


def compare_preset(
    preset: Preset,
    replies: dict[str, list[Any]],
    channel: int,
    blocks: set[str] | None = None,
) -> list[str]:
    """Version texte (CLI) de compare_details, en valeurs filaires."""
    lines: list[str] = []
    for diff in compare_details(preset, replies, channel, blocks):
        if diff.missing:
            lines.append(f"{diff.address} : absent de la capture console")
        elif diff.epsilon:
            lines.append(
                f"{diff.address} : console {float(diff.got):.4f} ≠ preset "
                f"{float(diff.wanted):.4f} (tolérance {diff.epsilon:.4f})"
            )
        else:
            lines.append(f"{diff.address} : console {diff.got!r} ≠ preset {diff.wanted!r}")
    return lines
