"""Client OSC X-Air : push ordonné et capture de tranche par nœuds.

Le port OSC officieux de la famille X-Air est 10024 (UDP), sans authentification.
La console répond à l'IP/port source de la requête : chaque interrogation de
nœud utilise donc un socket brut dédié, créé et fermé par `_query`. Les
réponses de nœud arrivent en liste positionnelle (décodée par
oscmap.snapshot_to_preset_values).
"""

from __future__ import annotations

import time
from socket import AF_INET, SO_RCVTIMEO, SOCK_DGRAM, SOL_SOCKET, socket
from struct import pack
from typing import Any

from pythonosc.osc_message_builder import OscMessageBuilder
from pythonosc.osc_packet import OscPacket
from pythonosc.udp_client import SimpleUDPClient

from .oscmap import OscItem, capture_nodes

DEFAULT_PORT = 10024
DEFAULT_PACING_S = 0.015
PREAMP_ALLOWED = frozenset({"hpon", "hpf"})


class XAirError(RuntimeError):
    """Erreur de communication avec la console."""


def forbidden_reason(address: str) -> str | None:
    """Raison du refus si l'adresse touche un paramètre interdit, sinon None.

    L'analyse se fait segment par segment, quel que soit le préfixe de canal
    (/ch/NN, /rtn/aux…) : une adresse comme /ch/02/mix/fader commence par
    /ch, pas par /mix — un simple test de préfixe la laisserait passer.
    Un envoi au niveau d'un nœud entier (/ch/02/preamp, /ch/02/config) est
    refusé lui aussi, car il réécrirait d'un coup les champs protégés.
    """
    parts = [part for part in address.split("/") if part]
    if not parts:
        return "adresse vide"
    if parts[0] == "headamp":
        return "gain d'entrée (headamp)"
    # « mix » désigne le nœud fader/mute de la tranche (/ch/NN/mix, /lr/mix…),
    # sauf sous /dyn où c'est le dosage wet/dry du compresseur, autorisé.
    for index, part in enumerate(parts):
        if part == "mix" and (index == 0 or parts[index - 1] != "dyn"):
            return "fader / mute (mix)"
    if "preamp" in parts:
        # Liste blanche : seul le HPF (hpon, hpf) peut être écrit dans preamp.
        # Tout le reste — trim, gain du retour aux quel que soit son nom,
        # inversion de phase — est refusé, y compris le nœud entier.
        rest = parts[parts.index("preamp") + 1 :]
        if not rest:
            return "nœud preamp entier (contient le gain d'entrée)"
        if rest[0] not in PREAMP_ALLOWED:
            return f"preamp/{rest[0]} (seuls {', '.join(sorted(PREAMP_ALLOWED))} sont autorisés)"
    if "config" in parts:
        rest = parts[parts.index("config") + 1 :]
        if not rest:
            return "nœud config entier (contient la source d'entrée)"
        if rest[0] in ("insrc", "rtnsrc"):
            return "source d'entrée (insrc / rtnsrc)"
    return None


class XAirClient:
    def __init__(
        self,
        host: str,
        port: int = DEFAULT_PORT,
        timeout: float = 2.0,
        pacing: float = DEFAULT_PACING_S,
    ) -> None:
        self.host = host
        self.port = port
        self.timeout = timeout
        self.pacing = pacing
        self._sender = SimpleUDPClient(host, port)

    def push(self, items: list[OscItem]) -> int:
        """Envoie les couples (adresse, valeur) dans l'ordre fourni.

        Toute la liste est contrôlée AVANT le premier envoi : une adresse
        interdite annule l'ensemble, la tranche n'est jamais modifiée à moitié.
        """
        for address, _ in items:
            reason = forbidden_reason(address)
            if reason:
                raise XAirError(f"adresse interdite pour la sécurité ({reason}) : {address}")
        for address, value in items:
            self._sender.send_message(address, value)
            if self.pacing:
                time.sleep(self.pacing)
        return len(items)

    def ping(self) -> bool:
        """True si la console répond à un /info."""
        try:
            self._query("/info")
            return True
        except XAirError:
            return False

    def capture(self, channel: int, nodes: list[str] | None = None) -> dict[str, list[Any]]:
        """Interroge chaque nœud du canal et retourne {nœud: [valeurs positionnelles]}."""
        nodes = nodes if nodes is not None else capture_nodes(channel)
        results: dict[str, list[Any]] = {}
        for node in nodes:
            values = self._query(node)
            if values:
                results[node] = values
        return results

    def _query(self, address: str) -> list[Any]:
        msg = OscMessageBuilder(address).build().dgram
        sock = socket(AF_INET, SOCK_DGRAM)
        try:
            seconds = int(self.timeout)
            useconds = int((self.timeout - seconds) * 1_000_000)
            sock.setsockopt(SOL_SOCKET, SO_RCVTIMEO, pack("ll", seconds, useconds))
            sock.sendto(msg, (self.host, self.port))
            try:
                data, _ = sock.recvfrom(8192)
            except OSError:
                raise XAirError(f"pas de réponse de la console sur {self.host}:{self.port}") from None
        finally:
            sock.close()
        values: list[Any] = []
        for timed_msg in OscPacket(data).messages:
            values.extend(timed_msg.message.params)
        return values
