"""Raccourci de bureau (menu des applications Linux), sans droits administrateur."""

from __future__ import annotations

from pathlib import Path

from inspireair import cli, desktop


def test_installe_puis_retire_le_raccourci(monkeypatch, tmp_path: Path, capsys) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    assert cli.main(["desktop"]) == 0
    entry = tmp_path / "applications" / "inspireair.desktop"
    icon = tmp_path / "icons" / "inspireair.png"
    text = entry.read_text(encoding="utf-8")
    assert "Name=InspireAir" in text and f"Icon={icon}" in text
    assert "Exec=" in text and "inspireair-gui" in text
    assert "Terminal=false" in text and "StartupWMClass=inspireair" in text
    assert icon.read_bytes() == desktop.ICON_SOURCE.read_bytes()
    assert "ajouté au menu" in capsys.readouterr().out

    assert cli.main(["desktop", "--remove"]) == 0
    assert not entry.exists() and not icon.exists()
    assert cli.main(["desktop", "--remove"]) == 0  # deux fois : sans erreur
    assert "Rien à retirer" in capsys.readouterr().out


def test_chemin_avec_espace_entre_guillemets() -> None:
    text = desktop.desktop_entry("/home/moi/mes apps/inspireair-gui", Path("/x/icon.png"))
    assert 'Exec="/home/moi/mes apps/inspireair-gui"' in text


def test_script_d_installation_present() -> None:
    script = Path(__file__).parents[1] / "install.sh"
    text = script.read_text(encoding="utf-8")
    assert text.startswith("#!/usr/bin/env bash")
    assert 'pipx install --force "inspireair[gui] @ git+' in text
    assert "inspireair\" desktop" in text


def test_le_raccourci_vise_l_installation_courante(monkeypatch, tmp_path: Path) -> None:
    """Même si une autre copie d'inspireair-gui est dans le PATH."""
    venv_bin = tmp_path / "venv" / "bin"
    venv_bin.mkdir(parents=True)
    (venv_bin / "python").touch()
    (venv_bin / "inspireair-gui").touch()
    other = tmp_path / "ailleurs"
    other.mkdir()
    (other / "inspireair-gui").touch(mode=0o755)
    monkeypatch.setenv("PATH", str(other))
    monkeypatch.setattr(desktop.sys, "executable", str(venv_bin / "python"))
    assert desktop.gui_command() == str(venv_bin / "inspireair-gui")


def test_chemin_avec_caracteres_speciaux_echappes() -> None:
    """C5 (revue Mistral n° 3) : guillemets, $, ` et \\ échappés ; % doublé (spécification)."""
    text = desktop.desktop_entry('/opt/a "b"/$x`y`\\z%/inspireair-gui', Path("/x/icon.png"))
    assert 'Exec="/opt/a \\"b\\"/\\$x\\`y\\`\\\\z%%/inspireair-gui"' in text
    plain = desktop.desktop_entry("/usr/bin/inspireair-gui", Path("/x/icon.png"))
    assert "Exec=/usr/bin/inspireair-gui" in plain


def test_entree_de_menu_non_executable(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    entry, _ = desktop.install()
    assert entry.stat().st_mode & 0o777 == 0o644
