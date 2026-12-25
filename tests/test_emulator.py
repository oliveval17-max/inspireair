"""Pousser → Aspirer → Comparer → Annuler contre une XR18 émulée, en vrai OSC/UDP.

Voir tests/xr18_emulator.py : la console émulée reçoit les vrais paquets
réseau sortis d'InspireAir. Ces tests protègent le protocole (adresses, types
OSC, ordre, pause entre messages) à chaque modification, sans console.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from xr18_emulator import EmulatedXR18

from inspireair import services
from inspireair.client import XAirClient, XAirError
from inspireair.gui.library import PRESETS_ROOT
from inspireair.storage import load_preset

PRESETS = sorted(PRESETS_ROOT.rglob("*.yaml"))


@pytest.fixture
def xr18():
    console = EmulatedXR18()
    yield console
    console.close()


def strip_state(state: dict, prefix: str) -> dict:
    """État d'une tranche. OSC transporte des réels sur 32 bits : comparaison à 1e-6."""
    return {k: pytest.approx(v, abs=1e-6) if isinstance(v, float) else v
            for k, v in state.items() if k.startswith(prefix)}


def client_for(console: EmulatedXR18, pacing: float = 0.001) -> XAirClient:
    # Une petite pause, comme le vrai client (15 ms) : sans elle, sur une machine
    # chargée (CI), la file UDP peut déborder et des messages se perdre.
    return XAirClient(console.host, port=console.port, timeout=1.0, pacing=pacing)


def push_and_wait(console, client, preset, channel, tmp_path):
    before = len(console.received)
    report = services.push_preset(client, preset, channel, snapshot_dir=tmp_path)
    # Ping + requêtes de sauvegarde + envois : tout doit être arrivé.
    console.wait_for(before + 1 + len(report.items))
    return report


def test_connexion_identite_de_la_console(xr18) -> None:
    client = client_for(xr18)
    info = services.connect_console(client)
    assert (info.name, info.model, info.firmware) == ("XR18-Emu", "XR18", "1.19")
    assert client.console_name == "XR18-Emu"


@pytest.mark.parametrize("path", PRESETS, ids=lambda p: p.stem)
def test_chaque_preset_fait_l_aller_retour(xr18, tmp_path: Path, path: Path) -> None:
    """Pousser puis Comparer : « correspond » ; aucun type OSC ni adresse fautifs."""
    preset = load_preset(path)
    client = client_for(xr18)
    push_and_wait(xr18, client, preset, 3, tmp_path)
    report = services.compare_channel_explained(client, preset, 3)
    assert report.identical, [d.text for d in report.differences]
    assert not xr18.problems, xr18.problems


def test_annuler_remet_la_tranche_exactement_comme_avant(xr18, tmp_path: Path) -> None:
    client = client_for(xr18)
    before = dict(xr18.state)
    preset = load_preset(PRESETS[0])
    push_and_wait(xr18, client, preset, 5, tmp_path)
    assert xr18.state != before
    count = len(xr18.received)
    report = services.undo_channel(client, 5, snapshot_dir=tmp_path)
    xr18.wait_for(count + 1 + report.sent)
    assert strip_state(before, "/ch/05/") == {
        k: v for k, v in xr18.state.items() if k.startswith("/ch/05/")
    }
    assert not xr18.problems, xr18.problems


def test_aspirer_relit_ce_qui_a_ete_pousse(xr18, tmp_path: Path) -> None:
    preset = load_preset(PRESETS[0])
    client = client_for(xr18)
    push_and_wait(xr18, client, preset, 7, tmp_path)
    grabbed = services.grab_channel(client, 7)
    again = services.compare_channel_explained(client, grabbed, 7)
    assert again.identical, [d.text for d in again.differences]


def test_retour_aux_ne_recoit_ni_hpf_ni_gate_ni_comp(xr18, tmp_path: Path) -> None:
    preset = load_preset(PRESETS[0])
    client = client_for(xr18)
    push_and_wait(xr18, client, preset, 17, tmp_path)
    sent = [r.address for r in xr18.received if r.params]
    assert sent and all(a.startswith("/rtn/aux/") for a in sent)
    assert not any("/preamp" in a or "/gate" in a or "/dyn" in a for a in sent)
    assert not xr18.problems, xr18.problems


def test_garde_fou_rien_ne_part(xr18) -> None:
    client = client_for(xr18)
    with pytest.raises(XAirError):
        client.push([("/ch/01/eq/1/g", 0.5), ("/ch/01/mix/fader", 0.75)])
    client.ping()  # un message témoin : s'il arrive seul, rien d'autre n'est parti
    xr18.wait_for(1)
    assert [r.address for r in xr18.received] == ["/info"]


def test_pause_entre_les_messages(xr18) -> None:
    client = client_for(xr18, pacing=0.015)
    items = [(f"/ch/01/eq/{band}/g", 0.5) for band in range(1, 5)]
    client.push(items)
    xr18.wait_for(4)
    times = [r.at for r in xr18.received]
    assert times[-1] - times[0] >= 3 * 0.015 * 0.8  # marge pour la machine de test


def test_kit_puis_annuler_le_kit(xr18, tmp_path: Path) -> None:
    client = client_for(xr18)
    before = dict(xr18.state)
    plan = [(1, load_preset(PRESETS[0])), (2, load_preset(PRESETS[1]))]
    report = services.apply_kit(client, plan, snapshot_dir=tmp_path)
    xr18.wait_for(1 + 2 * 1 + sum(len(r.items) for r in report.channels), timeout=5)
    for channel, preset in plan:
        assert services.compare_channel_explained(client, preset, channel).identical
    count = len(xr18.received)
    undo = services.undo_kit(client, [1, 2], report.group, snapshot_dir=tmp_path)
    xr18.wait_for(count + 1 + sum(r.sent for r in undo.channels), timeout=5)
    for prefix in ("/ch/01/", "/ch/02/"):
        assert strip_state(before, prefix) == {
            k: v for k, v in xr18.state.items() if k.startswith(prefix)
        }
    assert not xr18.problems, xr18.problems


def test_kit_complet_17_tranches_sur_toute_la_console(xr18, tmp_path: Path) -> None:
    """Le kit de test couvre les 17 tranches et passe en vrai OSC, sans faute."""
    from inspireair.kit import expand_kit_plan, load_kit

    plan = expand_kit_plan(load_kit(Path(__file__).parent / "data" / "kit-complet-17-tranches.yaml"))
    assert [channel for channel, _ in plan] == list(range(1, 18))
    names = {channel: p.config.name for channel, p in plan}
    assert (names[10], names[11]) == ("OH G", "OH D")
    # ~570 messages : sans pause, la file UDP de réception déborde et des messages
    # se perdent (c'est exactement pour ça que le vrai client fait 15 ms de pause).
    client = client_for(xr18, pacing=0.002)
    report = services.apply_kit(client, plan, snapshot_dir=tmp_path)
    sent = sum(len(r.items) for r in report.channels)
    xr18.wait_for_sets(sent, timeout=10)
    for channel, preset in plan:
        assert services.compare_channel_explained(client, preset, channel).identical, channel
    assert not xr18.problems, xr18.problems
