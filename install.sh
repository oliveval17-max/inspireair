#!/usr/bin/env bash
# Installation d'InspireAir en une commande (Ubuntu, Debian, Linux Mint…) :
#
#   curl -fsSL https://raw.githubusercontent.com/oliveval17-max/inspireair/main/install.sh | bash
#
# Ce que fait ce script, dans l'ordre :
#   1. vérifie Python 3.10 ou plus récent ;
#   2. installe si besoin, avec apt (mot de passe administrateur demandé) :
#      pipx (installe les applications Python proprement, chacune dans son
#      environnement isolé) et libxcb-cursor0 (requis par Qt sur Ubuntu) ;
#   3. installe InspireAir avec son interface graphique, via pipx ;
#   4. ajoute InspireAir au menu des applications, avec son icône.
#
# Relancer le script met InspireAir à jour. Pour désinstaller :
#   inspireair desktop --remove && pipx uninstall inspireair
#
# Variables utiles : INSPIREAIR_REF=<branche ou version> (défaut : main),
# INSPIREAIR_NO_APT=1 pour ne rien installer avec apt.

set -euo pipefail

REPO="https://github.com/oliveval17-max/inspireair"
REF="${INSPIREAIR_REF:-main}"

say()  { printf '\n\033[1;36m▶ %s\033[0m\n' "$*"; }
fail() { printf '\n\033[1;31m✖ %s\033[0m\n' "$*" >&2; exit 1; }

# 1. Python ---------------------------------------------------------------------
command -v python3 >/dev/null 2>&1 || fail "Python 3 est introuvable. Installez-le : sudo apt install python3"
python3 -c 'import sys; raise SystemExit(sys.version_info < (3, 10))' \
  || fail "InspireAir demande Python 3.10 ou plus récent ($(python3 --version) trouvé)."

# 2. Paquets système --------------------------------------------------------------
missing=()
command -v pipx >/dev/null 2>&1 || missing+=(pipx)
if command -v dpkg >/dev/null 2>&1 && ! dpkg -s libxcb-cursor0 >/dev/null 2>&1; then
  missing+=(libxcb-cursor0)
fi
if ((${#missing[@]})) && [[ "${INSPIREAIR_NO_APT:-0}" != "1" ]]; then
  command -v apt-get >/dev/null 2>&1 \
    || fail "Installez d'abord avec votre gestionnaire de paquets : ${missing[*]}"
  SUDO=""
  [[ "$(id -u)" -ne 0 ]] && SUDO="sudo"
  say "Installation des prérequis : ${missing[*]} (mot de passe administrateur demandé)"
  $SUDO apt-get update -qq
  $SUDO apt-get install -y "${missing[@]}"
fi
command -v pipx >/dev/null 2>&1 || fail "pipx est introuvable : sudo apt install pipx"

# 3. InspireAir --------------------------------------------------------------------
say "Installation d'InspireAir (${REF}) — le premier téléchargement de Qt peut prendre quelques minutes"
pipx install --force "inspireair[gui] @ git+${REPO}@${REF}"
pipx ensurepath >/dev/null 2>&1 || true

BIN_DIR="$(pipx environment --value PIPX_BIN_DIR 2>/dev/null || echo "$HOME/.local/bin")"

# 4. Menu des applications -----------------------------------------------------------
say "Ajout d'InspireAir au menu des applications"
"$BIN_DIR/inspireair" desktop

# Les versions antérieures au 28 décembre 2026 n'ont pas l'option --version.
INSTALLED="$("$BIN_DIR/inspireair" --version 2>/dev/null || echo "InspireAir")"

say "C'est prêt ! ${INSTALLED}"
cat <<EOF

  • InspireAir était déjà ouvert ? Fermez-le et relancez-le : la fenêtre ouverte
    est encore l'ancienne version. La version s'affiche en bas à droite.

  • Lancez InspireAir depuis le menu des applications (cherchez « InspireAir »),
    ou dans un terminal : inspireair-gui
  • Mise à jour : relancez cette même commande d'installation.
  • Si « inspireair » est introuvable dans un terminal, ouvrez-en un nouveau
    (le dossier $BIN_DIR vient d'être ajouté au PATH).

EOF
