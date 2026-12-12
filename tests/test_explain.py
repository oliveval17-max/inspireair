"""Comparer en langage humain : les écarts en Hz, dB, ms, ON/OFF."""

from __future__ import annotations

import pytest

from inspireair import services
from inspireair.explain import explain_all, format_value
from inspireair.model import Preset
from inspireair.oscmap import snapshot_to_preset_values
from inspireair.snapshot import compare_details

FMR = {
    "/ch/01/config": ["Overhd G", 4, 0, 0],
    "/ch/01/preamp": [0.5, 0, 1, 1, 0.8199999928474426],
    "/ch/01/gate": [1, 3, 0.09375, 0.7894737124443054, 0.0416666679084301, 0.64, 0.72, 0],
    "/ch/01/dyn": [1, 0, 0, 1, 0.18333333730697632, 7, 0.2, 0.0, 0.15, 0.46, 0.41, 1.0, 0, 0],
    "/ch/01/eq": [1],
    "/ch/01/eq/1": [2, 0.26499998569488525, 0.5, 0.4647887349128723],
}


def fmr_preset() -> Preset:
    values = snapshot_to_preset_values(FMR, "/ch/01")
    return Preset.from_dict({"instrument": "Batterie", "element": "OH", "style": "x", **values})


def test_preset_identique_aucun_ecart() -> None:
    assert compare_details(fmr_preset(), FMR, 1) == []


def test_ecarts_traduits_en_vraies_unites() -> None:
    preset = fmr_preset()
    preset.gate.thr = -40.0
    preset.eq[0].gain = 3.5
    preset.hpf.on = False
    preset.config.name = "Kick 22"
    sentences = [d.sentence() for d in explain_all(compare_details(preset, FMR, 1))]
    assert "Gate — seuil : preset -40 dB, console -72.5 dB" in sentences
    assert "EQ bande 1 — gain : preset +3.5 dB, console 0 dB" in sentences
    assert "HPF — activé : preset OFF, console ON" in sentences
    assert "Tranche — nom : preset « Kick 22 », console « Overhd G »" in sentences
    assert len(sentences) == 4


@pytest.mark.parametrize(
    ("node", "field", "wire", "text"),
    [
        ("preamp", "hpf", 0.82, "233 Hz"),
        ("eq", "f", 0.8, "5.02 kHz"),
        ("eq", "f", 0.5, "632 Hz"),
        ("gate", "release", 1.0, "4000 ms"),
        ("gate", "thr", 1.0, "0 dB"),
        ("dyn", "ratio", 7, "5:1"),
        ("gate", "attack", 0.0416666, "5 ms"),
        ("dyn", "mix", 1.0, "100 %"),
        ("config", "color", 12, "bleu inversé"),
        ("config", "name", "", "(sans nom)"),
        ("eq", "type", 2, "PEQ"),
    ],
)
def test_format_value(node, field, wire, text) -> None:
    assert format_value(node, field, wire) == text


class Fake:
    host = "x"

    def ping(self):
        return True

    def capture(self, channel, nodes=None):
        return dict(FMR)


def test_service_compare_explique() -> None:
    preset = fmr_preset()
    assert services.compare_channel_explained(Fake(), preset, 1).identical
    preset.comp.ratio = 2.0
    report = services.compare_channel_explained(Fake(), preset, 1)
    assert [d.sentence() for d in report.differences] == [
        "Compresseur — ratio : preset 2:1, console 5:1"
    ]


def test_valeur_du_preset_non_arrondie() -> None:
    """Le preset dit 100 Hz : on affiche 100 Hz, pas les 101 Hz de la grille console."""
    preset = fmr_preset()
    preset.hpf.freq = 100.0
    preset.comp.release = 90.0
    sentences = [d.sentence() for d in explain_all(compare_details(preset, FMR, 1), preset)]
    assert "HPF — fréquence : preset 100 Hz, console 233 Hz" in sentences
    assert "Compresseur — relâche : preset 90 ms, console 77 ms" in sentences


def test_frequence_juste_sous_1_khz_arrondie_en_khz() -> None:
    """C2 (revue Mistral n° 3) : 999,6 Hz s'arrondit à « 1 kHz », pas « 1000 Hz »."""
    from inspireair.explain import format_real

    assert format_real("f", 999.6) == "1 kHz"
    assert format_real("f", 999.4) == "999 Hz"
    assert format_real("f", 1000) == "1 kHz"
