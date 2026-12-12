"""Emplacements des fichiers de l'utilisateur, au même endroit pour tout InspireAir.

Tout vit sous un seul dossier de données (norme XDG, Linux) :

    ~/.local/share/inspireair/          (ou $XDG_DATA_HOME/inspireair)
    ├── mes-tranches/                    tranches personnelles (« Mes tranches »)
    └── snapshots/                       sauvegardes undo, une par canal

Un seul dossier à sauvegarder, à joindre à un rapport de bug ou à effacer.
Les chemins sont recalculés à chaque appel : XDG_DATA_HOME est respecté même
s'il change après l'import (tests, sessions multiples).
"""

from __future__ import annotations

import os
from pathlib import Path

APP_DIR_NAME = "inspireair"

LEGACY_SNAPSHOT_DIR = Path.home() / ".inspireair" / "snapshots"
"""Ancien emplacement des snapshots undo (premières versions), lu en secours."""


def data_root() -> Path:
    """Dossier racine des données utilisateur d'InspireAir."""
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / APP_DIR_NAME


def personal_root() -> Path:
    """Tranches sauvegardées par l'utilisateur (hors dépôt)."""
    return data_root() / "mes-tranches"


def snapshot_dir() -> Path:
    """Snapshots undo pris avant chaque push."""
    return data_root() / "snapshots"
