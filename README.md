# InspireAir

> *Inspirez vos mixes. Expirez vos tranches.*
> *Aspirez le son de vos meilleures balances.*

Bibliothèque de presets de tranches de console pour les mixeurs **Behringer X-Air** (essayée sur **XR18** ; X18, MR18, XR16 et XR12 restent à confirmer), pilotés depuis **Linux** en OSC (UDP 10024). Conçue à la fois pour les **novices de l'ingénierie son** (presets standards pédagogiques, explications en langage humain) et pour les **pros** qui veulent capitaliser leurs balances.

## Fonctionnement

L'utilisateur choisit un canal cible (ex. CH 02), navigue dans le catalogue
**Instrument → Élément → Style**, coche éventuellement les blocs à appliquer
(HPF, Gate, EQ, Compressor, Config), et pousse le preset vers la console —
le résultat est visible en direct dans X-Air Edit.

### Sécurités intégrées

- Le **gain préampli** (headamp trim) et le **fader** ne sont jamais modifiés.
- Le **gate est toujours envoyé en dernier** (jamais de voix coupée par un
  preset mal ciblé).
- Le **gain de compensation du compresseur** (`mgain`) des presets livrés est
  toujours envoyé à **0 dB** : la valeur conseillée est dans la note du preset,
  à monter à l'oreille. Une tranche que vous avez aspirée garde la vôtre.
- **Chaque envoi est relu** : un réglage perdu sur le réseau est renvoyé, et ce
  que la console n'a pas pris est signalé. La sauvegarde d'un « Annuler » n'est
  retirée qu'une fois la restauration vérifiée.
- Le **mode du gate** et sa **clé de déclenchement** (keysrc) ne sont jamais
  écrasés : seul le profil dynamique du gate est poussé.
- Le bloc **Config** (nom + couleur de tranche) est opt-in, séparé du son ;
  la source d'entrée (insrc/rtnsrc) n'est jamais modifiée.

## Installation

### En une commande (Ubuntu, Debian, Linux Mint…)

Ouvrez un terminal et collez :

```bash
curl -fsSL https://raw.githubusercontent.com/oliveval17-max/inspireair/main/install.sh | bash
```

Le script vérifie Python (3.10 ou plus), installe si besoin `pipx` et
`libxcb-cursor0` (votre mot de passe administrateur est alors demandé),
installe InspireAir avec son interface dans un environnement isolé, puis
l'ajoute au **menu des applications** avec son icône. Lancez-le ensuite
depuis le menu (cherchez « InspireAir »), ou avec `inspireair-gui`.

- **Mettre à jour** : fermez InspireAir, puis relancez la même commande.
- **Vérifier la version installée** : elle est en bas à droite de la fenêtre, ou
  dans un terminal avec `inspireair --version`. Exemple : `0.1.2 (878beb7)`. Le
  code entre parenthèses change à chaque mise à jour ; c'est celui de la
  dernière modification installée, visible sur la page GitHub du projet.
- **Désinstaller** : `inspireair desktop --remove && pipx uninstall inspireair`
- Vous préférez lire le script avant de l'exécuter (c'est une bonne
  habitude) : [`install.sh`](install.sh), commenté ligne à ligne.

La bibliothèque de presets, les kits et l'icône sont embarqués dans le
paquet ; vos propres tranches restent dans `~/.local/share/inspireair/`
(« Mes tranches ») et ne sont jamais touchées par une mise à jour.

### Pour développer

```bash
git clone https://github.com/oliveval17-max/inspireair.git && cd inspireair
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev,gui]"
inspireair-gui
```

## Interface graphique (aperçu développeur)

La fenêtre InspireAir (PySide6, LGPL) : fenêtre unique à vues empilées,
thème sombre avec la palette de l'icône, panneau latéral par section,
cartes de presets, fil d'Ariane, filigrane de l'icône à 7 %.
**X-Air Edit n'est pas nécessaire** : InspireAir parle directement à la
console. Le garder ouvert à côté est toutefois conseillé, car on y voit chaque
changement d'InspireAir en direct.

Connexion à la console : bouton « Console… » dans la barre
d'état (recherche automatique sur le réseau ou adresse IP, mémorisée et
reconnectée au lancement), voyant vert/rouge, sélecteur de canal cible, et
les deux gros boutons **Pousser** (Ctrl+Entrée) et **Annuler** (Ctrl+Z),
plus **Aspirer…** (ranger le réglage d'un canal dans « Mes tranches ») et
**Comparer** (écarts entre le preset affiché et la console, en Hz/dB/ms).
En mode Pro, Pousser **et** Comparer ne portent que sur les blocs cochés.
Le bouton **↻** à côté du canal cible relit les noms des tranches (après un
renommage dans X-Air Edit, par exemple).
Sur la page Batterie, **Kit complet…** pousse tout un kit en un envoi : une
ligne par canal (numéro et nom de la console fixes), l'élément de la
bibliothèque choisi en face, pré-rempli d'après les noms de la console ; un ⚠
signale un nom qui ne colle pas, et **Annuler le kit** remet tous les canaux
comme avant.
En mode Novice, tout le preset est envoyé, avec une confirmation.

**Mode Pro** (bouton « Mode : Novice », qui devient « Mode : Pro ») : Pousser
et Annuler partent **sans confirmation**, et vous choisissez les blocs envoyés.
Seule exception : Annuler vous prévient s'il remonte à un envoi ancien, ou si la
console a changé depuis, car ces réglages plus récents seraient perdus.
Un bloc bleu avec ✓ part vers la console ; un bloc gris ne part pas, et la
console garde ses réglages actuels.

| Bloc | Ce qu'il envoie |
|---|---|
| **Nom/couleur** | nom et couleur de la tranche |
| **HPF** | coupe-bas |
| **EQ** | les 4 bandes d'égaliseur |
| **Comp** | compresseur |
| **Gate** | noise gate |

Dans « Kit complet… », les presets partent toujours en entier. Les garde-fous
sont les mêmes que ceux du CLI.

## Usage CLI

```bash
inspireair show src/inspireair/presets/batterie/grosse-caisse-micro-unique-standard.yaml
inspireair validate src/inspireair/presets/voix/lead-femme-sm58-standard.yaml
inspireair push src/inspireair/presets/batterie/caisse-claire-top-standard.yaml \
    --host 192.168.1.100 --channel 2 --blocks hpf,eq,comp,gate
inspireair grab --host 192.168.1.100 --channel 2 -o ma-balance.yaml \
    --instrument Batterie --element "Caisse claire" --style "Standard"
inspireair import scene.xchn -o scene-importee.yaml
inspireair undo --host 192.168.1.100 --channel 2
inspireair compare src/inspireair/presets/batterie/caisse-claire-top-standard.yaml \
    --host 192.168.1.100 --channel 2
inspireair kit mon-kit.yaml --host 192.168.1.100
```

- `push` : applique un preset sur un canal (ordre d'envoi garanti :
  Config → HPF → EQ → Comp → Gate, avec `--dry-run` pour prévisualiser).
  L'état courant du canal est sauvegardé avant chaque envoi (voir `undo`),
  sauf avec `--no-undo`.
- `grab` : la fonction « Aspirer la tranche » — lit les paramètres OSC du canal
  et les sauvegarde dans la bibliothèque, avec taxonomie en option
  (`--instrument`, `--element`, `--style`, `--variant`, `--tessiture`).
- `undo` : restaure l'état du canal d'avant le dernier push ; relancé, il
  remonte l'historique (20 retours par canal) jusqu'au réglage d'origine.
  Si la console a changé depuis l'envoi, il refuse et liste ce qui serait perdu ;
  `--force` restaure quand même.
- `compare` : explique les écarts entre un preset et l'état réel du canal,
  tolérance d'un demi-cran console (pas de différences fantômes).
- `kit` : applique un kit multi-canaux avec sauvegarde par canal. Un fichier
  de kit liste des entrées canal → preset (chemins relatifs au fichier) :

  ```yaml
  name: Mon kit
  entries:
    - channel: 1
      preset: chemin/vers/un-preset.yaml
    - channel: 2
      preset: chemin/vers/un-autre-preset.yaml
  ```

  Dans la GUI, le plus simple est la fenêtre **Kit complet…** (« Kit libre »).
- `desktop` : ajoute InspireAir au menu des applications (`--remove` pour le
  retirer) ; fait automatiquement par `install.sh`.
- `import` : convertit un fichier `.chn` / `.scn` de X-Air Edit en preset
  (formes strip agrégée et scène supportées, notation k « 4k52 » = 4520 Hz ;
  trim et fader jamais importés, ligne `/preamp` omise à l'export pour ne
  jamais exporter le gain d'entrée).

## Modèle de données

Chaque preset est un fichier JSON ou YAML lisible et versionnable :

```json
{
  "instrument": "Batterie",
  "element": "Caisse claire",
  "variant": "Top",
  "style": "Standard",
  "notes": "SM57 à 3 cm du bord, peau sablée.",
  "hpf": { "on": true, "freq": 100 },
  "gate": { "on": true, "thr": -28.0, "range": 18.0, "attack": 1, "hold": 15, "release": 120 },
  "eq": [
    { "band": 1, "type": "PEQ", "freq": 200, "gain": 3.5, "q": 2.0 }
  ],
  "comp": { "on": true, "thr": -16.0, "ratio": 4.0, "attack": 12, "release": 90, "mgain": 0.0 }
}
```

La taxonomie complète et les règles de modélisation (variantes, facettes) sont
décrites dans [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Le schéma de
validation se trouve dans
[src/inspireair/schema/inspireair-preset.schema.json](src/inspireair/schema/inspireair-preset.schema.json).

## Taxonomie

6 sections : **Batterie, Percussions, Guitares, Claviers, Cuivres & Vents, Voix**.
- Usage en arborescence (ex. Voix : Lead / Backing / Chœurs), **variantes**
  (kick micro unique / batte / résonance) et **tessiture** (Homme / Femme)
  en attributs, pas en branches de menu.
- L'envoi multi-canaux (kick in+out, paire d'OverHead, chœurs) est couvert par
  un unique mécanisme de paire/variante.

## Développement

```bash
pip install -e .[dev]
pytest
```

## État du projet

Noyau OSC certifié sur console (push et capture, format filaire 0..1
documenté dans [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)), modèle de
preset, import `.chn`, CLI complet (push avec undo, grab taxonomisé,
compare, kit multi-canaux) et interface graphique : catalogue, connexion,
Pousser, Annuler, Aspirer, Comparer et Kit complet. Envois vérifiés, essayés
sur une vraie XR18 le 15 décembre 2026 (preset et kit complet, aller et
retour). Fonctionnel avec les firmwares XR18 **1.19, 1.20, 1.22, 1.25 et
1.26**. La suite est dans la [feuille de route](docs/ROADMAP.md).

⚠️ Le protocole OSC X-Air est non officiel : les adresses et plages suivent le
format de référence XAirSetScene/XAirGetScene (P. Maillot / K. Mitchell) et
une scène `.scn` authentique — un contrôle grandeur nature contre votre
console reste recommandé (les presets d'exemple passent `--dry-run`).

## Écosystème

InspireAir remplace la page blanche, pas l'écoute — et pas les autres
outils non plus. Un projet complémentaire de la communauté : 

- [BandPilot](https://github.com/herve8940/BandPilot) — pilotage du déroulé de
  balance (balance guidée, retours par musicien partageables par QR, setlist,
  rack d'effets). Là où BandPilot **pilote** la balance, InspireAir fournit
  les **tranches de départ** documentées : le mix, lui, reste une affaire
  d'oreille humaine. Interopérabilité à tester une fois les standards
  certifiés (export `.chn` commun).

## Licence

- **Code** : [GNU GPL v3 ou ultérieure](LICENSE) (GPL-3.0-or-later) — voir aussi
  [NOTICE](NOTICE). Toute version modifiée et redistribuée doit rester libre.
- **Presets et kits** (`src/inspireair/presets/`, `src/inspireair/kits/`) :
  [CC BY 4.0](src/inspireair/presets/LICENSE.md) — libres de réutilisation et
  d'adaptation, y compris commerciale, à condition de citer InspireAir.
