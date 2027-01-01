"""Annuler ne doit jamais écraser en silence un travail plus récent (essai du 1er janvier 2027).

Sur la XR18, un second « Annuler le kit » avait rejoué un kit vieux de plusieurs
jours et vidé les 16 canaux. Contre la console émulée, en vrai OSC/UDP.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml
from xr18_emulator import EmulatedXR18

from inspireair import cli, services
from inspireair.client import XAirClient
from inspireair.gui.library import PRESETS_ROOT
from inspireair.snapshot import find_undo
from inspireair.storage import load_preset

VOIX = load_preset(PRESETS_ROOT / "voix" / "lead-homme-sm58-standard.yaml")
KICK = load_preset(PRESETS_ROOT / "batterie" / "grosse-caisse-micro-unique-standard.yaml")


@pytest.fixture
def xr18():
    console = EmulatedXR18()
    yield console
    console.close()


@pytest.fixture
def client(xr18):
    return XAirClient(xr18.host, port=xr18.port, timeout=1.0, pacing=0.001)


def edit_snapshot(path: Path, **changes) -> None:
    """Modifie une sauvegarde ; une valeur None retire la clé (ancien format)."""
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    for key, value in changes.items():
        payload.pop(key, None)
        if value is not None:
            payload[key] = value
    path.write_text(yaml.safe_dump(payload), encoding="utf-8")


@pytest.mark.parametrize("path", sorted(PRESETS_ROOT.rglob("*.yaml")), ids=lambda p: p.stem)
def test_juste_apres_un_envoi_rien_a_signaler(xr18, client, tmp_path: Path, path: Path) -> None:
    services.push_preset(client, load_preset(path), 1, snapshot_dir=tmp_path)
    check = services.check_undo(client, [1], snapshot_dir=tmp_path)
    assert check.changed == {} and check.unknown == [] and not check.old
    assert abs(datetime.now(timezone.utc) - check.saved_at) < timedelta(minutes=1)


def test_plusieurs_retours_de_suite_sans_fausse_alerte(xr18, client, tmp_path: Path) -> None:
    for preset in (VOIX, KICK, VOIX):
        services.push_preset(client, preset, 1, snapshot_dir=tmp_path)
    for _ in range(3):
        assert not services.check_undo(client, [1], snapshot_dir=tmp_path).risky
        services.undo_channel(client, 1, snapshot_dir=tmp_path)


def test_un_reglage_retouche_depuis_est_signale(xr18, client, tmp_path: Path) -> None:
    services.push_preset(client, VOIX, 1, snapshot_dir=tmp_path)
    xr18.state["/ch/01/eq/2/g"] = 0.9
    check = services.check_undo(client, [1], snapshot_dir=tmp_path)
    assert list(check.changed) == [1] and len(check.changed[1]) == 1
    assert "EQ bande 2" in check.changed[1][0]
    assert check.risky


def test_un_reglage_hors_du_preset_est_signale_aussi(xr18, client, tmp_path: Path) -> None:
    """Annuler remet TOUTE la tranche : ce que le preset n'envoyait pas compte aussi."""
    services.push_preset(client, VOIX, 1, {"config"}, snapshot_dir=tmp_path)
    xr18.state["/ch/01/dyn/thr"] = 0.3
    assert services.check_undo(client, [1], snapshot_dir=tmp_path).changed


def test_un_reglage_deja_revenu_comme_avant_ne_compte_pas(xr18, client, tmp_path: Path) -> None:
    """Kit interrompu, réglage non pris : rien à perdre, donc rien à signaler."""
    avant = xr18.state["/ch/01/eq/2/g"]
    services.push_preset(client, VOIX, 1, snapshot_dir=tmp_path)
    xr18.state["/ch/01/eq/2/g"] = avant
    assert not services.check_undo(client, [1], snapshot_dir=tmp_path).risky


def test_second_annuler_du_kit_signale_le_travail_fait_depuis(xr18, client, tmp_path: Path) -> None:
    ancien = services.apply_kit(client, [(1, VOIX), (2, VOIX), (3, VOIX)], snapshot_dir=tmp_path)
    xr18.state["/ch/03/config/name"] = "Mon travail"
    services.apply_kit(client, [(1, KICK), (2, KICK)], snapshot_dir=tmp_path)
    assert not services.check_undo(client, [1, 2], snapshot_dir=tmp_path).risky
    services.undo_channel(client, 1, snapshot_dir=tmp_path)
    services.undo_channel(client, 2, snapshot_dir=tmp_path)
    channels = [report.channel for report in ancien.channels]
    assert list(services.check_undo(client, channels, snapshot_dir=tmp_path).changed) == [3]


def test_sauvegarde_ancienne(xr18, client, tmp_path: Path) -> None:
    services.push_preset(client, VOIX, 1, snapshot_dir=tmp_path)
    edit_snapshot(find_undo(1, tmp_path), saved_at="2026-12-15T18:08:35+00:00")
    check = services.check_undo(client, [1], snapshot_dir=tmp_path)
    assert check.old and check.saved_at.year == 2026


def test_sauvegarde_d_une_version_precedente_dite_inverifiable(xr18, client, tmp_path: Path) -> None:
    services.push_preset(client, VOIX, 1, snapshot_dir=tmp_path)
    edit_snapshot(find_undo(1, tmp_path), sent=None)
    check = services.check_undo(client, [1], snapshot_dir=tmp_path)
    assert check.unknown == [1] and check.risky


def test_cli_refuse_sans_force(xr18, client, monkeypatch, tmp_path: Path, capsys) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    args = ["undo", "--host", xr18.host, "--port", str(xr18.port), "--channel", "1"]
    services.push_preset(client, VOIX, 1)
    xr18.state["/ch/01/config/name"] = "Mon travail"
    assert cli.main(args) == 1
    assert xr18.state["/ch/01/config/name"] == "Mon travail"
    assert "--force" in capsys.readouterr().err
    assert cli.main([*args, "--force"]) == 0
    assert xr18.state["/ch/01/config/name"] == ""
