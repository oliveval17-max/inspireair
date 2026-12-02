from pathlib import Path

import pytest

from inspireair.storage import load_preset, save_preset, schema_errors

ROOT = Path(__file__).resolve().parents[1] / "src" / "inspireair"


@pytest.mark.parametrize(
    "path",
    sorted((ROOT / "presets").rglob("*.yaml")) + sorted((ROOT / "presets").rglob("*.yml")) + sorted((ROOT / "presets").rglob("*.json")),
)
def test_shipped_presets_validate(path: Path) -> None:
    assert schema_errors(path) == []
    preset = load_preset(path)
    assert preset.instrument in (
        "Batterie",
        "Percussions",
        "Guitares",
        "Claviers",
        "Cuivres & Vents",
        "Voix",
        "Divers",
        "Capture",
        "Import",
    )


def test_yaml_json_roundtrip(tmp_path: Path) -> None:
    preset = load_preset(ROOT / "presets" / "batterie" / "caisse-claire-top-rock-punchy.yaml")
    json_path = save_preset(preset, tmp_path / "x.json", fmt="json")
    yaml_path = save_preset(preset, tmp_path / "x.yaml", fmt="yaml")
    assert load_preset(json_path) == preset
    assert load_preset(yaml_path) == preset


def test_schema_rejects_bad_type(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text(
        "instrument: Batterie\nelement: Grosse caisse\nstyle: Funk sec\n"
        "hpf:\n  on: true\n  freq: not-a-number\n",
        encoding="utf-8",
    )
    assert schema_errors(bad)


def test_schema_accepts_grab_nulls() -> None:
    data = {
        "instrument": "Capture",
        "element": "Canal 1",
        "style": "Balance capturée",
        "variant": None,
        "tessiture": None,
        "notes": "Capturée depuis la console",
        "author": None,
        "version": "1",
        "config": {"name": "Overhd G", "color": 4},
        "hpf": {"on": True, "freq": 233.3},
    }
    assert schema_errors("<grab>", data) == []


def test_save_preset_fmt_yml_ecrit_du_yaml(tmp_path: Path) -> None:
    """fmt='yml' (sans point) doit écrire du YAML, pas du JSON."""
    preset = load_preset(ROOT / "presets" / "divers" / "tranche-neutre.yaml")
    out = save_preset(preset, tmp_path / "x.yml", fmt="yml")
    assert out.read_text(encoding="utf-8").lstrip().startswith("instrument:")
    assert load_preset(out) == preset
