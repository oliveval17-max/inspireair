"""Console XR18 émulée, pour les tests : elle écoute VRAIMENT en OSC/UDP.

Les autres tests remplacent la couche réseau par un faux client : ils vérifient
ce qu'InspireAir *veut* envoyer. Celle-ci reçoit les vrais paquets sortis de
l'ordinateur (adresse locale 127.0.0.1), les décode comme une X-Air, garde
l'état de ses tranches et répond aux requêtes de nœud — de quoi rejouer
Pousser → Aspirer → Comparer → Annuler sans console.

Ce qu'elle vérifie en plus d'un vrai XR18 (qui, lui, ignore en silence) :
- le type OSC de chaque valeur (entier, réel, texte) selon le champ ;
- toute adresse inconnue, ou interdite par le garde-fou, est notée.

Ce qu'elle ne prouve pas : la quantification exacte de la vraie console, son
firmware, son réseau. Rien ne remplace un essai sur la XR18 du mainteneur.
"""

from __future__ import annotations

import socket
import threading
import time
from dataclasses import dataclass, field
from typing import Any

from pythonosc.osc_message import OscMessage
from pythonosc.osc_message_builder import OscMessageBuilder

from inspireair.client import forbidden_reason
from inspireair.oscmap import NODE_FIELDS

# Champs à valeur entière (énumérations, interrupteurs) ; « name » est un texte ;
# tout le reste est un réel entre 0 et 1 (protocole X-Air).
INT_FIELDS = {
    "on", "mode", "hpon", "invert", "rtnsw", "type", "ratio", "color",
    "insrc", "rtnsrc", "det", "env", "keysrc", "auto",
}
TEXT_FIELDS = {"name"}

# État de départ d'une tranche : dump réel d'un canal de XR18 (fw 1.19).
DEFAULTS: dict[str, list[Any]] = {
    "config": ["", 1, 0, 0],
    "preamp": [0.5, 0, 0, 0, 0.2],
    "gate": [0, 3, 0.5, 0.7894737, 0.0416667, 0.64, 0.72, 0],
    "dyn": [0, 0, 0, 1, 0.75, 4, 0.2, 0.0, 0.15, 0.46, 0.41, 1.0, 0, 0],
    "eq": [1],
    "eq/{band}": [2, 0.5, 0.5, 0.4647887],
}
STRIPS = [f"/ch/{n:02d}" for n in range(1, 17)] + ["/rtn/aux"]
AUX_NODES = {"config", "eq", "eq/{band}"}  # le retour aux n'a ni HPF, ni gate, ni comp


def _typetags(dgram: bytes) -> str:
    """Étiquettes de type OSC d'un message (« ,ifs » → « ifs »)."""
    end = dgram.index(b"\0")
    start = (end + 4) & ~3
    tags = dgram[start:dgram.index(b"\0", start)].decode()
    return tags[1:] if tags.startswith(",") else ""


@dataclass
class Received:
    address: str
    tags: str
    params: list[Any]
    at: float


@dataclass
class EmulatedXR18:
    name: str = "XR18-Emu"
    host: str = "127.0.0.1"
    state: dict[str, Any] = field(default_factory=dict)
    received: list[Received] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self._nodes: dict[str, tuple[str, list[str]]] = {}
        for strip in STRIPS:
            for node, fields in NODE_FIELDS.items():
                if strip == "/rtn/aux" and node not in AUX_NODES:
                    continue
                for band in range(1, 5) if "{band}" in node else [None]:
                    path = node.format(band=band) if band else node
                    self._nodes[f"{strip}/{path}"] = (node, fields)
                    for index, name in enumerate(fields):
                        self.state.setdefault(f"{strip}/{path}/{name}", DEFAULTS[node][index])
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._sock.bind((self.host, 0))
        self._sock.settimeout(0.1)
        self._running = True
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    @property
    def port(self) -> int:
        return self._sock.getsockname()[1]

    def close(self) -> None:
        self._running = False
        self._thread.join(timeout=2)
        self._sock.close()

    # --- Réception ------------------------------------------------------------
    def _serve(self) -> None:
        while self._running:
            try:
                data, sender = self._sock.recvfrom(8192)
            except OSError:
                continue
            message = OscMessage(data)
            tags = _typetags(data)
            at = time.monotonic()
            if not message.params:
                self._answer(message.address, sender)
            else:
                self._set(message.address, tags, message.params)
            # Noté APRÈS traitement : wait_for() ne rend la main que lorsque l'état
            # est à jour (sinon le test lit l'état une fraction de seconde trop tôt).
            self.received.append(Received(message.address, tags, list(message.params), at))

    def _answer(self, address: str, sender) -> None:
        if address == "/info":
            values: list[Any] = ["V0.04", self.name, "XR18", "1.19"]
        elif address in self._nodes:
            _, fields = self._nodes[address]
            values = [self.state[f"{address}/{name}"] for name in fields]
        else:
            self.problems.append(f"requête inconnue : {address}")
            return
        builder = OscMessageBuilder(address)
        for value in values:
            builder.add_arg(value)
        self._sock.sendto(builder.build().dgram, sender)

    def _set(self, address: str, tags: str, params: list[Any]) -> None:
        reason = forbidden_reason(address)
        if reason:
            self.problems.append(f"adresse interdite reçue ({reason}) : {address}")
            return
        if address not in self.state:
            self.problems.append(f"adresse inconnue : {address}")
            return
        name = address.rsplit("/", 1)[1]
        expected = "s" if name in TEXT_FIELDS else "i" if name in INT_FIELDS else "f"
        if len(params) != 1 or tags != expected:
            self.problems.append(f"type OSC « {tags} » au lieu de « {expected} » : {address}")
            return
        value = params[0]
        if expected == "f" and not 0.0 <= value <= 1.0:
            self.problems.append(f"valeur hors 0..1 : {address} = {value}")
            return
        self.state[address] = value

    # --- Aide aux tests ---------------------------------------------------------
    def wait_for_sets(self, count: int, timeout: float = 5.0) -> None:
        """Attend que `count` réglages (messages avec valeur) aient été appliqués."""
        deadline = time.monotonic() + timeout
        while sum(1 for r in self.received if r.params) < count and time.monotonic() < deadline:
            time.sleep(0.005)
        done = sum(1 for r in self.received if r.params)
        assert done >= count, f"{done} réglages reçus sur {count} attendus"

    def wait_for(self, count: int, timeout: float = 3.0) -> None:
        """Attend que `count` messages au total soient arrivés (UDP : sans accusé)."""
        deadline = time.monotonic() + timeout
        while len(self.received) < count and time.monotonic() < deadline:
            time.sleep(0.005)
        assert len(self.received) >= count, f"{len(self.received)} reçus sur {count} attendus"

