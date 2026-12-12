#!/usr/bin/env bash
# Met à jour les fichiers de langue d'InspireAir.
#
#   scripts/traductions.sh          → relit le code, ajoute les nouveaux textes
#                                     dans chaque fichier .ts (sans rien effacer
#                                     de ce qui est déjà traduit)
#   scripts/traductions.sh --qm     → compile en plus les .ts en .qm (ce que
#                                     l'application charge au lancement)
#
# Outils fournis avec PySide6 : pyside6-lupdate, pyside6-lrelease.
set -euo pipefail
cd "$(dirname "$0")/.."
DIR=src/inspireair/translations
LANGS=(en de)

mapfile -t SOURCES < <(find src/inspireair -name '*.py' | sort)
for lang in "${LANGS[@]}"; do
  pyside6-lupdate "${SOURCES[@]}" -locations none -no-obsolete \
    -source-language fr -target-language "$lang" -ts "$DIR/inspireair_$lang.ts"
done
if [[ "${1:-}" == "--qm" ]]; then
  for ts in "$DIR"/inspireair_*.ts; do
    pyside6-lrelease "$ts" -qm "${ts%.ts}.qm"
  done
fi
