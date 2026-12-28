"""Version affichée : le numéro, plus l'identifiant de la mise à jour installée.

Le numéro (0.1.2) ne change qu'à chaque version publiée. `install.sh` installe
depuis GitHub : pip note alors le commit exact dans `direct_url.json` (PEP 610).
L'afficher suffit pour voir si une mise à jour est bien passée.
"""

from __future__ import annotations

import json
from importlib.metadata import PackageNotFoundError, distribution

from . import __version__

SHORT_COMMIT = 7
"""Longueur affichée, la même que sur la page GitHub du projet."""


def installed_commit() -> str | None:
    """Commit installé (abrégé), ou None (poste de développement, archive…)."""
    try:
        data = json.loads(distribution("inspireair").read_text("direct_url.json") or "{}")
        return str(data["vcs_info"]["commit_id"])[:SHORT_COMMIT] or None
    except (PackageNotFoundError, OSError, ValueError, KeyError, TypeError):
        return None  # une information d'affichage ne doit jamais empêcher le lancement


def version_label() -> str:
    """Ex. « 0.1.2 (878beb7) » ; « 0.1.2 » si le commit est inconnu."""
    commit = installed_commit()
    return f"{__version__} ({commit})" if commit else __version__
