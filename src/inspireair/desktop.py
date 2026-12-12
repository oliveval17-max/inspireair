"""Raccourci de bureau : InspireAir dans le menu des applications (Linux).

`inspireair desktop` écrit, pour l'utilisateur courant uniquement (aucun
droit administrateur) :

    ~/.local/share/applications/inspireair.desktop   l'entrée du menu
    ~/.local/share/icons/inspireair.png               son icône

`inspireair desktop --remove` les retire. Les chemins suivent XDG_DATA_HOME.
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

APP_ID = "inspireair"  # nom du fichier .desktop ; la GUI s'annonce sous ce nom (Wayland)
ICON_SOURCE = Path(__file__).parent / "assets" / "branding" / "inspireair-icon.png"


def data_home() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")


def desktop_file() -> Path:
    return data_home() / "applications" / f"{APP_ID}.desktop"


def icon_file() -> Path:
    return data_home() / "icons" / f"{APP_ID}.png"


def gui_command() -> str:
    """Chemin absolu de l'inspireair-gui installé AVEC cet InspireAir.

    D'abord celui du même environnement que le Python en cours (pipx, venv) :
    chercher dans le PATH d'abord pouvait désigner une autre copie (ancienne
    installation de développement), constaté lors de l'essai de install.sh.
    """
    beside = Path(sys.executable).parent / "inspireair-gui"  # sans résoudre le lien du venv
    if beside.exists():
        return str(beside)
    return shutil.which("inspireair-gui") or "inspireair-gui"


# Spécification freedesktop « Desktop Entry », clé Exec : caractères qui
# imposent des guillemets, et ceux à échapper d'une barre oblique inverse dedans.
_EXEC_RESERVED = set(" \t\n\"'\\><~|&;$*?#()`")
_EXEC_ESCAPED = '"`$\\'


def exec_quote(command: str) -> str:
    """Chemin de programme pour la clé Exec (guillemets, échappements, % doublé)."""
    command = command.replace("%", "%%")  # % introduit les codes de champ (%f, %u…)
    if not any(char in _EXEC_RESERVED for char in command):
        return command
    escaped = "".join("\\" + char if char in _EXEC_ESCAPED else char for char in command)
    return f'"{escaped}"'


def desktop_entry(command: str, icon: Path) -> str:
    exec_field = exec_quote(command)
    return "\n".join(
        [
            "[Desktop Entry]",
            "Type=Application",
            "Name=InspireAir",
            "GenericName=Presets de tranches X-Air",
            "Comment=Bibliothèque de tranches standards pour consoles Behringer X-Air / XR18",
            f"Exec={exec_field}",
            f"Icon={icon}",
            "Terminal=false",
            "Categories=AudioVideo;Audio;",
            "Keywords=XR18;XR16;XR12;X-Air;Behringer;console;mixage;preset;",
            f"StartupWMClass={APP_ID}",
            "",
        ]
    )


def install() -> tuple[Path, Path]:
    """Crée (ou met à jour) l'entrée du menu et son icône."""
    icon = icon_file()
    icon.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ICON_SOURCE, icon)
    entry = desktop_file()
    entry.parent.mkdir(parents=True, exist_ok=True)
    entry.write_text(desktop_entry(gui_command(), icon), encoding="utf-8")
    entry.chmod(0o644)  # droits habituels d'une entrée de menu (pas un lanceur de bureau)
    return entry, icon


def remove() -> list[Path]:
    """Retire l'entrée du menu et son icône ; renvoie ce qui a été supprimé."""
    removed = []
    for path in (desktop_file(), icon_file()):
        if path.exists():
            path.unlink()
            removed.append(path)
    return removed
