# Architecture InspireAir

## Vue d'ensemble

```
inspireair/
├── src/inspireair/        le noyau (libre de GUI)
│   ├── model.py           modèle de preset (dataclasses, validation, describe())
│   ├── schema/            schéma JSON (validation des fichiers de preset)
│   ├── taxonomy.py        sections / éléments / variantes / facettes, et leurs
│   │                      identifiants neutres (drums, snare-drum…) stockés dans les fichiers
│   ├── oscmap.py          preset -> adresses OSC X-Air (ordre : gate en dernier)
│   ├── codecs.py          grandeurs réelles <-> valeurs filaires 0..1
│   ├── client.py          client UDP (push, grab, ping /info)
│   ├── storage.py         lecture/écriture JSON+YAML, validation par schéma
│   ├── paths.py           dossiers utilisateur (Mes tranches, snapshots undo)
│   ├── snapshot.py        snapshot undo, restauration, comparaison
│   ├── explain.py         écarts preset/console en langage humain (Hz, dB, ms)
│   ├── kit.py             kits multi-canaux (canal -> preset)
│   ├── services.py        gestes métier communs CLI/GUI (pousser, annuler,
│   │                      comparer, aspirer, kit) avec leurs garde-fous
│   ├── version.py         version affichée : numéro + commit installé
│   ├── i18n.py            tr() : textes traduisibles, chargement de la langue
│   ├── translations/      fichiers de langue (inspireair_en.ts, _de.ts) + guide
│   ├── xae_import.py      import/export .chn/.scn X-Air Edit
│   ├── cli.py             interface en ligne de commande
│   │                      (show / validate / push / grab / import / export /
│   │                       undo / compare / kit)
│   ├── gui/               interface PySide6
│   │   ├── app.py         point d'entrée (inspireair-gui)
│   │   ├── window.py      fenêtre : panneau latéral, fil d'Ariane, barre d'état
│   │   ├── actions.py     canal cible, Pousser / Annuler, cases de blocs (Pro)
│   │   ├── console.py     contrôleur console : réseau en arrière-plan, via services
│   │   ├── connect_dialog.py  recherche de la console / saisie de l'IP
│   │   ├── grab_dialog.py rangement d'une tranche aspirée (Mes tranches)
│   │   ├── kit_dialog.py  kit complet : élément → canal, association par les noms
│   │   ├── views/         une vue par fichier : home, section, detail
│   │   ├── widgets.py     courbes, cartes de preset, gros boutons
│   │   ├── theme.py       palette de l'icône + feuille de style
│   │   └── library.py     logique pure, sans Qt (testable partout)
│   ├── presets/           la bibliothèque, en YAML lisible et versionnable
│   │                      (embarquée dans le paquet : dispo après pip install)
│   ├── kits/              exemples de kits multi-canaux
│   └── assets/branding/   icônes officielles (GUI, filigrane)
├── scripts/traductions.sh  met à jour les fichiers de langue (pyside6-lupdate)
├── docs/                  cette documentation
└── tests/               dont xr18_emulator.py : XR18 émulée en vrai OSC/UDP
```

### Couche services

`services.py` porte chaque geste métier une seule fois : ping de la console,
sauvegarde undo (rien n'est envoyé si elle échoue), contrôle du garde-fou,
envoi. Le CLI ne fait qu'appeler ces fonctions et afficher le résultat ; la
GUI fera de même pour ses boutons Pousser / Annuler / Comparer. Un kit est
appliqué en deux temps — toutes les sauvegardes, puis tous les envois — et
refuse un canal visé deux fois.

La GUI (PySide6, LGPL — décision actée, voir `gui/__init__.py`) s'appuie
uniquement sur le noyau : c'est le même objet `Preset` que lit le CLI et que
poussera le client OSC. La logique pure (scan de bibliothèque, courbes,
formatage) vit dans `gui/library.py`, sans dépendance Qt, testable partout.

## Règles d'architecture arrêtées en conception

### Blocs de preset et filtrage

`BLOCKS = config, hpf, eq, comp, gate` — chaque bloc est optionnel dans le
fichier ; sa présence = sa candidature à l'envoi. `Preset.keep_blocks()`
réalise le filtrage par cases-à-cocher de l'interface.

### Ordre d'envoi (sécurité live)

`PUSH_ORDER = config, hpf, eq, comp, gate` : le gate est **toujours** envoyé
en dernier ; un preset appliqué sur une tranche vocalise ne coupe pas la voix
avant que le reste soit en place. Dans un bloc, l'interrupteur part en dernier
quand on allume, en premier quand on coupe : un bloc ne travaille jamais avec
les anciens seuils. Le gain de compensation du compresseur (`mgain`) est à 0 dB
dans tous les presets livrés ; la valeur conseillée est dans la note.

### Envoi vérifié

UDP n'a pas d'accusé de réception. `services.send_verified` relit les nœuds
touchés après chaque envoi, renvoie deux fois au plus les seuls réglages
manquants, et rapporte ce qui manque encore. Chaque lecture est tentée trois
fois (`client.QUERY_ATTEMPTS`). Une sauvegarde rejouée n'est retirée qu'une fois
tout confirmé ; si la console refuse deux fois de suite les mêmes réglages, elle
est retirée avec un avertissement, pour ne pas bloquer les retours plus anciens.

Une sauvegarde doit être **complète** : si un nœud manque ou s'arrête avant le
dernier champ rejoué par Annuler (`oscmap.incomplete_nodes`), elle est refusée et
rien n'est envoyé.

### Presets livrés complets

Un preset n'envoie que ce qu'il contient. Les presets **livrés** portent donc
tous leurs 4 bandes d'EQ et leurs 5 blocs (le clavier, prévu pour le retour aux :
nom/couleur et EQ) ; rien ne reste de l'ancienne tranche. `eq_on: false` garde
l'EQ coupé d'une tranche aspirée ; absent, l'EQ est allumé.

### Cartographie OSC vérifiée contre la scène de référence

Tirée des outils XAirGetScene/XAirSetScene (P. Maillot / K. Mitchell) et de
la scène `.scn` d'exemple authentique :

| Bloc | Nœud X-Air | Détails |
|---|---|---|
| Config | `{p}/config` | `{name, color, insrc, rtnsrc}` — pas d'icône en OSC ; insrc/rtnsrc jamais touchés |
| Preamp | `{p}/preamp` | `{trim, rtnsw, invert, hpon, hpf}` — le HPF vit ICI (hpon/hpf), pas sous `/hpf/` |
| Gate | `{p}/gate` | `{on, mode, thr, range, attack, hold, release, keysrc}` + sous-nœud `gate/filter` |
| Comp | `{p}/dyn` | `{on, mode, det, env, thr, ratio, knee, mgain, attack, hold, release, mix, keysrc, auto}` — ratio à crans fixes |
| EQ | `{p}/eq` + `eq/1..4` | bande = `{type, f, g, q}` ; types `LCut/LShv/PEQ/VEQ/HShv/HCut` |
| Headamp | `/headamp/NN` | nœud séparé = gain d'entrée — jamais touché |

(`{p}` = `/ch/NN` ou `/rtn/aux`.)

**Retour aux (canaux 17-18, `/rtn/aux`)** : entrée stéréo G/D (typiquement
un clavier), **sans HPF, ni gate, ni compresseur** (confirmé sur XR18 :
l'onglet Input d'X-Air Edit n'y montre que source, Gain et USB Trim). Ces blocs sont
ignorés au push (signalés à l'utilisateur) et jamais interrogés à la capture
— sinon la console ne répond pas et la sauvegarde undo échoue
(`oscmap.unsupported_blocks`).

### Adresses interdites

Aucune adresse `/headamp`, `…/preamp/trim` (gain préampli), `…/mix/*`
(fader, mute) ni `…/config/insrc|rtnsrc` (source d'entrée), ni rien d'autre
que `hpon` / `hpf` sous `…/preamp` (liste blanche : couvre le gain du retour aux) n'est jamais émise
par `XAirClient.push` : `client.forbidden_reason()` analyse chaque adresse
segment par segment, quel que soit le préfixe de canal (`/ch/NN`,
`/rtn/aux`), refuse aussi les écritures de nœud entier (`…/preamp`,
`…/config`) et contrôle toute la liste avant le premier envoi. Seul
`…/dyn/mix` (dosage du compresseur) est autorisé. Couvert par
`tests/test_client.py`, qui vérifie aussi toute la bibliothèque livrée. La capture ignore symétriquement le champ `trim`
du nœud preamp : c'est la garantie anti-larsen et anti-saut de niveau.

### Cas multi-canaux (variantes et paires)

Grosse caisse in/out, OverHead stéréo et chœurs multi-micros sont traités par
un **unique mécanisme de variante** : un attribut `variant` dans le preset,
et un éventuel drapeau « paire » qui ordonne l'application sur plusieurs
canaux canoniques (in → canal A, out → canal B). Pas de cas spécial dans le
moteur : la GUI parcourt la même structure.

### Quantisation console

La XR18 arrondit fréquences, Q et temps à sa grille interne : tout
comparateur (undo / comparer) doit tolérer des petits écarts (epsilon),
sinon des différences fantômes apparaissent après capture.

### Format filaire normalisé (certifié)

Sur OSC, la console transmet des valeurs normalisées 0..1 quantifiées.
Formules certifiées depuis Xscene2X.c (P. Maillot) et un dump réel
(XR18 fw 1.19), implémentées dans `codecs.py` :

| Paramètre | Formule (filaire -> réel) | Crans |
| --- | --- | --- |
| `preamp/hpf` | f = 20·e^(2.9957·x) (20–400 Hz) | 100 |
| `gate/thr` | −80 + 80·x dB (pas 0,5) | 160 |
| `gate/range` | 3 + 57·x dB (pas 1) | 57 |
| `gate, dyn/attack` | 120·x ms (pas 1) | 120 |
| `gate, dyn/hold` | 0,02·e^(11.5129·x) ms (0,02–2000) | 100 |
| `gate, dyn/release` | 5·e^(6.6846·x) ms (5–4000) | 100 |
| `dyn/thr` | −60 + 60·x dB (pas 0,5) | 120 |
| `dyn/ratio` | index **0-based** dans la liste des crans | 12 |
| `dyn/knee` | 5·x (pas 1) | 5 |
| `dyn/mgain` | 24·x dB (pas 0,5) | 48 |
| `dyn/mix` | 100·x % (`Xp_percent`) | — |
| `eq/f` | f = 20·1000^x Hz (20–20000, `Xp_frequency`) | 200 |
| `eq/g` | −15 + 30·x dB (pas 0,25) | 120 |
| `eq/q` | Q = 10·e^(−3.5066·x) (0,3–10) | 71 |
| `eq/N/type` | index 0-based dans LCut/LShv/PEQ/VEQ/HShv/HCut | 6 |

Au push, `codecs.encode_value` quantifie au cran le plus proche (même
comportement que la console) ; au grab, `decode_value` restitue la grandeur
réelle. La liste des ratios est 0-based (wire 7 = 5.0), confirmé par
`Xp_list` dans Xscene2X.c.

### Annuler / Comparer / Kit complet

- Chaque `push` (et chaque canal d'un `kit`) capture d'abord l'état courant
  du canal et l'écrit dans `~/.local/share/inspireair/snapshots/undo-chNN-0001.yaml`, `-0002`…
  (historique de 20 par canal ; Annuler rejoue la plus récente puis la retire)
  (module `paths.py` ; l'ancien `~/.inspireair/snapshots/` est relu en secours)
  (`--no-undo` pour désactiver, déconseillé en live). `undo` rejoue ce
  snapshot via le même chemin de push (mêmes garde-fous).
- Avant d'annuler, `services.check_undo` relit la console. Le snapshot contient
  l'état d'avant (`values`) et ce qui a été envoyé (`sent`) : une valeur qui n'est
  ni l'une ni l'autre a été réglée depuis, et serait perdue
  (`snapshot.changes_since`). La GUI le signale même en mode Pro ; le CLI refuse
  sans `--force`. Un snapshot sans `sent` (avant janvier 2027) est dit
  invérifiable.
- `compare` compare ce que le preset enverrait à l'état capturé, **en
  valeurs filaires avec une tolérance d'un demi-cran** (`codecs.wire_epsilon`,
  base `WIRE_STEPS`) : en dessous, c'est de la quantisation console, pas un
  écart réel — pas de différences fantômes.
- `kit` : fichier YAML `kits/*.yaml` à clée `entries` (liste canal → preset,
  chemins relatifs au kit) ; undo par canal avant chaque push.

## Facettes vs arborescence

- **Arborescence** (sections et éléments) : ce que l'utilisateur parcourt.
- **Facettes** (variant, tessiture, style) : des filtres appliqués sur les
  presets ; stockés comme attributs, ajoutables sans toucher à la navigation.

## Limitations connues du squelette

- L'import gère les trois formes vérifiées (strip agrégé sans préfixe de
  canal, scène agrégée /ch/NN, feuille une-valeur-par-ligne) et la notation
  k des fréquences (« 4k52 » = 4520 Hz). À l'export `.chn`, la ligne
  /preamp (HPF + trim) est omise pour ne jamais exporter le gain d'entrée.
- Les side-chains (/gate/filter, /dyn/filter) ne sont ni importés ni
  exportés (hors modèle de preset, v1).
- Protocole non officiel (cartographie communautaire de référence) : à
  réessayer à chaque nouveau firmware. **Firmwares XR18 essayés par le
  mainteneur le 15 décembre 2026, InspireAir fonctionnel : 1.19, 1.20, 1.22,
  1.25 et 1.26** (X-Air Edit mis à jour de 1.5 à 1.8.1 à cette occasion).
- Le mode « Kit complet » existe en CLI (`inspireair kit`, undo par canal) et
  dans la GUI (« Kit complet… », avec « Annuler le kit » en un geste).
