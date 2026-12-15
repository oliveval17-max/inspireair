"""Services (pousser, annuler, comparer, aspirer, kit) avec une fausse console.

Le faux client renvoie le dump réel du canal 1 (scène FMR, XR18 fw 1.19)
pour chaque canal, enregistre les envois, et peut simuler une console
muette ou une capture qui échoue sur un canal donné.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from console_fakes import with_pushed

from inspireair import cli, services
from inspireair.client import XAirError
from inspireair.gui.library import PRESETS_ROOT
from inspireair.storage import load_preset

FMR_CH1 = {
    "config": ["Overhd G", 4, 0, 0],
    "preamp": [0.5, 0, 1, 1, 0.8199999928474426],
    "gate": [1, 3, 0.09375, 0.7894737124443054, 0.0416666679084301, 0.64, 0.72, 0],
    "dyn": [1, 0, 0, 1, 0.18333333, 7, 0.2, 0.0, 0.15, 0.46, 0.41, 1.0, 0, 0],
    "eq": [1],
    "eq/1": [2, 0.265, 0.5, 0.4647887349128723],
}


class FakeConsole:
    host = "192.0.2.10"

    def __init__(self, *, online: bool = True, broken_channel: int | None = None) -> None:
        self.online = online
        self.broken_channel = broken_channel
        self.pushed: list[tuple[str, object]] = []
        self.captured: list[int] = []

    def ping(self) -> bool:
        return self.online

    def push(self, items):
        self.pushed.extend(items)
        return len(items)

    def capture(self, channel: int, nodes=None):
        if channel == self.broken_channel:
            raise XAirError("pas de réponse")
        self.captured.append(channel)
        prefix = f"/ch/{channel:02d}" if channel <= 16 else "/rtn/aux"
        replies = {f"{prefix}/{node}": list(values) for node, values in FMR_CH1.items()}
        return with_pushed(replies, self.pushed, prefix)


@pytest.fixture
def preset():
    return load_preset(next(PRESETS_ROOT.glob("batterie/caisse-claire-*.yaml")))


def test_push_sauvegarde_puis_envoie(tmp_path: Path, preset) -> None:
    console = FakeConsole()
    report = services.push_preset(console, preset, 2, snapshot_dir=tmp_path)
    assert report.undo_file == tmp_path / "undo-ch02-0001.yaml" and report.undo_file.exists()
    assert report.sent == len(console.pushed) > 0
    assert report.gate_last


def test_push_console_muette_n_envoie_rien(tmp_path: Path, preset) -> None:
    console = FakeConsole(online=False)
    with pytest.raises(services.ConsoleUnreachable):
        services.push_preset(console, preset, 2, snapshot_dir=tmp_path)
    assert console.pushed == [] and not list(tmp_path.iterdir())


def test_push_annule_si_undo_impossible(tmp_path: Path, preset) -> None:
    console = FakeConsole(broken_channel=2)
    with pytest.raises(services.ServiceError, match="rien n'a été envoyé"):
        services.push_preset(console, preset, 2, snapshot_dir=tmp_path)
    assert console.pushed == []


def test_push_sans_undo(tmp_path: Path, preset) -> None:
    console = FakeConsole(broken_channel=2)
    report = services.push_preset(console, preset, 2, undo=False, verify=False, snapshot_dir=tmp_path)
    assert report.undo_file is None and report.sent > 0


def test_undo_rejoue_la_sauvegarde(tmp_path: Path, preset) -> None:
    console = FakeConsole()
    services.push_preset(console, preset, 3, snapshot_dir=tmp_path)
    console.pushed.clear()
    report = services.undo_channel(console, 3, snapshot_dir=tmp_path)
    assert report.sent == len(console.pushed) > 0
    assert console.pushed[-1][0].startswith("/ch/03/gate/")


def test_undo_sans_sauvegarde(tmp_path: Path) -> None:
    with pytest.raises(services.ServiceError, match="Aucun snapshot"):
        services.plan_undo(4, tmp_path)


def test_compare_et_grab(preset) -> None:
    console = FakeConsole()
    grabbed = services.grab_channel(console, 1, instrument="Batterie", style="Rock punchy")
    assert grabbed.element == "Canal 1" and grabbed.gate and grabbed.comp
    assert services.compare_channel(console, grabbed, 1) == []
    assert services.compare_channel(console, preset, 1)


def test_kit_sauvegarde_tout_avant_le_premier_envoi(tmp_path: Path, preset) -> None:
    """Une capture ratée sur le 3e canal : aucun canal n'est modifié."""
    console = FakeConsole(broken_channel=3)
    plan = [(1, preset), (2, preset), (3, preset)]
    with pytest.raises(services.ServiceError, match="canal 3"):
        services.apply_kit(console, plan, snapshot_dir=tmp_path)
    assert console.pushed == []


def test_kit_complet(tmp_path: Path, preset) -> None:
    console = FakeConsole()
    report = services.apply_kit(console, [(1, preset), (17, preset)], snapshot_dir=tmp_path)
    assert [c.channel for c in report.channels] == [1, 17]
    assert all(c.undo_file and c.undo_file.exists() for c in report.channels)
    assert report.sent == report.planned == len(console.pushed)


def test_kit_refuse_un_canal_en_double(preset) -> None:
    with pytest.raises(services.ServiceError, match="deux fois"):
        services.plan_kit([(5, preset), (5, preset)])


def test_kit_no_undo_dans_le_cli() -> None:
    args = cli.build_parser().parse_args(["kit", "k.yaml", "--host", "x", "--no-undo"])
    assert args.no_undo


def test_cli_affiche_les_erreurs_de_service(monkeypatch, tmp_path: Path, capsys) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.setattr("inspireair.snapshot.LEGACY_SNAPSHOT_DIR", tmp_path / "ancien")
    code = cli.main(["undo", "--host", "192.0.2.1", "--channel", "7", "--dry-run"])
    assert code == 1
    assert "Aucun snapshot undo pour le canal 7" in capsys.readouterr().err


def test_retour_aux_sans_gate_ni_comp(tmp_path: Path, preset) -> None:
    """Canaux 17-18 (retour aux, ex. clavier en G/D) : ni HPF, ni gate, ni comp."""
    assert preset.hpf and preset.gate and preset.comp
    console = FakeConsole()
    report = services.push_preset(console, preset, 17, snapshot_dir=tmp_path)
    assert report.skipped == ["comp", "gate", "hpf"]
    addresses = [address for address, _ in console.pushed]
    assert addresses and not any(
        "/gate/" in a or "/dyn/" in a or "/preamp/" in a for a in addresses
    )
    assert all(a.startswith("/rtn/aux/") for a in addresses)


def test_retour_aux_ne_demande_pas_gate_ni_dyn() -> None:
    """Sinon la console ne répond pas, la sauvegarde undo échoue et le push est annulé."""
    from inspireair.oscmap import capture_nodes

    nodes = capture_nodes(18)
    assert not any(n.endswith(("/gate", "/dyn", "/preamp")) for n in nodes)
    assert any(n.endswith("/dyn") for n in capture_nodes(16))


def test_retour_aux_rien_a_envoyer(preset) -> None:
    with pytest.raises(services.ServiceError, match="Rien à envoyer"):
        services.plan_push(preset, 17, {"hpf", "gate", "comp"})


def test_cli_signale_les_blocs_ignores(capsys) -> None:
    path = next(PRESETS_ROOT.glob("batterie/caisse-claire-*.yaml"))
    assert cli.main(["push", str(path), "--host", "x", "--channel", "17", "--dry-run"]) == 0
    assert "pas de comp, gate, hpf" in capsys.readouterr().out


# --- Plan correctif, revue Mistral n° 3 (lot A) --------------------------------


def test_cli_fichier_absent_message_clair(tmp_path: Path, capsys) -> None:
    """A1 : plus de trace technique brute, un message et le code 1."""
    assert cli.main(["show", str(tmp_path / "absent.yaml")]) == 1
    err = capsys.readouterr().err
    assert "absent.yaml" in err and "Traceback" not in err


def test_cli_yaml_casse_message_clair(tmp_path: Path, capsys) -> None:
    broken = tmp_path / "casse.yaml"
    broken.write_text("instrument: [Batterie\nelement: : :\n", encoding="utf-8")
    assert cli.main(["show", str(broken)]) == 1
    assert "illisible" in capsys.readouterr().err


def test_type_eq_inconnu_venu_de_la_console() -> None:
    """A3 : une valeur filaire hors liste donne une erreur claire, pas un plantage."""
    from inspireair.codecs import ConsoleDataError, decode_value

    with pytest.raises(ConsoleDataError, match="type d'EQ inconnu"):
        decode_value("eq", "type", 9)
    assert issubclass(ConsoleDataError, ValueError)  # rattrapée par les filets existants


def test_cli_donnee_console_inattendue(monkeypatch, capsys) -> None:
    from inspireair.codecs import ConsoleDataError

    def boom(args):
        raise ConsoleDataError("type d'EQ inconnu reçu de la console : 9")

    monkeypatch.setattr(cli, "cmd_show", boom)  # lu par build_parser() dans main()
    assert cli.main(["show", "x.yaml"]) == 1
    assert "Erreur console" in capsys.readouterr().err


def test_kit_refuse_17_et_18_meme_tranche(preset) -> None:
    """A4 : 17 et 18 sont la même tranche (retour aux) — comme un canal en double."""
    with pytest.raises(services.ServiceError, match="même tranche"):
        services.plan_kit([(17, preset), (18, preset)])
