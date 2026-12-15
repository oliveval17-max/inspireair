"""Client OSC X-Air : push ordonné et capture de tranche par nœuds.

Le port OSC officieux de la famille X-Air est 10024 (UDP), sans authentification.
La console répond à l'IP/port source de la requête : chaque interrogation de
nœud utilise donc un socket brut dédié, créé et fermé par `_query`. Les
réponses de nœud arrivent en liste positionnelle (décodée par
oscmap.snapshot_to_preset_values).
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from socket import AF_INET, SO_BROADCAST, SOCK_DGRAM, SOL_SOCKET, socket
from typing import Any

from pythonosc.osc_message_builder import OscMessageBuilder
from pythonosc.osc_packet import OscPacket
from pythonosc.udp_client import SimpleUDPClient

from .i18n import tr
from .oscmap import OscItem, capture_nodes

DEFAULT_PORT = 10024
DEFAULT_PACING_S = 0.015
QUERY_ATTEMPTS = 3
"""Essais par lecture : UDP n'a pas d'accusé de réception, une réponse peut se perdre."""
PREAMP_ALLOWED = frozenset({"hpon", "hpf"})


class XAirError(RuntimeError):
    """Erreur de communication avec la console."""


@dataclass(frozen=True)
class ConsoleInfo:
    """Identité d'une console, telle qu'elle se décrit sur le réseau."""

    host: str
    name: str = ""
    model: str = ""
    firmware: str = ""

    def label(self) -> str:
        """Ex. « XR18 · 192.168.1.41 · fw 1.19 »."""
        parts = [self.model or "Console X-Air", self.host]
        if self.firmware:
            parts.append(f"fw {self.firmware}")
        return " · ".join(parts)


def parse_info(values: list[Any], host: str) -> ConsoleInfo:
    """Décode une réponse /info ou /xinfo de la console.

    Les deux réponses portent 4 chaînes ; seule la première diffère
    (/info : version du protocole, /xinfo : adresse IP). Nom, modèle et
    firmware sont aux positions 1, 2 et 3.
    """
    texts = [str(value) for value in values]
    while len(texts) < 4:
        texts.append("")
    return ConsoleInfo(host=host, name=texts[1], model=texts[2], firmware=texts[3])


def _decode_params(data: bytes) -> list[Any]:
    values: list[Any] = []
    for timed_msg in OscPacket(data).messages:
        values.extend(timed_msg.message.params)
    return values


def discover(
    timeout: float = 1.5,
    port: int = DEFAULT_PORT,
    broadcast: str = "255.255.255.255",
) -> list[ConsoleInfo]:
    """Cherche les consoles X-Air du réseau local (requête /xinfo diffusée).

    Chaque console répond avec son nom, son modèle et son firmware ; son
    adresse est celle d'où vient la réponse. Liste vide si personne ne répond.
    """
    msg = OscMessageBuilder("/xinfo").build().dgram
    found: dict[str, ConsoleInfo] = {}
    sock = socket(AF_INET, SOCK_DGRAM)
    try:
        sock.setsockopt(SOL_SOCKET, SO_BROADCAST, 1)
        sock.settimeout(timeout)
        sock.sendto(msg, (broadcast, port))
        deadline = time.monotonic() + timeout
        while (remaining := deadline - time.monotonic()) > 0:
            sock.settimeout(remaining)
            try:
                data, (address, _) = sock.recvfrom(8192)
            except OSError:
                break
            try:
                found[address] = parse_info(_decode_params(data), address)
            except Exception:  # noqa: BLE001, S112 — un paquet étranger ne doit rien casser
                continue
    finally:
        sock.close()
    return sorted(found.values(), key=lambda info: info.host)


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
        # Nom de la console (/info), retenu dans les sauvegardes d'annulation :
        # une même console peut changer d'adresse IP, pas de nom.
        self.console_name: str | None = None

    def push(self, items: list[OscItem]) -> int:
        """Envoie les couples (adresse, valeur) dans l'ordre fourni.

        Toute la liste est contrôlée AVANT le premier envoi : une adresse
        interdite annule l'ensemble, la tranche n'est jamais modifiée à moitié.
        """
        for address, _ in items:
            reason = forbidden_reason(address)
            if reason:
                raise XAirError(f"adresse interdite pour la sécurité ({reason}) : {address}")
        for index, (address, value) in enumerate(items):
            if index and self.pacing:  # pause ENTRE deux messages, rien après le dernier
                time.sleep(self.pacing)
            self._sender.send_message(address, value)
        return len(items)

    def info(self) -> ConsoleInfo:
        """Identité de la console (modèle, nom, firmware) ; XAirError si muette."""
        info = parse_info(self._query("/info"), self.host)
        self.console_name = info.name or None
        return info

    def ping(self) -> bool:
        """True si la console répond à un /info."""
        try:
            self.info()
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
            # settimeout plutôt que SO_RCVTIMEO : même comportement sous Linux
            # et Windows (la structure timeval diffère d'un système à l'autre).
            # `timeout` est l'attente TOTALE, partagée entre les essais.
            sock.settimeout(self.timeout / QUERY_ATTEMPTS)
            for _ in range(QUERY_ATTEMPTS):
                sock.sendto(msg, (self.host, self.port))
                try:
                    data, _address = sock.recvfrom(8192)
                    break
                except OSError:
                    continue
            else:
                raise XAirError(
                    tr("pas de réponse de la console sur {host}:{port}").format(
                        host=self.host, port=self.port
                    )
                )
        finally:
            sock.close()
        return _decode_params(data)
