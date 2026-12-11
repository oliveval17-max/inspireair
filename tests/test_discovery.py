"""Découverte réseau et identité de la console, avec une fausse XR18 locale.

Un petit serveur UDP sur 127.0.0.1 répond à /xinfo et /info comme une XR18 :
aucun matériel ni réseau réel nécessaire.
"""

from __future__ import annotations

import socket
import threading

import pytest
from pythonosc.osc_message_builder import OscMessageBuilder
from pythonosc.osc_packet import OscPacket

from inspireair import services
from inspireair.client import ConsoleInfo, XAirClient, discover, parse_info


def _reply(address: str, *values: str) -> bytes:
    builder = OscMessageBuilder(address)
    for value in values:
        builder.add_arg(value)
    return builder.build().dgram


@pytest.fixture
def fake_xr18():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", 0))
    sock.settimeout(0.2)
    stop = threading.Event()

    def serve() -> None:
        while not stop.is_set():
            try:
                data, sender = sock.recvfrom(8192)
            except OSError:
                continue
            address = OscPacket(data).messages[0].message.address
            if address == "/xinfo":
                sock.sendto(_reply("/xinfo", "127.0.0.1", "XR18-Salle", "XR18", "1.19"), sender)
            elif address == "/info":
                sock.sendto(_reply("/info", "V0.04", "XR18-Salle", "XR18", "1.19"), sender)

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    yield sock.getsockname()[1]
    stop.set()
    thread.join()
    sock.close()


def test_discover_trouve_la_console(fake_xr18: int) -> None:
    found = discover(timeout=0.5, port=fake_xr18, broadcast="127.0.0.1")
    assert found == [ConsoleInfo("127.0.0.1", "XR18-Salle", "XR18", "1.19")]
    assert found[0].label() == "XR18 · 127.0.0.1 · fw 1.19"


def test_discover_reseau_vide() -> None:
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
    probe.close()
    assert discover(timeout=0.2, port=port, broadcast="127.0.0.1") == []


def test_info_et_connexion(fake_xr18: int) -> None:
    client = XAirClient("127.0.0.1", port=fake_xr18, timeout=0.5)
    info = services.connect_console(client)
    assert (info.model, info.firmware, info.name) == ("XR18", "1.19", "XR18-Salle")


def test_connexion_console_muette() -> None:
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
    probe.close()
    client = XAirClient("127.0.0.1", port=port, timeout=0.2)
    with pytest.raises(services.ConsoleUnreachable, match="ne répond pas"):
        services.connect_console(client)


def test_parse_info_tolere_une_reponse_courte() -> None:
    assert parse_info(["V0.04"], "10.0.0.2") == ConsoleInfo("10.0.0.2")
    assert ConsoleInfo("10.0.0.2").label() == "Console X-Air · 10.0.0.2"
