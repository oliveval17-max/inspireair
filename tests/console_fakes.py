"""Aide commune aux fausses consoles : ce qu'on leur envoie doit s'y relire.

Depuis le 15 décembre 2026, chaque envoi est vérifié par une relecture : une
fausse console qui oublie ce qu'elle reçoit passerait pour un réseau en panne.
"""

from __future__ import annotations

from typing import Any

from xr18_emulator import DEFAULTS

from inspireair.oscmap import NODE_FIELDS


def with_pushed(
    replies: dict[str, list[Any]], pushed: list[tuple[str, Any]], prefix: str
) -> dict[str, list[Any]]:
    """Réponses de départ, complétées par les réglages reçus (le dernier l'emporte).

    Les nœuds non précisés prennent l'état de départ de la console émulée : une
    vraie console répond toujours à tous, et une sauvegarde incomplète est refusée.
    """
    out = {node: list(values) for node, values in replies.items()}
    for kind, values in DEFAULTS.items():
        for band in range(1, 5) if "{band}" in kind else [None]:
            out.setdefault(f"{prefix}/{kind.format(band=band)}", list(values))
    for address, value in pushed:
        if not address.startswith(f"{prefix}/"):
            continue
        node, name = address.rsplit("/", 1)
        rel = node.removeprefix(f"{prefix}/")
        fields = NODE_FIELDS["eq/{band}" if rel.startswith("eq/") else rel]
        out.setdefault(node, [0] * len(fields))[fields.index(name)] = value
    return out
