"""Annuler à plusieurs niveaux : le scénario du débutant qui explore.

« J'essaie la caisse claire Rock punchy, puis la Funk sec… et je veux mon
réglage d'origine. » Avant : impossible (une seule sauvegarde, écrasée au
deuxième envoi). Maintenant : deux Annuler.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from inspireair import services
from inspireair.snapshot import UNDO_DEPTH, capture_snapshot, undo_depth, undo_history, undo_path


class Console:
    """Fausse XR18 qui GARDE l'état de ses tranches : ce qu'on y pousse s'y lit."""

    host = "192.0.2.41"

    def __init__(self) -> None:
        self.state: dict[str, object] = {}

    def ping(self) -> bool:
        return True

    def push(self, items):
        self.state.update(dict(items))
        return len(items)

    def capture(self, channel, nodes=None):
        p = f"/ch/{channel:02d}"
        s = self.state
        return {
            f"{p}/config": [s.get(f"{p}/config/name", "Origine"), s.get(f"{p}/config/color", 1), 0, 0],
            f"{p}/preamp": [0.5, 0, 0, s.get(f"{p}/preamp/hpon", 0), s.get(f"{p}/preamp/hpf", 0.1)],
            f"{p}/eq": [s.get(f"{p}/eq/on", 1)],
            f"{p}/eq/1": [s.get(f"{p}/eq/1/type", 2), s.get(f"{p}/eq/1/f", 0.3),
                          s.get(f"{p}/eq/1/g", 0.5), s.get(f"{p}/eq/1/q", 0.46)],
        }

    def name(self, channel: int) -> object:
        return self.capture(channel)[f"/ch/{channel:02d}/config"][0]


def presets_by_style():
    from inspireair.gui.library import scan_library

    drums = [p for _, p in scan_library()["Batterie"]]
    rock = next(p for p in drums if p.element == "Caisse claire")
    funk = next(p for p in drums if p.element == "Grosse caisse" and p.style == "Funk sec")
    return rock, funk


def test_le_debutant_retrouve_son_reglage_d_origine(tmp_path: Path) -> None:
    console = Console()
    first, second = presets_by_style()
    services.push_preset(console, first, 2, snapshot_dir=tmp_path)
    services.push_preset(console, second, 2, snapshot_dir=tmp_path)
    assert undo_depth(2, tmp_path) == 2

    report = services.undo_channel(console, 2, snapshot_dir=tmp_path)
    assert console.name(2) == first.config.name and report.remaining == 1
    report = services.undo_channel(console, 2, snapshot_dir=tmp_path)
    assert console.name(2) == "Origine" and report.remaining == 0
    with pytest.raises(services.ServiceError, match="Aucun snapshot"):
        services.undo_channel(console, 2, snapshot_dir=tmp_path)


def test_historique_limite(tmp_path: Path) -> None:
    console = Console()
    for _ in range(UNDO_DEPTH + 5):
        capture_snapshot(console, 3, tmp_path)
    history = undo_history(3, tmp_path)
    assert len(history) == UNDO_DEPTH
    assert history[-1].name == f"undo-ch03-{UNDO_DEPTH + 5:04d}.yaml"  # les plus récentes restent


def test_ancien_fichier_unique_est_le_plus_ancien_retour(tmp_path: Path) -> None:
    console = Console()
    legacy = undo_path(4, tmp_path)
    legacy.write_text(yaml.safe_dump({"channel": 4, "values": {"config": {"name": "Ancien", "color": 2}}}))
    first, _ = presets_by_style()
    services.push_preset(console, first, 4, snapshot_dir=tmp_path)
    assert undo_history(4, tmp_path)[0] == legacy and undo_depth(4, tmp_path) == 2
    services.undo_channel(console, 4, snapshot_dir=tmp_path)
    services.undo_channel(console, 4, snapshot_dir=tmp_path)
    assert console.name(4) == "Ancien" and not legacy.exists()


def test_kits_empiles_et_refus_si_canal_retouche(tmp_path: Path) -> None:
    console = Console()
    first, second = presets_by_style()
    kit_a = services.apply_kit(console, [(1, first), (2, first)], snapshot_dir=tmp_path)
    kit_b = services.apply_kit(console, [(1, second), (2, second)], snapshot_dir=tmp_path)
    assert kit_a.group != kit_b.group
    assert services.kit_undoable([1, 2], kit_b.group, tmp_path)
    assert not services.kit_undoable([1, 2], kit_a.group, tmp_path)  # B est au-dessus

    # Le canal 2 est retouché seul après le kit B : annuler B doit refuser.
    services.push_preset(console, first, 2, snapshot_dir=tmp_path)
    with pytest.raises(services.ServiceError, match="canal 2 a été modifié après ce kit"):
        services.undo_kit(console, [1, 2], kit_b.group, snapshot_dir=tmp_path)
    services.undo_channel(console, 2, snapshot_dir=tmp_path)  # on annule d'abord le canal

    services.undo_kit(console, [1, 2], kit_b.group, snapshot_dir=tmp_path)
    assert console.name(1) == first.config.name  # retour au kit A
    services.undo_kit(console, [1, 2], kit_a.group, snapshot_dir=tmp_path)
    assert console.name(1) == "Origine" and console.name(2) == "Origine"



def test_tranche_neutre_efface_le_nom_et_annuler_le_rend(tmp_path: Path) -> None:
    from inspireair.gui.library import scan_library

    console = Console()
    console.state["/ch/05/config/name"] = "Bass Guitar"
    neutral = next(p for _, p in scan_library()["Divers"] if p.element == "Tranche neutre")
    services.push_preset(console, neutral, 5, snapshot_dir=tmp_path)
    assert console.name(5) == ""  # remise à zéro : la console affichera le numéro
    services.undo_channel(console, 5, snapshot_dir=tmp_path)
    assert console.name(5) == "Bass Guitar"


# --- G1 (revue Mistral n° 4) : de quelle console vient la sauvegarde ? ----------


def test_la_sauvegarde_retient_le_nom_de_la_console(tmp_path: Path) -> None:
    console = Console()
    console.console_name = "XR18-MVM"
    capture_snapshot(console, 3, tmp_path)
    assert services.undo_origin(3, tmp_path) == "XR18-MVM"


def test_sauvegarde_ancienne_sans_nom_de_console(tmp_path: Path) -> None:
    capture_snapshot(Console(), 3, tmp_path)  # client sans nom connu
    assert services.undo_origin(3, tmp_path) is None
    assert services.origin_warning(None, "XR18-MVM") is None


def test_avertir_seulement_si_les_deux_noms_sont_connus_et_differents() -> None:
    assert services.origin_warning("XR18-MVM", "XR18-MVM") is None
    assert services.origin_warning("XR18-MVM", None) is None
    warning = services.origin_warning("XR18-MVM", "XR18-Salle")
    assert "XR18-MVM" in warning and "XR18-Salle" in warning


def test_le_client_retient_le_nom_de_la_console() -> None:
    from inspireair.client import XAirClient

    client = XAirClient("192.0.2.10", pacing=0)
    client._query = lambda address: ["V0.04", "XR18-MVM", "XR18", "1.19"]
    assert client.ping() and client.console_name == "XR18-MVM"
