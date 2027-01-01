"""Annuler rend la tranche EXACTEMENT comme avant (5e revue de Mistral : H1, H2 ; point 2.5).

Contre la console émulée, en vrai OSC/UDP : voir tests/xr18_emulator.py.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from xr18_emulator import EmulatedXR18

from inspireair import services
from inspireair.client import XAirClient
from inspireair.codecs import WIRE_STEPS
from inspireair.gui.library import PRESETS_ROOT
from inspireair.snapshot import undo_depth
from inspireair.storage import load_preset, save_preset

VOIX = PRESETS_ROOT / "voix" / "lead-homme-sm58-standard.yaml"


@pytest.fixture
def xr18():
    console = EmulatedXR18()
    yield console
    console.close()


@pytest.fixture
def client(xr18):
    return XAirClient(xr18.host, port=xr18.port, timeout=1.0, pacing=0.001)


# --- H1 : un nom n'est jamais un interrupteur ---------------------------------------

NOMS = ["ON", "Off", "Yes", "No", "on"]


@pytest.mark.parametrize("nom", NOMS)
def test_annuler_rend_le_vrai_nom(xr18, client, tmp_path: Path, nom: str) -> None:
    xr18.state["/ch/01/config/name"] = nom
    services.push_preset(client, load_preset(VOIX), 1, snapshot_dir=tmp_path)
    assert xr18.state["/ch/01/config/name"] != nom  # le preset l'a bien remplacé
    report = services.undo_channel(client, 1, snapshot_dir=tmp_path)
    assert report.restored
    assert xr18.state["/ch/01/config/name"] == nom


@pytest.mark.parametrize("nom", NOMS)
def test_aspirer_garde_le_vrai_nom_et_la_couleur(xr18, client, tmp_path: Path, nom: str) -> None:
    xr18.state["/ch/01/config/name"] = nom
    xr18.state["/ch/01/config/color"] = 5
    preset = services.grab_channel(client, 1)
    # Et le nom survit au fichier : en YAML, ON et No sans guillemets sont des booléens.
    relu = load_preset(save_preset(preset, tmp_path / "tranche.yaml"))
    assert (relu.config.name, relu.config.color) == (nom, 5)


# --- H2 : une sauvegarde incomplète est refusée, et rien n'est envoyé -----------------

INCOMPLETS = [
    ("dyn", 5),  # seuil lu, mais ni ratio, ni attaque, ni relâche
    ("dyn", 0),  # réponse vide
    ("gate", 3),
    ("preamp", 3),
    ("config", 1),
    ("eq", 0),
    ("eq/3", 2),
]


def tronque(client, monkeypatch, noeud: str, garde: int) -> None:
    vraie = client._query
    monkeypatch.setattr(
        client, "_query",
        lambda address: vraie(address)[:garde] if address == noeud else vraie(address),
    )


@pytest.mark.parametrize(("noeud", "garde"), INCOMPLETS)
def test_sauvegarde_incomplete_refusee(
    xr18, client, tmp_path: Path, monkeypatch, noeud: str, garde: int
) -> None:
    avant = dict(xr18.state)
    tronque(client, monkeypatch, f"/ch/01/{noeud}", garde)
    with pytest.raises(services.ServiceError, match="rien n'a été envoyé"):
        services.push_preset(client, load_preset(VOIX), 1, snapshot_dir=tmp_path)
    assert xr18.state == avant
    assert undo_depth(1, tmp_path) == 0


def test_kit_refuse_si_une_sauvegarde_est_incomplete(
    xr18, client, tmp_path: Path, monkeypatch
) -> None:
    avant = dict(xr18.state)
    tronque(client, monkeypatch, "/ch/02/gate", 2)
    preset = load_preset(VOIX)
    with pytest.raises(services.ServiceError, match="canal 2"):
        services.apply_kit(client, [(1, preset), (2, preset)], snapshot_dir=tmp_path)
    assert xr18.state == avant
    assert undo_depth(1, tmp_path) == undo_depth(2, tmp_path) == 0


def test_retour_aux_reste_sauvegardable(xr18, client, tmp_path: Path) -> None:
    """Pas de HPF, gate ni compresseur sur le retour aux : ce n'est pas « incomplet »."""
    services.push_preset(client, load_preset(VOIX), 17, {"eq"}, snapshot_dir=tmp_path)
    assert undo_depth(17, tmp_path) == 1


def test_champs_non_restaures_facultatifs(xr18, client, tmp_path: Path, monkeypatch) -> None:
    """Annuler ne rejoue ni keysrc ni auto : leur absence ne doit rien bloquer."""
    tronque(client, monkeypatch, "/ch/01/dyn", 12)
    services.push_preset(client, load_preset(VOIX), 1, snapshot_dir=tmp_path)
    assert undo_depth(1, tmp_path) == 1


# --- 2.5 : chaque cran de la console revient au même cran ------------------------------


@pytest.mark.parametrize(("noeud", "champ"), [k for k in WIRE_STEPS if k[0] in ("gate", "dyn")])
def test_chaque_cran_survit_a_l_aller_retour(noeud: str, champ: str) -> None:
    from inspireair.model import Preset
    from inspireair.oscmap import NODE_FIELDS, preset_to_osc, snapshot_to_preset_values

    base = {"gate": [0, 3, 0.5, 0.5, 0.05, 0.64, 0.72, 0],
            "dyn": [0, 0, 0, 1, 0.75, 4, 0.2, 0.0, 0.15, 0.46, 0.41, 1.0, 0, 0]}[noeud]
    crans = int(WIRE_STEPS[(noeud, champ)])
    perdus = []
    for cran in range(crans if champ == "ratio" else crans + 1):
        wire = cran if champ == "ratio" else cran / crans
        reponse = list(base)
        reponse[NODE_FIELDS[noeud].index(champ)] = wire
        values = snapshot_to_preset_values({f"/ch/01/{noeud}": reponse}, "/ch/01")
        preset = Preset.from_dict({"instrument": "a", "element": "b", "style": "c", **values})
        rendu = dict(preset_to_osc(preset.validated(), 1))[f"/ch/01/{noeud}/{champ}"]
        if rendu != pytest.approx(wire, abs=1e-6):
            perdus.append(cran)
    assert perdus == []
