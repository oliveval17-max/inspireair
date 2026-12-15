"""Lot 1 du plan d'action du 15 décembre 2026 : ce qui s'entend, ou perd un réglage.

Numéros entre parenthèses = points de docs/ROADMAP.md. La console émulée
(tests/xr18_emulator.py) perd ici des paquets, comme un vrai réseau Wi-Fi.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from xr18_emulator import EmulatedXR18

from inspireair import cli, services
from inspireair.client import XAirClient
from inspireair.gui.library import PRESETS_ROOT, eq_curve_db, format_raw_processing
from inspireair.model import BLOCKS, Preset
from inspireair.oscmap import preset_to_osc
from inspireair.snapshot import undo_depth
from inspireair.storage import load_preset, save_preset
from inspireair.xae_import import chn_to_preset_values, finalize_preset, preset_to_chn_lines

PRESETS = sorted(PRESETS_ROOT.rglob("*.yaml"))


def shipped(stem: str) -> Preset:
    return load_preset(next(PRESETS_ROOT.rglob(f"{stem}.yaml")))


class UnreliableXR18(EmulatedXR18):
    """Console émulée qui perd les messages que le test désigne."""

    def __init__(self, *args, **kwargs) -> None:
        self.lost_queries: dict[str, int] = {}  # nœud -> nombre de requêtes perdues
        self.lost_sets: dict[str, int] = {}  # adresse -> nombre de réglages perdus
        self.off = False
        super().__init__(*args, **kwargs)

    def _answer(self, address, sender) -> None:
        if self.off or self._lose(self.lost_queries, address):
            return
        super()._answer(address, sender)

    def _set(self, address, tags, params) -> None:
        if self.off or self._lose(self.lost_sets, address):
            return
        super()._set(address, tags, params)

    @staticmethod
    def _lose(table: dict[str, int], address: str) -> bool:
        if table.get(address, 0) <= 0:
            return False
        table[address] -= 1
        return True


@pytest.fixture
def xr18():
    console = UnreliableXR18()
    yield console
    console.close()


def client_for(console, timeout: float = 0.6) -> XAirClient:
    return XAirClient(console.host, port=console.port, timeout=timeout, pacing=0.001)


# --- 1.1 et 1.6 : la bibliothèque livrée -----------------------------------------


@pytest.mark.parametrize("path", PRESETS, ids=lambda p: p.stem)
def test_preset_livre_complet(path: Path) -> None:
    """(1.1) Rien ne doit rester de l'ancienne tranche."""
    preset = load_preset(path)
    assert {band.band for band in preset.eq} == {1, 2, 3, 4}
    if path.stem == "clavier-polyvalent-standard":  # retour aux : ni HPF, ni comp, ni gate
        assert preset.blocks() == {"config", "eq"}
    else:
        assert preset.blocks() == set(BLOCKS)


@pytest.mark.parametrize("path", PRESETS, ids=lambda p: p.stem)
def test_preset_livre_n_ajoute_pas_de_gain_par_le_compresseur(path: Path) -> None:
    """(1.6) 0 dB ENVOYÉ, même compresseur coupé ; la valeur conseillée est dans la note."""
    preset = load_preset(path)
    if preset.comp is None:
        return
    assert dict(preset_to_osc(preset, 1))["/ch/01/dyn/mgain"] == 0.0
    if preset.comp.on:
        assert "gain de compensation" in preset.notes


def test_voix_apres_guitare_sans_reste(xr18, tmp_path: Path) -> None:
    client = client_for(xr18)
    services.push_preset(client, shipped("rythmique-di-simulation-standard"), 12, snapshot_dir=tmp_path)
    services.push_preset(client, shipped("lead-homme-sm58-standard"), 12, snapshot_dir=tmp_path)
    assert xr18.state["/ch/12/eq/4/type"] == 2  # PEQ, plus le coupe-haut de la guitare
    assert xr18.state["/ch/12/eq/4/g"] == pytest.approx(0.5)  # 0 dB


# --- 1.2 : EQ coupé ----------------------------------------------------------------


def test_aspirer_un_eq_coupe_le_garde_coupe(xr18, tmp_path: Path) -> None:
    xr18.state["/ch/03/eq/on"] = 0
    client = client_for(xr18)
    grabbed = services.grab_channel(client, 3)
    again = load_preset(save_preset(grabbed, tmp_path / "t.yaml"))  # passe par le fichier
    assert again.eq_on is False
    assert dict(preset_to_osc(again, 3))["/ch/03/eq/on"] == 0
    assert services.compare_channel_explained(client, again, 3).identical
    assert all(gain == 0 for _, gain in eq_curve_db(again))
    assert any("EQ : OFF" in line for line in format_raw_processing(again))


def test_eq_allume_par_defaut() -> None:
    preset = shipped("caisse-claire-top-standard")
    assert preset.eq_on is None and "eq_on" not in {k for k, v in preset.to_dict().items() if v is not None}
    assert dict(preset_to_osc(preset, 1))["/ch/01/eq/on"] == 1


@pytest.mark.parametrize("text", ["/eq OFF\n/eq/1 PEQ 69.0 +3.00 2.0\n",
                                  "/ch/01/eq/on 0\n/ch/01/eq/1/type PEQ\n/ch/01/eq/1/f 69\n"])
def test_import_export_eq_coupe(text: str) -> None:
    preset = finalize_preset(chn_to_preset_values(text, 1))
    assert preset.eq and preset.eq_on is False
    assert "/eq OFF" in preset_to_chn_lines(preset, 1)


# --- 1.7 : ordre dans un bloc --------------------------------------------------------


def order(preset: Preset, node: str) -> list[str]:
    return [a.rsplit("/", 1)[1] for a, _ in preset_to_osc(preset, 1) if f"/{node}/" in a]


def test_on_en_dernier_off_en_premier() -> None:
    tom, neutral = shipped("tom-alto-12-standard"), shipped("tranche-neutre")
    for node in ("gate", "dyn"):
        assert order(tom, node)[-1] == "on"  # réglé d'abord, allumé ensuite
        assert order(neutral, node)[0] == "on"  # coupé d'abord
    assert order(tom, "preamp") == ["hpf", "hpon"]
    assert order(neutral, "preamp") == ["hpon", "hpf"]


# --- 1.4 : une réponse perdue --------------------------------------------------------


def test_lecture_retentee(xr18, tmp_path: Path) -> None:
    xr18.lost_queries = {"/ch/04/eq/3": 2}
    report = services.push_preset(client_for(xr18), shipped("tom-alto-12-standard"), 4, snapshot_dir=tmp_path)
    assert report.unconfirmed == [] and undo_depth(4, tmp_path) == 1


# --- 1.3 : envois vérifiés -----------------------------------------------------------


def test_reglage_perdu_renvoye(xr18, tmp_path: Path) -> None:
    xr18.lost_sets = {"/ch/04/eq/2/g": 1}
    client, preset = client_for(xr18), shipped("tom-alto-12-standard")
    report = services.push_preset(client, preset, 4, snapshot_dir=tmp_path)
    assert report.unconfirmed == []
    assert services.compare_channel_explained(client, preset, 4).identical


def test_reglage_toujours_refuse_est_signale(xr18, tmp_path: Path) -> None:
    xr18.lost_sets = {"/ch/04/eq/2/g": 99}
    report = services.push_preset(
        client_for(xr18), shipped("tom-alto-12-standard"), 4, snapshot_dir=tmp_path
    )
    assert report.unconfirmed == ["EQ bande 2 — gain"]


def test_annuler_incomplet_garde_la_sauvegarde(xr18, tmp_path: Path) -> None:
    client = client_for(xr18)
    before = xr18.state["/ch/04/eq/2/g"]
    services.push_preset(client, shipped("tom-alto-12-standard"), 4, snapshot_dir=tmp_path)
    xr18.lost_sets = {"/ch/04/eq/2/g": 99}
    report = services.undo_channel(client, 4, snapshot_dir=tmp_path)
    assert report.unconfirmed and not report.restored and report.remaining == 1
    xr18.lost_sets = {}  # le réseau revient : Annuler marche, rien n'était perdu
    report = services.undo_channel(client, 4, snapshot_dir=tmp_path)
    assert report.restored and report.remaining == 0
    assert xr18.state["/ch/04/eq/2/g"] == pytest.approx(before)


def test_annuler_ne_reste_pas_bloque_pour_toujours(xr18, tmp_path: Path) -> None:
    """Un réglage que la console refuse deux fois de suite ne condamne pas l'historique."""
    client = client_for(xr18)
    services.push_preset(client, shipped("tom-alto-12-standard"), 4, snapshot_dir=tmp_path)
    services.push_preset(client, shipped("charley-standard"), 4, snapshot_dir=tmp_path)
    xr18.lost_sets = {"/ch/04/eq/2/g": 99}
    assert not services.undo_channel(client, 4, snapshot_dir=tmp_path).restored
    report = services.undo_channel(client, 4, snapshot_dir=tmp_path)
    assert report.restored and report.unconfirmed and report.remaining == 1


def test_console_eteinte_pendant_annuler_garde_tout(xr18, tmp_path: Path, monkeypatch) -> None:
    client = client_for(xr18, timeout=0.15)
    services.push_preset(client, shipped("tom-alto-12-standard"), 4, snapshot_dir=tmp_path)
    push = client.push

    def push_then_off(items):
        sent = push(items)
        xr18.off = True
        return sent

    monkeypatch.setattr(client, "push", push_then_off)
    for _ in range(3):
        with pytest.raises(services.ConsoleUnreachable, match="gardée"):
            services.undo_channel(client, 4, check=False, snapshot_dir=tmp_path)
    assert undo_depth(4, tmp_path) == 1


# --- 1.5 : kits interrompus -----------------------------------------------------------


def three() -> list[tuple[int, Preset]]:
    return [(1, shipped("grosse-caisse-micro-unique-standard")),
            (2, shipped("caisse-claire-top-standard")),
            (3, shipped("charley-standard"))]


def test_kit_sans_envoi_ne_laisse_aucune_sauvegarde(xr18, tmp_path: Path) -> None:
    client = client_for(xr18, timeout=0.15)
    first = services.apply_kit(client, three(), snapshot_dir=tmp_path)
    xr18.lost_queries = {"/ch/03/dyn": 99}
    with pytest.raises(services.ServiceError, match="canal 3"):
        services.apply_kit(client, three(), snapshot_dir=tmp_path)
    assert [undo_depth(c, tmp_path) for c in (1, 2, 3)] == [1, 1, 1]
    assert services.kit_undoable([1, 2, 3], first.group, tmp_path)


def test_kit_interrompu_reste_annulable(xr18, tmp_path: Path, monkeypatch) -> None:
    client = client_for(xr18)
    before = dict(xr18.state)
    push = client.push

    def push_or_fail(items):
        if items[0][0].startswith("/ch/02/"):
            push(items[:5])
            raise OSError(101, "Network is unreachable")
        return push(items)

    monkeypatch.setattr(client, "push", push_or_fail)
    report = services.apply_kit(client, three(), snapshot_dir=tmp_path)
    assert report.interrupted and [c.channel for c in report.channels] == [1, 2]
    assert undo_depth(3, tmp_path) == 0  # jamais envoyé : pas de retour fantôme
    monkeypatch.setattr(client, "push", push)
    assert services.undo_kit(client, [1, 2], report.group, snapshot_dir=tmp_path).restored
    for address, value in before.items():
        assert xr18.state[address] == (pytest.approx(value, abs=1e-6) if isinstance(value, float) else value)


def test_annuler_le_kit_incomplet_garde_toutes_les_sauvegardes(xr18, tmp_path: Path) -> None:
    client = client_for(xr18)
    kit = services.apply_kit(client, three(), snapshot_dir=tmp_path)
    xr18.lost_sets = {"/ch/02/eq/1/g": 99}
    report = services.undo_kit(client, [1, 2, 3], kit.group, snapshot_dir=tmp_path)
    assert not report.restored and services.kit_undoable([1, 2, 3], kit.group, tmp_path)
    xr18.lost_sets = {}
    assert services.undo_kit(client, [1, 2, 3], kit.group, snapshot_dir=tmp_path).restored


def test_cli_signale_un_reglage_non_confirme(xr18, tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    xr18.lost_sets = {"/ch/04/eq/2/g": 99}
    path = next(PRESETS_ROOT.rglob("tom-alto-12-standard.yaml"))
    code = cli.main(["push", str(path), "--host", xr18.host, "--port", str(xr18.port), "--channel", "4"])
    assert code == 1 and "EQ bande 2 — gain" in capsys.readouterr().err
