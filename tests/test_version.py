"""Le numéro de version est le même partout (seuil de licence : voir NOTICE)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

import inspireair
from inspireair import version
from inspireair.cli import main

ROOT = Path(__file__).resolve().parents[1]


def test_version_identique_dans_pyproject_et_le_paquet():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    declared = re.search(r'^version = "([^"]+)"', pyproject, re.MULTILINE).group(1)
    assert declared == inspireair.__version__


def test_version_posterieure_au_changement_de_licence():
    """0.1.1 désigne la version MIT (NOTICE) : le code GPL doit porter un autre numéro."""
    parts = tuple(int(x) for x in inspireair.__version__.split(".")[:3])
    assert parts >= (0, 1, 2)


# --- Version visible (point 2.0) : elle change à chaque mise à jour ---------------


class _Installed:
    def __init__(self, direct_url: str | None) -> None:
        self.direct_url = direct_url

    def read_text(self, name: str) -> str | None:
        return self.direct_url if name == "direct_url.json" else None


def _install(monkeypatch, direct_url: str | None) -> None:
    monkeypatch.setattr(version, "distribution", lambda _name: _Installed(direct_url))


FROM_GITHUB = (
    '{"url": "https://github.com/oliveval17-max/inspireair", "vcs_info": '
    '{"vcs": "git", "commit_id": "4769efc2d938fa252608d90d79304928d39dac18"}}'
)


def test_version_installee_depuis_github_montre_le_commit(monkeypatch):
    _install(monkeypatch, FROM_GITHUB)
    assert version.version_label() == f"{inspireair.__version__} (4769efc)"


@pytest.mark.parametrize(
    "direct_url",
    [None, "", "{abîmé", "[]", '{"vcs_info": null}',
     '{"url": "file:///x", "dir_info": {"editable": true}}'],
)
def test_version_sans_commit_connu_reste_lisible(monkeypatch, direct_url):
    _install(monkeypatch, direct_url)
    assert version.version_label() == inspireair.__version__


def test_version_paquet_non_installe(monkeypatch):
    def absent(_name):
        raise version.PackageNotFoundError

    monkeypatch.setattr(version, "distribution", absent)
    assert version.version_label() == inspireair.__version__


def test_cli_version(monkeypatch, capsys):
    _install(monkeypatch, FROM_GITHUB)
    with pytest.raises(SystemExit) as stop:
        main(["--version"])
    assert stop.value.code == 0
    assert capsys.readouterr().out.strip() == f"InspireAir {inspireair.__version__} (4769efc)"
