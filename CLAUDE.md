# Consignes de reprise — InspireAir

Pour toute personne ou tout assistant qui reprend le projet. À lire en premier.

**Où en est-on, quoi faire ensuite** : section « Reprise » en tête de
[docs/ROADMAP.md](docs/ROADMAP.md). C'est la seule à tenir à jour ; ici, il n'y
a que les règles qui ne changent pas.

## Règles du projet

- **Jamais envoyés à la console** : gain d'entrée, fader, mute, départs (sends),
  source d'entrée. Tout envoi passe par `services.py` et `client.forbidden_reason`.
- **Annuler doit rendre la tranche exactement comme avant.** Au moindre doute sur
  une sauvegarde : ne rien envoyer, et le dire.
- **Gel des fonctions** : pas de nouveauté dans l'interface sans l'accord du
  mainteneur. Déjà acceptés : « Ma salle », kit « Mes tranches », lexique.
- **Compensation du compresseur à 0 dB** dans les presets livrés ; la valeur
  conseillée est dans la note.
- **Validé à l'oreille** ne se dit que d'un preset réellement écouté.
- **Aucun nom de personne** dans le dépôt : des rôles ou des pseudonymes. Une
  scène réelle ajoutée aux tests est d'abord anonymisée.
- La X32 est exclue du projet.

## Méthode

1. Un test qui **échoue** d'abord, puis la correction, puis la suite complète.
2. Une branche et une PR par sujet. Le mainteneur décide de la fusion :
   `install.sh` installe `main`, chaque fusion arrive donc aussitôt chez les
   utilisateurs.
3. Dire ce qui a été vérifié et comment : *reproduit* (console émulée), *lu* (dans
   le code) ou *à vérifier* (demande la vraie XR18). L'émulateur ne remplace pas
   la console.
4. Ce qui change les envois ou Annuler est essayé sur la XR18 **avant** la fusion.
5. Mettre à jour la feuille de route dans la même PR.
6. Répondre et documenter **en français**, avec des mots simples.

## Commandes

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev,gui]"
ruff check src tests
QT_QPA_PLATFORM=offscreen INSPIREAIR_REQUIRE_GUI=1 pytest -q
scripts/traductions.sh   # après tout changement d'un texte tr()
```

- `INSPIREAIR_REQUIRE_GUI=1` fait échouer les tests si Qt ne se charge pas, au
  lieu de sauter ceux de l'interface. Sur un serveur nu, installer d'abord :
  `libgl1 libegl1 libxkbcommon0 libxkbcommon-x11-0 libdbus-1-3`.
- La CI refuse une PR dont les fichiers `.ts` ne sont pas à jour avec le code.
- Essayer une branche sur le PC du mainteneur :
  `curl -fsSL https://raw.githubusercontent.com/oliveval17-max/inspireair/main/install.sh | INSPIREAIR_REF=<branche> bash`

## Pièges connus

- **YAML** : `on`, `off`, `yes` et `no` sans guillemets sont des booléens, y
  compris comme clés (point 2.2).
- **UDP** : aucun accusé de réception ; tout envoi doit être relu.
- **X-Air Edit 1.8.1 sous Linux** plante quand on écrase une scène : toujours
  enregistrer sous un nouveau nom.

Architecture et format des messages : [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
