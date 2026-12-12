"""Garde-fou du client OSC : trim, fader, mute et source ne partent jamais.

Aucune console nécessaire : l'émetteur UDP est remplacé par un enregistreur.
"""

import pytest

from inspireair.client import XAirClient, XAirError, forbidden_reason
from inspireair.gui.library import PRESETS_ROOT
from inspireair.oscmap import preset_to_osc
from inspireair.snapshot import restore_items
from inspireair.storage import load_preset


class RecordingSender:
    def __init__(self) -> None:
        self.sent: list[tuple[str, object]] = []

    def send_message(self, address: str, value: object) -> None:
        self.sent.append((address, value))


def make_client() -> tuple[XAirClient, RecordingSender]:
    client = XAirClient("192.0.2.10", pacing=0)
    sender = RecordingSender()
    client._sender = sender
    return client, sender


FORBIDDEN = [
    "/headamp/02/gain",
    "/headamp/02/phantom",
    "/ch/02/preamp/trim",
    "/ch/02/preamp",
    "/ch/02/mix/fader",
    "/ch/02/mix/on",
    "/ch/02/mix",
    "/ch/02/config/insrc",
    "/ch/02/config",
    "/rtn/aux/preamp/trim",
    "/rtn/aux/preamp/rtntrim",
    "/rtn/aux/preamp/gain",
    "/ch/02/preamp/invert",
    "/rtn/aux/preamp",
    "/rtn/aux/mix/fader",
    "/rtn/aux/config/rtnsrc",
    "/lr/mix/fader",
    "/mix/fader",
]

ALLOWED = [
    "/ch/02/preamp/hpon",
    "/ch/02/preamp/hpf",
    "/ch/02/config/name",
    "/ch/02/config/color",
    "/ch/02/eq/1/g",
    "/ch/02/dyn/thr",
    "/ch/02/dyn/mix",
    "/ch/02/gate/on",
    "/rtn/aux/eq/on",
]


@pytest.mark.parametrize("address", FORBIDDEN)
def test_adresse_interdite_detectee(address: str) -> None:
    assert forbidden_reason(address) is not None


@pytest.mark.parametrize("address", ALLOWED)
def test_adresse_autorisee(address: str) -> None:
    assert forbidden_reason(address) is None


@pytest.mark.parametrize("address", FORBIDDEN)
def test_push_refuse_sans_rien_envoyer(address: str) -> None:
    """Une seule adresse interdite dans la liste : rien ne part, même avant elle."""
    client, sender = make_client()
    items = [("/ch/02/eq/1/g", 0.5), (address, 0.0), ("/ch/02/gate/on", 1)]
    with pytest.raises(XAirError, match="interdite"):
        client.push(items)
    assert sender.sent == []


def test_push_autorise_envoie_dans_l_ordre() -> None:
    client, sender = make_client()
    items = [(address, 0) for address in ALLOWED]
    assert client.push(items) == len(items)
    assert sender.sent == items


@pytest.mark.parametrize("channel", [1, 16, 17])
def test_toute_la_bibliotheque_passe_le_garde_fou(channel: int) -> None:
    """Les presets livrés ne doivent jamais produire une adresse interdite."""
    paths = sorted(PRESETS_ROOT.rglob("*.yaml"))
    assert paths
    for path in paths:
        for address, _ in preset_to_osc(load_preset(path), channel):
            assert forbidden_reason(address) is None, (path, address)


def test_undo_passe_le_garde_fou(tmp_path) -> None:
    snapshot = tmp_path / "undo-ch02.yaml"
    snapshot.write_text(
        "channel: 2\nvalues:\n"
        "  config: {name: Kick, color: 1}\n"
        "  hpf: {on: true, freq: 80}\n"
        "  gate: {on: true, thr: -30}\n"
        "  comp: {on: true, thr: -20, ratio: 4}\n",
        encoding="utf-8",
    )
    for address, _ in restore_items(snapshot):
        assert forbidden_reason(address) is None, address


def test_pas_de_pause_apres_le_dernier_message(monkeypatch) -> None:
    """C1 (revue Mistral n° 3) : la pause sépare les messages, rien après le dernier."""
    import inspireair.client as client_module

    pauses: list[float] = []
    monkeypatch.setattr(client_module.time, "sleep", pauses.append)
    client, sender = make_client()
    client.pacing = 0.015
    client.push([("/ch/01/eq/1/g", 0.5), ("/ch/01/eq/1/f", 0.5), ("/ch/01/eq/1/q", 0.5)])
    assert len(sender.sent) == 3 and pauses == [0.015, 0.015]
