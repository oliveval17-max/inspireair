# Plan correctif — 5ᵉ revue de Mistral (27 décembre 2026)

> Statut au 28 décembre 2026 : **H1 et H2 faits**, ainsi que le point 2.5 de la
> feuille de route (tests : `tests/test_annuler_fiable.py`, console émulée ; pas
> encore essayé sur la XR18). Restent H3, H4, H5 et le lexique.
>
> Statut d'origine : plan uniquement, aucun code. Chaque point a été revérifié par
> Claude sur `main` (commit 4769efc, v0.1.2). Décisions validées par le
> mainteneur le 27 décembre 2026.
> Méthode habituelle : un test qui **échoue** d'abord, puis la correction.

**Légende** — *Reproduit* : constaté en exécutant le code (console émulée
`tests/xr18_emulator.py` ou appel direct). *Lu* : constaté dans le code.
*À vérifier* : demande la vraie console. Rien ici n'a été essayé sur une XR18.

## Verdict de la revue

Note **8,5/10**, un bug confirmé, sept fragilités. Le bug est réel et un peu
plus grave qu'annoncé. État vérifié : 416 tests réussis (GUI comprise),
1 sauté (`lrelease` absent), ruff sans erreur.

## Décisions du mainteneur

| N° | Décision |
|---|---|
| D1 | Le garde-fou devient une **liste blanche** : seules les adresses réellement utilisées peuvent partir. |
| D2 | **Lexique** : exception acceptée au gel des fonctions, sous la forme d'un petit « ? » en mode Novice. |
| D3 | Ordre : lot H en tête du lot 2 de la feuille de route, avec le point 2.0 ; puis 2.1, 2.2 et 2.5 ; puis le lexique, **avant** les traductions. |

## Lot H — À corriger

### H1. Tranches nommées « ON », « Off », « Yes », « No » (prioritaire)
- *Reproduit.* `snapshot_to_preset_values` convertit ces textes en booléens,
  y compris le nom.
- **Annuler** : « ON » et « Yes » deviennent « True », « Off » et « No »
  deviennent « False ». La restauration est annoncée réussie et la sauvegarde
  est retirée : le vrai nom est perdu.
- **Aspirer** : « ON » et « Yes » deviennent « True » ; pour « Off » et « No »,
  le nom **et la couleur** disparaissent du preset.
- Correction : ne convertir que les interrupteurs (`on`, `hpon`).
- Tests : les quatre noms, à l'aspiration et après Pousser puis Annuler.

### H2. Sauvegarde incomplète acceptée
- *Reproduit* avec une réponse `/dyn` tronquée : ratio, attaque, maintien,
  relâche et genou remplacés par des valeurs par défaut à l'Annuler, annoncé
  réussi. Jamais observé sur une vraie console.
- Correction : si un nœud manque ou est incomplet, refuser la sauvegarde et ne
  rien envoyer (règle déjà en vigueur quand la sauvegarde échoue).
- Tests : nœud tronqué, nœud vide.

### H3. Garde-fou en liste blanche (D1)
- *Reproduit.* `forbidden_reason` laisse passer `/ch/01/gate/mode`,
  `/ch/01/gate/keysrc`, les nœuds `/gate` et `/dyn` entiers, mais aussi
  `/-snap/load` (rappel de scène), `/ch/01/grp/mute`, `/config/mute/1`.
  InspireAir ne les émet jamais : pas de danger aujourd'hui.
- Correction : n'autoriser, sous `/ch/01` à `/ch/16` et `/rtn/aux`, que les
  feuilles émises par `preset_to_osc` ; garder les messages de refus actuels.
- À prévoir : les types de gate et de compresseur (`mode`…) et l'EQ de la
  sortie générale pour « Ma salle » s'ajouteront explicitement à la liste.
- Tests : tout ce que les presets livrés envoient passe ; les adresses
  ci-dessus sont refusées.

### H4. Expéditeur des réponses UDP non vérifié
- *Reproduit* : une réponse venue d'une autre adresse est acceptée par
  `_query`. Risque faible sur un réseau de scène.
- Correction : ignorer un paquet dont l'adresse IP n'est pas celle de la
  console, et continuer d'attendre dans le délai prévu. Ne pas exiger le port
  sans essai (*à vérifier*).

### H5. `inspireair show` : phrase fausse
- *Reproduit* (non signalé par Mistral). Un preset qui ne change que la couleur
  est décrit par « Efface le nom de la tranche ».
- Correction dans `Preset.describe` : nom absent = ne rien dire du nom ; nom
  vide = « Efface le nom ». À traiter avec le point 2.7.

## À vérifier sur la XR18

- **Tolérance du dosage du compresseur (`dyn/mix`)** : absent de `WIRE_STEPS`,
  donc tolérance par défaut de 0,01. Si la console arrondit par crans plus
  larges, un dosage intermédiaire serait signalé « non confirmé » à tort.
  Mesurer le cran avant de compléter la table. Sans effet sur les presets
  livrés, tous à 100 %.

## Déjà dans la feuille de route, toujours présents

- **2.1** Import `.scn` : le bus 1 écrase le nom et la couleur du canal 1
  (*reproduit* de nouveau). La revue juge pourtant l'import sûr.
- **2.2** Schéma jamais appliqué au chargement (*lu*).
- **2.5** Maintien très court : 6 crans sur 101 mal restaurés, gate et
  compresseur (*reproduit* de nouveau).
- **3.1** Vraies versions publiées : couvre la remarque sur `curl | bash`.

## Pris acte, sans action

- **Bornage silencieux dans les codecs** : le modèle refuse déjà les valeurs
  hors plage avant l'envoi.
- **`keep_blocks(set())` garde tout** : mineur, déjà évité dans
  `preset_to_osc` et documenté.

## Lexique (D2)

- **Où** : un petit « ? » à côté de « Traitement de la tranche », mode Novice
  seulement. Pas de gros bouton.
- **Quoi** : une seule page, une dizaine de mots : HPF, EQ, gate, compresseur,
  seuil, ratio, attaque, relâche, plage, Q.
- **Ton** (brouillons) :
  - **Gate** : une porte automatique. Elle laisse passer le son quand on joue,
    et se referme pour atténuer les bruits entre les notes.
  - **Compresseur** : une main sur le fader. Elle baisse un peu quand c'est
    trop fort, pour un niveau plus régulier.
- Textes à relire par le mainteneur avant de coder ; ils passent par `tr()`.

## Ordre proposé

1. Point **2.0** (version visible) et **lot H**, H1 en premier.
2. Points **2.1**, **2.2** et **2.5**.
3. **Lexique**, puis les traductions.
