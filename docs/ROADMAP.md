# Feuille de route InspireAir

Ce document consigne les orientations longues et les idées validées, pour ne rien
perdre et garder le cœur du projet focalisé. L'ordre des priorités est discuté
avec l'utilisateur ; rien ici n'engage de date.

---

## Reprise — état au 1er janvier 2027

> **Commencer ici.** Règles et commandes : `CLAUDE.md`, à la racine. Détail de
> chaque point : plan d'action ci-dessous. À mettre à jour à chaque PR.

**Fait** : lot 1 (validé sur XR18) ; version visible (2.0, PR n° 57) ; « Annuler
fiable » (H1, H2 et 2.5, PR n° 58), essayée sur la XR18 le 1er janvier 2027
(firmware 1.26) puis fusionnée : canal ordinaire, canal nommé « ON » puis
« Off », kit de 9 canaux. Le refus d'une sauvegarde incomplète (H2) n'est vérifié
que sur la console émulée : la vraie a toujours tout rendu.

**En attente** : point **2.13**, « Annuler montre la date et vérifie la console »,
à essayer sur la XR18 **avant** de fusionner :

1. pousser puis annuler, canal seul puis kit : l'heure s'affiche, aucun « ⚠ » ;
2. pousser, retoucher un réglage dans X-Air Edit, annuler : « La console a
   changé depuis cet envoi » doit nommer ce réglage ; répondre « Non » ;
3. « Annuler le kit » sur un kit ancien : la date et un « ⚠ » s'affichent ;
   répondre « Non » ;
4. refaire le 1 en mode Pro : aucune confirmation.

**Ordre recommandé ensuite**, une PR par ligne :

| | Contenu |
|---|---|
| 1 | **H3** (garde-fou en liste blanche) et **H4** (origine des réponses). Y ajouter : « Aspirer » refuse aussi une réponse incomplète, avec `incomplete_nodes` de la PR n° 58. |
| 2 | **2.2** et le défaut `on:` des YAML écrits à la main, **en même temps** ; avec **H5** et **2.7** (`show`). |
| 3 | **2.1** : import `.scn`. Bloqué tant qu'il manque une vraie scène. |
| 4 | **2.14** (« Supprimer » dans « Mes tranches »), **2.3, 2.4, 2.6** et **2.8 à 2.12**. |
| 5 | **3.1, 3.2** et l'installation bloquée par un dépôt tiers, puis essai complet sur la XR18 et **publication de la 0.1.3**. |

Puis, dans l'ordre : kit « Mes tranches » (2.0 bis) ; types et filtres de gate et
de compresseur ; lexique ; traductions ; nouveaux presets (0.2.0) ; « Ma salle »,
stade 1.

**Attendu du mainteneur** :

- [ ] l'essai du point 2.13 sur la XR18 ;
- [ ] la scène `.scn` du 24 décembre, à anonymiser (pour 2.1) ;
- [ ] le cran réel de `dyn/mix` sur la XR18 (revue n° 5, « À vérifier ») ;
- [ ] l'écoute de la basse, des voix, des guitares et du clavier ;
- [ ] les 5 questions de `conception-ma-salle-questionnaire.md` ;
- [ ] la relecture des textes du lexique avant de les coder.

---

## Plan d'action — analyse complète du 15 décembre 2026

> **Détail des points**, pour l'ordre voir « Reprise » ci-dessus. Cette section remplace les « Priorités » de novembre,
> gardées plus bas comme historique. Analyse faite par Claude sur `main`
> (commit 518ea0b), sans s'appuyer sur les revues précédentes. État
> des lieux ci-dessous : avant les corrections ; les cases cochées sont faites.

### État des lieux

- **Socle sain** : 357 tests réussis, 1 sauté ; lint sans erreur ; 90 % du code
  couvert par les tests. Gain d'entrée, faders et source ne sont jamais émis :
  le garde-fou contrôle toute la liste avant le premier envoi.
- **Bibliothèque** : 19 tranches « Standard » et la Tranche neutre, 2 kits.
  Seule la voix homme e835 est notée « vérifiée à l'oreille ». La section
  Cuivres & Vents est vide.
- **Les défauts trouvés ne sont pas dans le garde-fou**, mais autour : réglages
  qui restent de l'ancienne tranche, envois jamais vérifiés, import de scène.

**Légende** — *Reproduit* : constaté en exécutant le code (console émulée
`tests/xr18_emulator.py` ou fausse console). *Lu* : constaté dans le code, non
rejoué. *À vérifier* : demande la vraie console.

**Méthode** (inchangée) : un test qui échoue d'abord, puis la correction, puis
la suite complète. Une PR par lot. Le gel des fonctions reste en vigueur : les
lots 1 à 3 corrigent, ils n'ajoutent aucun bouton.

### Lot 1 — Avant la prochaine balance (ce qui s'entend, ou perd un réglage)

> **Fait le 15 décembre 2026** (tests : `tests/test_lot1.py`), fusionné
> (PR n° 48) et **validé le soir même par le mainteneur sur sa XR18** : preset
> et kit complet poussés puis annulés, sans message « Envoi à vérifier » ; le
> coupe-haut d'une guitare ne reste plus sous une voix. Essayé ensuite sur les
> firmwares 1.19, 1.20, 1.22, 1.25 et 1.26 : fonctionnel sur tous. Les descriptions
> ci-dessous sont celles des défauts **avant** correction.

- [x] **1.1 Les anciens réglages restent sous le nouveau preset.** *Reproduit.*
  Un preset n'envoie que ce qu'il contient ; le reste garde la valeur
  précédente, et « Comparer » répond quand même « identique ».
  - Voix poussée après une guitare : le coupe-haut de la bande 4 (6,9 kHz)
    **reste actif sur la voix**.
  - e945 après SM58 : l'étagère +1,5 dB à 10 kHz, que l'e945 devait retirer,
    reste.
  - Overhead poussé sur un ancien tom : **son gate reste actif, avec une plage
    de 50 dB**, alors que la note dit « PAS DE GATE ici ».
  - Concernés : les 6 voix (bande 4, et bande 3 pour l'e945) et l'overhead
    (pas de bloc gate).
  - Correction : compléter ces 7 fichiers (bandes manquantes en PEQ 0 dB, gate
    `on: false`). Test : toute tranche livrée porte ses 4 bandes et ses
    5 blocs, sauf le clavier (retour aux : nom/couleur et EQ seulement).
    Les fichiers personnels et importés gardent la règle « absent = pas touché ».
- [x] **1.2 Aspirer une tranche dont l'EQ est coupé le rallume.** *Reproduit.*
  L'état ON/OFF de l'EQ n'est gardé que pour « Annuler ». Le preset aspiré
  renvoie toujours `eq/on = 1` : une courbe volontairement coupée
  redevient audible. Même défaut à l'import d'un `.chn` avec `/eq OFF`.
  Correction : ajouter l'état de l'EQ au modèle et au schéma (absent = ON, donc
  anciens fichiers inchangés), puis à l'aspiration, l'import, l'export, l'envoi
  et la comparaison.
- [x] **1.3 Un envoi perdu est annoncé réussi ; un Annuler perdu efface la
  sauvegarde.** *Reproduit.* UDP n'a pas d'accusé de réception : le nombre
  affiché est celui des messages **émis**. Après un Annuler que la console n'a
  pas reçu, le logiciel annonce la restauration et supprime la sauvegarde.
  Correction : relire la tranche après chaque envoi (la comparaison existe
  déjà), renvoyer une fois les seuls réglages manquants, sinon le dire
  clairement ; ne retirer la sauvegarde qu'après relecture conforme.
  *La revue n° 4 avait classé ce point « sans action » : à rouvrir, car la
  perte de la sauvegarde n'avait pas été vue.*
- [x] **1.4 Une seule réponse perdue fait échouer toute une sauvegarde.**
  *Reproduit.* Chaque lecture est tentée une fois. Un kit complet de 17 tranches fait
  151 lectures et 567 envois : à titre indicatif, avec 0,1 % de paquets perdus,
  environ une tentative sur quatre échouerait avant même l'envoi.
  Correction : 2 ou 3 essais par lecture, avec un délai plus court.
- [x] **1.5 Un kit interrompu laisse l'historique faux.** *Reproduit.*
  - Échec pendant les **sauvegardes** : celles déjà prises restent empilées,
    Annuler compte des retours fantômes, et le kit **précédent** n'est plus
    annulable.
  - Coupure réseau pendant les **envois** (essai : 2 canaux modifiés sur 9) :
    le kit n'est pas enregistré, donc « Annuler le kit » ne le propose pas.
  - Correction : retirer les sauvegardes d'un kit qui n'a rien envoyé ;
    enregistrer un kit partiel et proposer de le restaurer.
- [x] **1.6 La bibliothèque monte le niveau par le compresseur.** *Reproduit.*
  Le README promet « pas de saut de niveau » et dit que le gain de compensation
  (`mgain`) a sa propre case : **cette case n'existe pas**. Or les presets
  livrés envoient jusqu'à +6 dB (grosse caisse +6, toms et rototoms +5, caisse
  claire et overheads +3, voix et basse +2).
  **Décision du mainteneur (15 décembre 2026) : 0 dB envoyé, valeur conseillée
  dans la note.** Même règle que les envois d'effets : conseillé, jamais poussé.
  - Écrire `mgain: 0.0` dans tous les presets livrés qui ont un bloc
    compresseur, **y compris ceux où il est coupé** : absent, le modèle met
    +3 dB, et l'ancienne valeur ne serait pas remise à zéro.
  - Note de chaque preset concerné : pourquoi la tranche peut sembler moins
    forte, valeur conseillée (les valeurs actuelles), monter doucement à
    l'oreille, redescendre si ça siffle. Valeurs à affiner en séance d'écoute.
  - README : retirer la case qui n'existe pas, décrire cette règle.
  - Test : aucun preset livré n'envoie de compensation au-dessus de 0 dB.
  - Inchangés : « Mes tranches », Aspirer et Annuler gardent la valeur réelle.
- [x] **1.7 Ordre d'envoi dans un bloc.** *Lu.* `gate/on` et `dyn/on` partent
  **avant** leurs seuils : pendant environ 0,1 s, le gate travaille avec
  l'ancien seuil. Correction : ON en dernier quand on active, OFF en premier
  quand on coupe. Effet audible *à vérifier* sur la XR18.

### Lot 2 — Robustesse

- [x] **2.0 Savoir quelle version est installée — à faire EN PREMIER** (décision
  du mainteneur, 15 décembre 2026). Le numéro reste 0.1.2 à chaque mise à jour :
  impossible de voir si l'installation a pris la nouvelle version. Afficher en
  bas de la fenêtre et dans `inspireair --version` une version qui change à
  chaque mise à jour. Les tags et le `CHANGELOG.md` restent au point 3.1.
  **Fait le 28 décembre 2026** : « 0.1.2 (878beb7) », le code étant le commit
  installé. `install.sh` l'affiche et rappelle de fermer InspireAir.
- [ ] **Lot H — 5ᵉ revue de Mistral** (décisions du 27 décembre 2026) : cinq
  corrections, dont **H1 en priorité** (une tranche nommée « ON » ou « Off »
  perd son nom à l'Annuler). Détail et avancement dans
  `plan-correctif-revue-mistral-5.md`.
- [ ] **2.0 bis Kit « Mes tranches » — après les corrections du lot 2** (décision
  du mainteneur, 25 décembre 2026 ; reporté après les corrections le 28, car il
  s'appuie sur Aspirer et Annuler). Troisième choix dans « Kit complet », à côté du
  « Kit libre » et du « Kit batterie Standard 9 micros » : renvoyer en une fois
  ses propres tranches aspirées.
  - Éléments proposés : **Mes tranches de la section ouverte seulement** (pas de
    mélange avec la bibliothèque).
  - Placement **automatique d'après les noms des tranches** de la console, comme
    le kit 9 micros, avec correction possible à la main.
  - Mêmes garanties que les autres kits : sauvegarde avant envoi, relecture,
    « Annuler le kit ».
  - Si « Mes tranches » est vide pour cette section, ne pas proposer ce choix.
- [ ] **2.1 L'import d'une scène `.scn` est faux.** *Reproduit* sur une scène
  écrite selon le format décrit dans le code, **à confirmer sur une vraie
  scène**.
  - Les 4 bandes d'EQ (`/ch/01/eq/1 …`) sont perdues sans message.
  - Les lignes des **bus** écrasent celles du canal demandé : nom, couleur et
    compresseur du bus 1 dans le preset du canal 1.
  - Le retour aux (`/rtn/aux/…`) n'est jamais lu.
  - L'import `.chn` simple n'est pas concerné. Ajouter une vraie scène,
    anonymisée, aux fichiers de test.
- [ ] **2.2 Le schéma n'est jamais appliqué au chargement.** *Reproduit.*
  `load_preset` calcule les erreurs puis les jette ; `show --lax` ne change
  donc rien. Une faute de frappe (`treshold: -50`) charge le seuil par défaut
  (−28 dB) en silence, et `on: "off"` est lu comme **ON**.
  Correction : refuser avec un message clair. Attention : dans « Mes tranches »,
  un fichier refusé n'est signalé que dans le terminal ; l'afficher dans la
  fenêtre, sinon une tranche personnelle semblerait disparaître.
  - **À corriger en même temps** (*reproduit*, 28 décembre 2026) : dans un YAML
    écrit à la main, `on: false` sans guillemets est lu comme **allumé** (gate,
    compresseur, HPF). YAML prend la clé `on` pour un booléen, et la ligne est
    ignorée. Presets livrés et tranches aspirées non concernés (`'on'` entre
    guillemets). Sans cela, le schéma refuserait ces fichiers avec un message
    incompréhensible.
- [ ] **2.3 « Mes tranches » : homme et femme visent le même fichier.**
  *Reproduit.* La tessiture manque dans le nom ; InspireAir propose alors de
  remplacer l'une par l'autre.
- [ ] **2.4 Sauvegarde d'annulation abîmée = Annuler bloqué sur ce canal.**
  *Reproduit* pour le refus. Écrire d'abord dans un fichier temporaire puis
  renommer ; mettre de côté une sauvegarde illisible et passer à la précédente.
- [x] **2.5 Maintien (hold) très court mal restauré.** *Reproduit.* L'arrondi à
  2 décimales décale 6 crans sur 101, entre 0,02 et 0,06 ms (gate et
  compresseur). Sans doute inaudible, mais Annuler promet « comme avant ».
  **Fait le 28 décembre 2026**, avec H1 et H2 de la 5ᵉ revue de Mistral.
- [ ] **2.6 Changer de mode depuis l'Accueil rouvre le dernier preset.**
  *Reproduit.* `_go_home` n'oublie pas la vue précédente.
- [ ] **2.7 `inspireair show` décrit un compresseur ou un HPF coupé comme
  actif.** *Reproduit* (guitares, Tranche neutre).
- [ ] **2.8 CLI : 17 et 18 ont deux historiques** pour une seule tranche (le
  retour aux). *Reproduit.* Ramener 18 à 17.
- [ ] **2.9 Un nom de tranche illisible interrompt la lecture de tous les
  noms.** *Reproduit* avec un nom accentué hors UTF-8. Ignorer ce seul nom.
  Comportement de la vraie console avec les accents *à vérifier*.
- [ ] **2.10 Voyant vert périmé.** *Lu.* Aucune surveillance : il reste vert si
  la console s'éteint, jusqu'au geste suivant. Un `/info` discret toutes les
  10 s environ, jamais pendant un envoi.
- [ ] **2.11 Fermer la fenêtre pendant un envoi.** *Lu.* Rien ne l'empêche : un
  kit peut partir sans entrer dans l'historique. Attendre la fin ou prévenir.
- [ ] **2.12 Affichage à 1091 × 720.** *Reproduit.* Le panneau latéral ne montre
  que 4 entrées sur 8, il faut défiler ; l'étiquette « +15 dB » est rognée.

- [ ] **2.13 Annuler pouvait effacer un travail récent sans prévenir.** *Vu sur la
  XR18* le 1er janvier 2027, *reproduit* sur la console émulée. L'historique garde
  20 envois, sans limite de temps et même après fermeture : un second « Annuler le
  kit » a rejoué un vieux kit et vidé les 16 canaux. « Annuler » sur un seul
  canal avait le même défaut. **Corrigé, à essayer sur la XR18 :**
  - la confirmation donne la date et l'heure de l'envoi ; au-delà de 12 heures,
    elle le dit ancien ;
  - la console est relue avant d'annuler ; un réglage fait depuis l'envoi est
    signalé, **même en mode Pro**, avant d'être écrasé ;
  - les sauvegardes d'avant cette correction ne permettent pas cette
    vérification : InspireAir le dit ;
  - en ligne de commande, `undo` refuse dans ces deux cas, sauf avec `--force`.
- [ ] **2.14 Supprimer une tranche de « Mes tranches »** (accepté par le
  mainteneur, 1er janvier 2027, malgré le gel des fonctions). Aujourd'hui il faut
  effacer le fichier à la main. Bouton sur la page d'une tranche personnelle
  seulement, confirmation qui la nomme, envoi à la corbeille, rien n'est envoyé à
  la console. Avant le kit « Mes tranches » (2.0 bis).

### Carnet des essais (15 et 19 décembre 2026) — à repenser plus tard

Ce que les essais sur la vraie console ont appris, et où c'est traité.

- [x] **Version invisible** : impossible de savoir si une mise à jour est passée
  → point **2.0**.
- [x] **InspireAir ouvert pendant une mise à jour** : l'ancienne version reste
  affichée jusqu'à sa fermeture. `install.sh` le rappelle à la fin
  → fait avec 2.0.
- [ ] **Sens « PC -> Mixer » de X-Air Edit** (fenêtre Setup) : vu sélectionné le
  19 décembre. « Synchronize » pourrait écraser la console, presets
  InspireAir compris → une mise en garde dans la FAQ (3.4).
- [ ] **Ordre des tranches** : sur la XR18 du mainteneur, le canal 1 était un
  overhead le 19 décembre, alors que les kits livrés y mettent la basse ou la
  grosse caisse. Au studio, le 24 décembre, le kit a été placé sur les bonnes
  tranches (3 à 11, rototoms sur 2). À revoir avec un autre plan de scène.
- [x] **Charley** : plage de 45 dB confirmée à l'oreille le 24 décembre ; la
  note qui la disait « modérée » est réécrite.
- [ ] **Plantage de X-Air Edit** : signalé à Behringer, en attente (voir
  « Enquête classée »). Facultatif : l'essai sans `gdb` avec les adresses fixes
  (`setarch -R`) n'a pas été fait ; il dirait si un contournement existe.
- [ ] **Installation bloquée par un dépôt tiers** (24 décembre, PC du studio) :
  la clé du dépôt apt de Spotify avait expiré, `apt-get update` a échoué et
  `install.sh` s'est arrêté avant d'installer `libxcb-cursor0`. Contourné en
  installant ce paquet à la main. Correction : tenter `apt-get install`
  d'abord, ne faire `update` qu'en cas d'échec, et ne pas s'arrêter sur
  l'erreur d'un dépôt étranger → avec 3.2.
- [ ] **Larsen sur OH G** (24 décembre) : le micro d'overhead gauche accrochait
  dès un gain modeste, fader haut. Gains baissés (+10,5 / +12,5 dB), conseil
  ajouté dans la note du preset. Placement des overheads et des enceintes du
  studio à revoir.
- [ ] **Vérifier une scène après la séance** : comparer la scène finale aux
  valeurs annoncées a révélé trois erreurs de manipulation (preset absent, EQ
  coupée). Idée pour plus tard : un « Comparer » de tout le kit en un geste.
- [x] **Blocs du mode Pro** peu visibles et oubliés : boutons azur ou gris, et
  explication dans le README (PR n° 52).

### Lot 3 — Diffusion et documentation

- [ ] **3.1 Publier de vraies versions.** Aucun tag ni release ; `install.sh`
  installe `main`. Chaque fusion arrive donc aussitôt chez les utilisateurs,
  toujours sous le numéro 0.1.2. Faire : `CHANGELOG.md`, tag, release, et
  `install.sh` sur la dernière version publiée.
- [ ] **3.2 `install.sh` ne vérifie pas `git`**, indispensable à
  `pipx install git+…`. L'ajouter aux prérequis, ou installer une archive de
  release (règle aussi 3.1).
- [ ] **3.3 Téléchargement allégé.** Le code n'utilise que QtCore, QtGui et
  QtWidgets : `PySide6-Essentials` suffit et évite environ 57 Mo. Vérifier que
  les outils de traduction de la CI suivent.
- [ ] **3.4 README et ARCHITECTURE à jour.**
  - Phrases périmées ou fausses (GUI « planifiée », devise inversée) :
    corrigées le 15 décembre 2026.
  - Reste à ajouter des captures d'écran et une FAQ (objection « à quoi bon ? »,
    Mixing Station, X32), déjà rédigée dans cette feuille de route.
- [x] **3.5 Notes de la batterie réécrites** le 25 décembre 2026, après la
  séance d'écoute : placement des micros gardé, réglages actuels décrits,
  anciennes valeurs retirées.
- [x] **3.12 Kit « Studio MVM » retiré de la distribution** le 25 décembre
  2026 : propre au câblage d'un studio, il n'a pas sa place dans les kits
  livrés. Il reste pour les tests seulement (`tests/data/`).
- [ ] **3.6 Support prévu, jamais fait** : fenêtre « À propos » avec la
  checklist, adresse mail, modèles d'issue GitHub, `CONTRIBUTING.md`.
- [x] **3.7 Confidentialité.** Pseudonyme d'un membre remplacé par un rôle le
  15 décembre 2026 (il reste dans l'historique Git).
- [x] **3.8 Erreur sur la X32** (nombre de bandes d'EQ par canal) : corrigée le
  15 décembre 2026 dans la section Compatibilité.
- [ ] **3.9 Modèles annoncés.** README corrigé le 15 décembre 2026 (XR18 essayée,
  autres à confirmer). Reste à trouver des testeurs, et à adapter le sélecteur :
  il propose toujours 16 canaux + aux, même sur XR16 et XR12.
- [ ] **3.10 CI** : ajouter Python 3.13 (la suite y passe déjà). Renforcer les
  tests de la CLI (60 % couverts).
- [ ] **3.11 Export `.chn`** : seul BandPilot l'a confirmé. *À vérifier* dans
  X-Air Edit. L'option `--channel`, obligatoire, n'a aucun effet : la retirer
  ou la rendre facultative.

### Poursuite du projet

1. **Version 0.1.3** = lots 1 et 2, avec 3.1 et 3.2. Essai sur la XR18 avant de
   publier : les points *à vérifier*, plus un kit complet envoyé, relu, annulé.
2. **Séance d'écoute.** **Batterie et percussions : faite le 24 décembre 2026**
   (reportée du 22 : batterie réaccordée ce jour-là). 9 presets validés, dont
   4 avec des seuils retouchés, aucune EQ corrigée ; résultats dans
   `seance-batterie-2026-12-24.md`, reportés dans les presets. Restent la
   basse, les voix, les guitares et le clavier. Tranche par tranche : partir du Standard, corriger à
   l'oreille, Aspirer, Comparer, reporter les écarts dans le preset et sa note.
   Ordre conseillé : grosse caisse, caisse claire, overheads, toms, charley,
   basse, voix, guitares, clavier, rototoms (les plus fragiles).
   Marquer ensuite chaque preset « calculé » ou « validé à l'oreille » + date.
   Fait pour la batterie, **dans le texte des notes seulement** : un champ dédié,
   affiché dans la fenêtre, reste à ajouter au modèle.
3. **Version 0.2.0 — la bibliothèque.**
   - Demandes de la communauté, brouillons prêts dans
     `recherche-presets-standards.md` : guitare acoustique piézo et saxophone.
     Trompette : toujours en attente d'un trompettiste. La voix femme e835 a
     aussi son brouillon, pour compléter SM58 et e945.
   - Reste à rechercher : guitare électrique au micro (demandée au SM58).
   - Puis les variantes : fûts (13", 18", 20", 24"…), grosse caisse
     Batte / Résonance, caisse claire Top + Bottom.
4. **Types de gate et de compresseur** (GATE / EXP / DUCK, PEAK / RMS). Déjà
   notés « à ajouter au modèle ». À faire avant d'élargir la bibliothèque : un
   preset poussé sur une tranche restée en EXP ou en ducker n'a pas l'effet
   prévu, et la Tranche neutre ne remet pas ces types d'usine.
   **Devenu prioritaire après la séance du 24 décembre** : la scène du studio
   gardait des gates en mode EXP4 (caisse claire, charley, tom 12), des
   compresseurs en RMS (overheads) et des **filtres de déclenchement** actifs
   sur les gates et compresseurs des toms, tous hérités d'une ancienne scène.
   Ils expliquent peut-être une partie des seuils retouchés. Les filtres sont
   à ajouter au même chantier. En attendant, les notes des presets disent de
   les vérifier à la main.
5. **Anglais et allemand.** 213 textes par langue, 0 traduit. Restent aussi :
   étiquettes de taxonomie, libellés de « Comparer », notes des standards, et
   la compilation des `.qm` dans le paquet (aucun n'est produit aujourd'hui).
   À lancer quand les textes du lot 1 seront stables.
6. **« Ma salle », stade 1.** Conception terminée ; il manque la validation du
   tableau du questionnaire (5 questions en fin de
   `conception-ma-salle-questionnaire.md`). Découpage proposé :
   1. format du profil, lecture, écriture, anciennes versions (sans interface) ;
   2. indicateur et règles (2 micros, bande à utiliser), logique pure testée ;
   3. « Mes salles » et saisie manuelle ;
   4. Préparer / Terminer la mesure, avec reprise après coupure ;
   5. suggestions sur les tranches ;
   6. questionnaire.

   Prérequis : **1.3, 1.4 et 1.5**. La mesure met les tranches à neutre puis
   les restaure : elle repose entièrement sur un Annuler fiable. L'EQ de la
   sortie générale vient à part, car il élargit le garde-fou.
7. **Effets (vague 2)**, à partir de la reverb courte validée par un tiers.
8. **Sans date** : Ma salle stades 2 et 3, Windows / macOS,
   `inspireair report`.

### Décisions à prendre par le mainteneur

- [x] **Compensation du compresseur** : tranché le 15 décembre 2026 — 0 dB
  envoyé, valeur conseillée dans la note (voir 1.6).
- [x] **Relecture après envoi (1.3)** : tranché le 15 décembre 2026 —
  automatique, même si l'envoi d'un kit dure quelques secondes de plus.
- [x] **« Mes tranches » dans le Kit complet** : accepté le 25 décembre 2026
  (point 2.0 bis).
- [ ] **Import `.chn` / `.scn` dans la fenêtre** : prévu en novembre, présent
  seulement dans la CLI. Le garder, ou l'abandonner à cause du gel ?
- [ ] **Alléger ce fichier** : ~900 lignes de journal. Proposé : garder ici le
  plan et les décisions en vigueur, déplacer le reste dans `docs/JOURNAL.md`.

---

## Priorités de novembre 2026 (historique)

> Remplacées par le plan d'action ci-dessus.

1. **Bibliothèque de standards** — validation à l'oreille du kit batterie
   « Rock punchy », déclinaison d'autres styles par diff (Funk sec, Jazz ouvert),
   ouverture des autres sections (Basse, Voix, Guitares, Claviers, Cuivres & Vents,
   Percussions).
2. **Interface graphique** — voir la section « GUI : décisions actées » ci-dessous.
3. **Diffusion** — installation propre (pipx / .deb), distribution communautaire
   des presets. **Fait le 12 décembre 2026** : `install.sh` en une commande
   (pipx + raccourci dans le menu des applications, mise à jour en relançant),
   essayé de bout en bout dans un dossier personnel vierge. Le paquet .deb
   reste possible plus tard si des utilisateurs le demandent.

---

## GUI : décisions actées (novembre 2026)

Décisions prises avec l'utilisateur, point par point, avant toute ligne de code
de GUI.

### Cibles d'usage

- **Laptop uniquement** — pas de smartphone/tablette : réflexes clavier/souris,
  risque de fausses manip en live sur écran tactile. InspireAir est un poste de
  travail de préparation et d'assistance ; le mix de secours reste sur l'app
  mobile Behringer.
- Le **CLI reste le socle** : la GUI est une couche au-dessus des mêmes modules
  (`model`, `codecs`, `oscmap`, `snapshot`, `kit`), pas un moteur parallèle.

### Framework

- **PySide6** (portage officiel Qt pour Python, licence **LGPL**) — compatible
  avec la licence du projet et la distribution communautaire visée.
  PyQt6 écarté (GPL/commercial : plafonnerait la diffusion).
- **Licence du projet** (décembre 2026) : le code passe de MIT à
  **GPL v3 ou ultérieure** — toute version modifiée et redistribuée doit
  rester libre. Presets et kits sous **CC BY 4.0**. PySide6 (LGPL v3) et les
  dépendances (python-osc, PyYAML, jsonschema) restent compatibles.

### Principes visuels

- Thème sombre, présentation moderne, sections nettement cloisonnées.
- Palette de l'icône (désormais référence GUI) : fonds `#16202e → #0a1017`,
  azur `#67e8f9 → #0ea5e9` (souffle/actions), onde accentuée
  `#f472b6 → #a78bfa → #38bdf8` (le son).
- **Aucune icône ni emoji pour les instruments** : libellés typographiés, un
  filet de couleur discret par section (écho sage des couleurs de tranche XR18).
  Objectif : un rendu « pro » même aux yeux des novices.
- Logo SVG en filigrane de la fenêtre principale (opacité très faible, ≤ 8 %,
  optionnel).
- **Icône d'application conçue et baptisée** (novembre 2026) : concept F
  « La composition » — fader (curseur tiers supérieur) + onde traversant le
  milieu + demi-flèches autoreverse excentrées sous le lobe positif. Fichiers
  dans `assets/branding/` : `inspireair-icon.svg` (source), `.png` (512),
  variante `inspireair-icon-small` (48/32/16 px, traits épais sans détails),
  planche des tailles et épreuve de filigrane à 7 % (mesurée : à la frontière
  de la perception). Filigrane et icône prêts pour la GUI.

### Structure de la fenêtre principale

- **Une seule fenêtre, vues empilées + fil d'Ariane** (Accueil > Batterie >
  Grosse caisse > Rock punchy). Dialogues séparés réservés aux tâches cadrées :
  Aspirer, Importer, Comparer.
- **Navigation taxonomie en panneau latéral + cartes** : sections à gauche
  (6 sections), éléments au centre, presets en cartes cliquables (notes de prise
  de son, mini-courbe EQ, badges HPF/Gate/EQ/Dyn). Trois clics maximum, position
  toujours visible. Menus déroulants en cascade écartés.
- **Barre d'actions permanente** : les deux seuls « gros boutons » de
  l'application sont **Pousser** (avec sélecteur de canal cible) et **Annuler**
  (undo), raccourcis clavier dédiés. Ce sont les seuls gestes physiques, seuls
  dignes de boutons pleine largeur. « Comparer » en action secondaire.
- **Carte « Ma salle »** (future jauge d'environnement acoustique) sur la
  fenêtre d'accueil, au-dessus de la navigation : statut du profil de salle
  actif/inactif. Présente dès la conception, fonctionnelle au stade S1 de la
  jauge (voir section dédiée).
- **Barre d'état permanente** : type de console, adresse IP, état de connexion
  (voyant vert/rouge), version d'InspireAir, mode Novice/Pro.
- **Encart crédits** : pied de fenêtre + boîte « À propos » —
  « Conception oliveval17-max avec Mistral et Claude — d'après le travail de
  P. Maillot (X32-Behringer) et K. Mitchell ».

### Milestone 2 : connexion console (décisions du 11 décembre 2026)

- **Connexion** : recherche automatique sur le réseau (requête `/xinfo`
  diffusée) + adresse IP saisissable ; la dernière console est mémorisée et
  reconnectée au lancement. Voyant vert/rouge et « XR18 · IP · fw » dans la
  barre d'état.
- **Confirmation** : en mode Novice, chaque Pousser (et chaque Annuler) est
  confirmé, « Non » par défaut ; en mode Pro, envoi direct (l'undo reste là).
- **Blocs** : en mode Pro, petits boutons (Nom/couleur, HPF, EQ, Comp, Gate),
  azur avec ✓ si le bloc part, gris sinon (affichage choisi par le mainteneur le
  15 décembre 2026, à la place de cases peu visibles), dans la vue détail ; en Novice, tout le preset est envoyé.
- **Canal cible** : sélecteur au-dessus des gros boutons (Canal 1 à 16,
  Aux G/D 17-18), mémorisé.
- **Raccourcis** : Ctrl+Entrée = Pousser, Ctrl+Z = Annuler.
- Le réseau tourne en arrière-plan (`gui/console.py`) : la fenêtre ne se
  fige jamais ; tous les gestes passent par `services` (garde-fous du CLI).
- **Noms des tranches** (retour du premier essai sur console, 11 décembre
  2026 : un push parti sur le mauvais canal, rattrapé par Annuler) : après la
  connexion, le sélecteur affiche « 12 · Lead Guitar » au lieu de « Canal 12 »,
  la confirmation aussi ; le nom est relu après chaque envoi ou annulation.
- **Aspirer… / Comparer** (boutons normaux sous le canal cible) : Aspirer lit
  la tranche et ouvre un dialogue de rangement (section, élément, variante,
  tessiture, style, notes) vers « Mes tranches » (demande avant d'écraser) ;
  Comparer liste les écarts en vraies unités (« EQ bande 2 — gain : preset
  +3.5 dB, console +1 dB »), valeurs du preset non arrondies, 8 écarts
  affichés et la liste complète dans « Montrer les détails ».
- Textes standard de Qt en français (traduction qtbase_fr chargée au lancement).
- **Kit complet** (12 décembre 2026, pour la séance d'écoute du kit Rock
  punchy) : bouton sur la page d'une section qui a des kits. Une ligne par
  élément (case, canal cible) ; association automatique d'après les noms lus
  sur la console (« Kick 22 », « Tom 14 », « OH G/D »… ; tailles
  contradictoires refusées) ; ⚠ « nom différent » / « canal en double ».
  Confirmation en Novice, et aussi en Pro si un nom est suspect. Un seul
  envoi (toutes les sauvegardes d'abord) ; « Annuler le kit » restaure tous
  les canaux, tout ou rien.
- **Kit complet, version 2** (retour terrain du 12 décembre 2026 : « je me
  perds dans les deux listes ») : fenêtre organisée **par canal**. Numéro et
  nom lu sur la console (état avant envoi) **fixes**, menu de l'élément de
  la bibliothèque en face (« — rien — » = canal non touché) ; plus de cases
  à cocher ni de « canal en double ». Un élément sans nom correspondant
  n'est plus placé d'office (il écrasait un élément reconnu) : la fenêtre le
  signale. Départage des toms sans taille (« Tom Alto » / « Tom Medium »).
  Correctifs : boutons désactivés enfin visibles (style :disabled) et
  confirmations ouvertes au-dessus de la fenêtre active — elles s'ouvraient
  derrière, d'où un « Pousser le kit » qui semblait ne rien faire.
- **Kit complet, version 3** (retours du 12 décembre 2026) : paire stéréo
  dédoublée en « Overhead G » / « Overhead D » (tranches nommées « OH G » /
  « OH D », GUI et CLI) ; libellés des menus avec le nom donné à la tranche
  (« Charley · Rock punchy « Hi-Hat » ») ; « ↺ Tranche neutre » dans chaque
  menu et état « non touché » affiché ; menus limités au style d'un kit
  homogène, toute la bibliothèque pour un kit aux styles mêlés et pour le
  nouveau « Kit libre » ; colonne « Sur la console » mise à jour après
  chaque envoi (la confirmation et les ⚠ utilisent les mêmes noms).
- **Gel des fonctions** (12 décembre 2026, décision du mainteneur) : plus de
  nouvelles fonctions dans l'interface, pour garder son âme et sa simplicité
  pour les débutants — sauf « Ma salle », prévue depuis le début (voir plus bas). On corrige et on polit d'après les retours terrain ;
  toute idée nouvelle est d'abord proposée au mainteneur.
- **Annuler à plusieurs niveaux** (seule exception acceptée, aucun bouton
  ajouté) : chaque canal garde un historique de 20 sauvegardes ; Annuler le
  remonte clic après clic (« encore N retours possibles »). Le débutant qui
  essaie Rock punchy puis Funk sec retrouve son réglage d'origine. Annuler le
  kit remonte de même la pile des kits, et refuse (en expliquant) si un canal
  du kit a été retouché seul après lui.
- **Retours terrain après installation (12 décembre 2026)** : la Tranche
  neutre **efface le nom** de la tranche (choix A du mainteneur ; couleur
  laissée telle quelle) — un bloc `config` fixe désormais toujours le nom,
  même vide, et la couleur devient facultative. Les confirmations d'Annuler
  et d'Annuler le kit indiquent ce qu'il reste (« 3 retours possibles sur ce
  canal, celui-ci compris »). Diagnostic pas à pas : X-Air Edit n'est pas
  nécessaire (connexion, envoi et relecture vérifiés sans lui) ; il est
  conseillé, et c'est désormais écrit (fenêtre Console…, README).
- **Neutralité et cadre « Console »** (12 décembre 2026) : InspireAir ne doit
  orienter personne vers un style. « Kit libre » est le premier choix et la
  sélection par défaut de la fenêtre Kit complet ; le kit d'exemple (styles
  mêlés, doublon du Kit libre) est supprimé ; la doc du CLI montre un fichier
  de kit générique. Dans le panneau latéral, un cadre « Console » à liseré
  regroupe tout ce qui agit sur le canal cible (canal, ↻, Aspirer, Comparer,
  Pousser, Annuler) ; « Mes tranches » reste au-dessus, côté bibliothèque.

### Modes Novice / Pro

- Même moteur, deux habillages : un interrupteur, pas deux logiciels.
- **Novice** : guidé et assisté, phrases rédigées explicatives, choix restreints,
  valeurs avancées masquées.
- **Pro** : mêmes données en panneau dense, valeurs éditables, dry-run et
  filtrage de blocs accessibles directement.

---

## Internationalisation (fr / en / de)

> Question de l'utilisateur (novembre 2026) : le logiciel fini pourra-t-il
> exister en anglais et en allemand ? Oui — mais **un seul logiciel, trois
> langues**, pas trois versions séparées.

### Approche retenue

- La traduction vit dans des **fichiers de langue**, pas dans le code :

  ```
  src/inspireair/translations/
    inspireair_en.ts   ← anglais
    inspireair_de.ts   ← allemand
  ```

  (le français est la langue d'origine, écrite dans le code : pas de fichier).

- Langue choisie au lancement (détection du système + menu de préférences).
- **PySide6 embarque l'outillage** (Qt Linguist, fichiers `.ts`/`.qm`) : un des
  bénéfices secondaires du choix du framework. Ajouter une 4e langue plus tard
  = traduire un fichier de plus, zéro code.
- Traductions rédigées avec attention au **vocabulaire métier authentique**
  (ex. allemand : *Klangregelung*, *Rauschsperre*) plutôt qu'au mot-à-mot.

### Les trois subtilités à prévoir dès le début de la GUI

1. **Étiquettes de taxonomie** : ce sont des données, pas des textes d'interface.
   Prévoir un identifiant neutre par entrée (`kick-drum`, `snare-drum`…) et une
   étiquette par langue. À intégrer au modèle **dès le début**, sinon rétrofit
   pénible.
2. **Notes de prise de son des presets** : trois options — laisser en français,
   traduire à la main les standards (vitrine du projet), ou champ `notes` par
   langue. Penchant : traduire manuellement les standards.
3. **Discipline de code** : règle d'or « jamais de texte en dur dans la GUI » —
   tout passe par les fichiers de langue. À appliquer dès la première fenêtre.

### Calendrier

- **Fait le 12 décembre 2026 — identifiants neutres** : les fichiers de presets
  stockent `instrument: drums`, `element: snare-drum`, `style: rock-punchy`…
  (tables dans `taxonomy.py` : sections, éléments propres à chaque section,
  variantes, tessitures, styles). Le français reste la langue d'origine du
  code : `storage.py` convertit à l'écriture et à la lecture ; les anciens
  fichiers en français et le texte libre (style personnel) restent valides.
  Reste à venir : les étiquettes en/de et les fichiers `.ts` de l'interface.
- **Fait le 12 décembre 2026 — textes traduisibles** : tout texte de
  l'interface (et les messages d'erreur que la GUI affiche) passe par
  `tr()` (`i18n.py`) ; pluriels en phrases entières ; fichiers
  `translations/inspireair_en.ts` et `_de.ts` générés (206 textes, à
  traduire) par `scripts/traductions.sh` ; langue du système ou
  `INSPIREAIR_LANG=en`. Deux tests gardent la règle (pseudo-traduction de
  tous les écrans). Guide du traducteur : `src/inspireair/translations/README.md`.
  Restent hors de ce passage : la CLI (messages en français), les étiquettes
  de taxonomie en/de, les notes des presets.
- Rien à faire aujourd'hui (cœur d'abord). La règle de discipline et les
  identifiants neutres de taxonomie entrent en jeu **dès le démarrage de la
  GUI** ; les fichiers `en`/`de` se traduiront quand l'interface sera stable.

---

## Fonction prévue : « Ma salle », jauge d'environnement acoustique (profil de salle)

> **Statut (12 décembre 2026)** : désarchivée par le mainteneur — « fonction
> capitale pour un débutant ». C'est la **seule nouvelle fonction autorisée**
> malgré le gel de l'interface, parce qu'elle était prévue depuis le début
> (la carte « Ma salle » de l'accueil l'annonce). À concevoir avec le
> mainteneur avant toute ligne de code.

> Idée de l'utilisateur, novembre 2026, issue d'expériences de balance stressantes
> dans des salles acoustiquement dégradées (hangar en tôle, réfectoire béton) :
> réverbération, harmoniques désagréables, larsens.

### Principe

Évaluer les défauts acoustiques de la salle (modes de résonance, fréquences à
risque de larsen, zones de réverbération gênantes) à partir du son capté en
retour par les micros, puis :

- **informer** : proposer un spectre ou des plages de fréquences à « assourdir »
  dans le mix ou sur les canaux concernés ;
- **décliner** : garder les presets standards **purs** (dépôt) et proposer, via
  un bouton, le preset standard décliné selon les défauts acoustiques de la
  pièce — sans jamais écraser le standard.

### Physique du sujet

Le larsen est une boucle micro → console → ampli → enceinte → salle → micro dont
certaines fréquences reviennent amplifiées. Ces fréquences dépendent des modes de
résonance de la salle (denses et longs dans le béton / la tôle), du placement
micro/enceinte et du gain. Le clap des mains est une impulsion large bande : ce
qui « traîne » après lui est la signature acoustique de la pièce.

### Les trois stades envisagés

| Stade | Fonction | Prérequis | Coût |
|---|---|---|---|
| **S1 — Profil de salle manuel** | L'utilisateur repère les fréquences gênantes (clap + RTA de X-Air Edit, ou à l'oreille) et les saisit ; InspireAir mémorise un « profil de salle » nommé et propose les déclinaisons de presets. | Aucun | Faible |
| **S2 — Analyse USB (clap + sweep)** | Capture audio 18×18 USB de la XR18, FFT du clap (diagnostic large) ou d'un sweep logarihmique émis par les enceintes (mesure fine), détection des résonances, rapport « fréquences à surveiller » par canal. | Capture ALSA + numpy, points de prise USB à certifier | Moyen |
| **S3 — Ring-out assisté** | Pendant la balance, surveillance des meters OSC : détection d'une tonalité sinusoïdale persistante (larsen naissant) → alerte + suggestion de notch immédiate. | Meters OSC, seuils robustes | Élevé |

### Architecture conceptuelle

```
Preset standard (dépôt)  ×  Profil de salle (~/.local/share/inspireair/rooms/)  →  Tranche déclinée
```

- Le profil de salle est une liste de consignes : `fréquence, atténuation
  suggérée, Q, portée (canal / bus / global)`, plus nom et notes.
- Le **fusion** preset × profil n'additionne pas bêtement les atténuations :
  si le preset atténue déjà −3 dB là où la salle demande −4, on propose une
  somme acoustique pondérée (~−6 dB), présentée à l'utilisateur **avant** push.
- Mode Novice : formulation pédagogique (« cette salle a tendance à hurler vers
  250 Hz… »). Mode Pro : notches détaillées, éditables.

### Limites assumées (règles produit)

1. **Mesurer la pièce, pas les presets** : procédure « mode mesure » — blocs
   (HPF/EQ/gate/comp) remis à neutre pendant l'analyse, puis restaurés
   (réutiliser l'infrastructure undo).
2. **Jauge ≠ garantie** : le larsen dépend aussi du volume, du placement des
   enceintes et des micros. Vocabulaire honnête dans l'UI : « fréquences à
   surveiller », « suggestion », jamais « larsen impossible ».
3. **Aucune modification du mix sans validation** : le profil **propose**,
   l'utilisateur **applique** (philosophie du projet).
4. **Les presets standards restent purs** : la déclinaison vit chez
   l'utilisateur, jamais dans le dépôt.

### Séance de conception du 12 décembre 2026 (décisions du mainteneur)

- **Règles d'honnêteté adoptées** : la jauge n'est pas une garantie
  (« fréquences à surveiller », jamais « larsen impossible ») ; les presets
  de la bibliothèque ne sont jamais modifiés.
- **Mesure par les micros de l'utilisateur** (clap comme balayage) : ils
  captent la vraie boucle du larsen, enceinte → salle → ce micro → console.
  Aucun matériel à acheter. Chemin : salle → micros → USB XR18 → ordinateur.
- **Clap** = diagnostic rapide et approximatif ; **balayage** = mesure
  précise. Idéal visé : InspireAir génère le WAV, l'envoie aux enceintes par
  l'USB et enregistre les micros en même temps (synchronisé, sans téléphone).
- **Quatre précautions validées** :
  1. tranches neutres pendant la mesure (HPF, EQ, gate, comp à plat), puis
     état rétabli (infrastructure Annuler) ;
  2. gain d'entrée jamais touché (règle d'or ; c'est lui qui compte pour le
     larsen) ;
  3. volume du balayage modéré, monté progressivement (oreilles, tweeters),
     expliqué clairement au débutant ;
  4. **micros des fûts de batterie** (grosse caisse, caisse claire, toms…) :
     gardés, mais **désactivés par défaut** dans la mesure, avec une option
     pour les activer si besoin.
- **Vocabulaire** : le mot « jauge » est **banni du logiciel** (on ne
  l'emploie que dans les discussions de conception). Carte « Ma salle » de
  l'accueil corrigée (plan correctif de la revue Mistral n° 3, A5).
- **Ce qu'on affiche (stade 1 et suivants)** : **les deux côte à côte**, pour
  tout le monde :
  - un **indicateur visuel** : salle facile / moyenne / difficile — il attire
    tout de suite l'attention du novice ;
  - **à côté, les fréquences à surveiller** — le pro, qui sait déjà si la
    salle est difficile, voit d'emblée ce qu'il va devoir surveiller ou traiter.

- **Profil de salle réutilisable** : enregistré dans le dossier de
  l'utilisateur, **à l'image de « Mes tranches »** (hors dépôt), nommé par
  lieu, pour le retrouver quand on revient jouer dans la même salle.
  Lors d'une prestation suivante : **comparer** la nouvelle mesure au profil
  enregistré, puis le **compléter / affiner** et l'enregistrer.

  - **Salle vide / salle pleine** : la mesure se fait à la balance (salle
    vide) ; le public absorbe, surtout les aigus. L'affichage le dit
    honnêtement (une salle « difficile » à vide peut devenir « moyenne » pleine).
  - **Affiner sans perdre** : enregistrer un profil affiné garde l'ancienne
    version, comme « Annuler ».
- **Questionnaire sur la salle (pour le novice)** : quelques questions simples
  (béton ou tôle ? plafond haut ? vitres ? salle vide ou meublée ? rideaux,
  moquette ?) donnent un **premier profil estimé** — indicateur + plages de
  fréquences « probables » à surveiller —, présenté clairement comme une
  **estimation** à confirmer par une vraie mesure.

- **Vécu terrain du mainteneur** : le larsen vient dans ~95 % des cas
  **d'un micro précis**, et d'abord par **la façade** (petites salles
  communales, bars : scènes étroites, non professionnelles — c'est la façade
  qui « chante » la première).
- **Où corriger — décision : deux étages, chacun pour son problème** :
  - **le larsen → sur la tranche du micro concerné** (cran étroit, ce micro
    seulement) : c'est l'étage principal ; la mesure par les micros dit quel
    micro accroche et où ;
  - **la salle qui « sonne »** (réverbération, harmoniques) → sur l'EQ de la
    sortie générale, en complément, seulement si la mesure le montre
    (ouverture très encadrée de la règle d'or : EQ du Main LR uniquement,
    jamais fader ni mute) ;
  - **retours de scène** : dans un second temps.
- **Contrainte des 4 bandes d'EQ par tranche** — deux pistes à vérifier :
  1. utiliser une bande libre ; sinon proposer de remplacer la correction la
     moins importante du preset, montrée clairement avant tout envoi ;
  2. insérer un des 4 effets de la XR18 (égaliseur graphique) sur la tranche :
     vérifié le 12/12/2026 dans X-Air Edit (onglet FX) : chacun des 4
     emplacements d'effet a un réglage **Insert** (deux sélecteurs, tous sur
     OFF), donc l'insert est possible ; mais les 4 emplacements sont occupés
     par défaut (Vintage Room, Hall Reverb, Modulation Delay, Dimensional
     Chorus). Utiliser un égaliseur en insert = **remplacer un effet** :
     jamais automatique, seulement proposé, l'utilisateur choisit lequel
     libérer. La voie principale reste les 4 bandes de la tranche.
- **Synthèse du stade 1** : `docs/conception-ma-salle-stade-1.md` (indicateur
  selon le nombre de fréquences parasites, « risque » plutôt que « force »,
  bouton « Mes salles » au-dessus de « Mes tranches »).
- **RTA dans l'onglet EQ de la tranche** (X-Air Edit) : le novice voit les
  fréquences du micro au même endroit que l'EQ — point d'appui du stade 1.

### Questions ouvertes

- [ ] Points de prise des envois USB de la XR18 (avant/après EQ ?) — à certifier
      sur la console avant S2.
- [ ] Format du profil de salle (YAML simple, inspiré des presets ?).
- [ ] Extension du modèle : les consignes de salle s'appliquent-elles aussi aux
      bus/matrix ou seulement aux tranches ?
- [ ] Sweep : généré par InspireAir (fichier WAV) ou réutilise-t-on une piste de
      référence ? (REW sur Linux existe ; on s'inspire, on ne dépend pas.)
- [ ] Résolution du clap seul : ~50 Hz pour 20 ms analysées — suffisant pour un
      diagnostic « indicateur large », insuffisant pour les graves ; garder le
      sweep comme option Pro.

---

## Support et remontée de bugs

> Question de l'utilisateur (novembre 2026) : comment un utilisateur signale un
> bug ? Deux portes, une même boîte — les geeks passent par GitHub, les novices
> par un mail.

### Dispositif à deux portes

- **Porte geek** → **Issues GitHub**, avec templates d'issue à prévoir
  (champs guidés) : « bug » et « suggestion de preset » — pour éviter les
  issues vagues.
- **Porte novice** → adresse **Proton Mail** (confidentiel, crédible, cohérent
  avec l'esprit community du projet) ; à créer par l'utilisateur
  (ex. `inspireair@proton.me`). Lien cliquable dans la fenêtre **« À propos »**
  de la GUI, avec la checklist ci-dessous **affichée directement dans la
  fenêtre** (pas dans un fichier à chercher). L'adresse sera aussi ajoutée au
  README dès sa création.

### Checklist « rapport utile dès le premier mail »

À afficher dans « À propos » :

1. Ce qu'on a fait / ce qu'on attendait / ce qui s'est passé (trois phrases).
2. Version d'InspireAir + modèle/firmware de console — **déjà affichés dans la
   barre d'état**, l'utilisateur n'a qu'à les recopier.
3. Le fichier preset en cause, s'il y en a un.
4. Une capture d'écran si le problème est visuel.
5. Facultatif : le snapshot undo (`~/.local/share/inspireair/snapshots/`), très
   diagnostique.

### Cerise future : `inspireair report`

Commande CLI + bouton GUI qui **collecte automatiquement** (version, `/info`
de la console, fichier preset) et affiche un texte prêt à copier-coller dans le
mail. Zéro effort pour le novice, rapport parfait pour nous.

### Règle de courtoisie / confidentialité

Ne jamais demander les snapshots contenant le mix d'un tiers sans l'accord de
l'utilisateur ; l'adresse IP locale de la console n'est pas une donnée sensible.

---

## Compatibilité et création de tranches (questions FB, novembre 2026)

Deux questions récurrentes de la communauté, aux réponses à intégrer à la FAQ
de la future GUI :

### Mixing Station

- **Pas d'intégration directe** : Mixing Station n'offre pas d'API pour que des
  logiciels tiers y injectent des presets.
- **Mais cohabitation parfaite** : les deux outils pilotent la même console.
  Mixing Station reflète en permanence l'état de la XR18 ; ce qu'InspireAir
  pousse par OSC apparaît instantanément dans Mixing Station (comme dans
  X-Air Edit — certifié en réel). Complémentaires : Mixing Station pour mixer,
  InspireAir pour préparer, apprendre, documenter.
- Vigilance de bon sens : ne pas faire de réglages contradictoires
  simultanés depuis les deux outils.
- Question ouverte : une passerelle dédiée un jour ? (à réévaluer quand la GUI
  existera ; rien de prévu aujourd'hui.)
- **Point communautaire (FB, fin novembre 2026)** : un utilisateur note que
  Mixing Station permet déjà de sauvegarder/réappliquer des réglages « type »
  par instrument. Constat accepté — différenciation assumée : MS = outil de
  mixage (copie brute), InspireAir = bibliothèque documentée et pédagogique
  (le « pourquoi », micros conseillés, notes de prise de son, standards
  versionnés et validés à l'oreille). Cohabitation complémentaire confirmée.

### Création de tranches par l'utilisateur

- C'est un pilier du logiciel, pas une extension : grab (« Aspirer la
  tranche ») depuis la console, import `.chn` de X-Air Edit, et édition à la
  main des fichiers YAML avec notes de prise de son.
- Distinction à répéter dans la documentation : standards publics (rédigés à
  froid, pour apprendre) vs captures personnelles (restent chez l'utilisateur,
  hors dépôt).

### X32 (question FB, fin novembre 2026)

- **Demande explicite** sur le groupe FB : « Bravo, applicable sur X32 ? »
- **Réponse : pas directement.** InspireAir est taillé pour la famille X-Air
  (XR18/X18/XR12) : port OSC **10024**, EQ **4 bandes**, formats de scène
  `.scn`/`.chn` propres à cette famille. La X32 est la grande sœur : port OSC
  **10023**, 32 canaux, 16 buses, 8 racks FX, EQ 4 bandes par canal mais
  6 sur les bus et sorties, formats et plages de paramètres différents.
- **Statut : X32 EXCLUE d'InspireAir** (confirmé par le mainteneur le
  15 décembre 2026) : architecture différente. L'idée d'un « projet frère »,
  notée en novembre, serait un autre logiciel, hors de cette feuille de route.
  Les valeurs musicales des presets
  (fréquences, gains, Q, seuils) restent transposables à la main ; c'est le
  moteur (adresses, port, formules) qui doit être adapté.
- Réponse FB prête à coller fournie (novembre 2026).

### BandPilot : projet complémentaire découvert (FB, fin novembre 2026)

- **Contact établi** : un membre de la communauté (pseudonyme herve8940)
  présente BandPilot sur le groupe FB et propose d'échanger — réponse
  publique + contact en privé initiés.
- **Ce qu'est BandPilot** (v3.0.4, gratuit, open source, 5 langues) : pilote
  X-Air/M-Air depuis PC ou tablette Android — balance guidée (les entrées
  inutilisées passent au silence, **gains préampli et 48 V conservés**),
  retours par musicien partageables par QR sur le réseau local, setlist avec
  fiches PDF, rack de 61 effets avec façades graphiques, pont REAPER.
  Windows/macOS/Linux/Android ; X32 en support partiel expérimental.
- **Aucun chevauchement avec InspireAir** : BandPilot pilote le déroulé
  (balance, retours, setlist, effets) ; InspireAir documente et standardise
  les tranches (micro conseillé, placement, pourquoi de chaque réglage).
  Philosophies de sécurité alignées des deux côtés.
- **Écho communautaire** : BandPilot couvre exactement le besoin « interface
  retours pour musiciens » soulevé par un autre commentateur — l'écosystème
  se répond.
- **Références futures à exploiter** : son mapping X32 (pour le projet frère),
  son i18n à 5 langues (précédent pour fr/en/de), mutuelles mentions possibles.

---

## Effets (FX) : périmètre et règles

> Question de l'utilisateur (novembre 2026, pendant la séance studio) : les
> voix intègrent-elles les effets avec InspireAir ? Réponse : pas encore — et
> la frontière est volontaire. On n'adapte pas la stratégie, on la prolonge.

### La règle d'or (déjà inscrite dans le modèle de sécurité)

Derrière « les effets », il y a **deux choses distinctes** :

1. **Les processeurs FX eux-mêmes** (`/fx/1..4` : type de reverb, prédélai,
   décroissance, temps de delay…) — des réglages de *traitement*, comparables
   aux blocs EQ/gate des tranches. **Poussables sans danger.**
2. **Les sends** (le niveau auquel chaque canal part vers un FX) — ce sont
   **des faders** de bus. Interdits par `FORBIDDEN_PREFIXES ("/mix/")`, et
   volontairement : un send mal poussé = le même risque live qu'un fader
   déplacé (larsen, noyade du mix). **Jamais poussés automatiquement.**

### Les trois vagues actées

1. **Vague 1 — FX en documentation** : les presets voix (et autres) incluent
   dans leurs notes les envois conseillés (« reverb salle courte, send ≈
   −18 dB… »). L'humain applique le send. Zéro risque, valeur pédagogique
   maximale (mode Novice qui raconte).
2. **Vague 2 — presets de processeurs FX** : nouvelle famille dans la
   bibliothèque (« Reverb salle rock », « Delay 1/8 ponctuel »…) poussable
   vers le processeur FX 1-4 choisi. Jalon de travail : cartographier les
   nœuds `/fx/`, étendre codecs/oscmap dans la continuité du existant.
3. **Jamais — sauf décision contraire — les sends automatiques.** Ils restent
   dans les notes, réglés à la main (ou via la scene de console).

Flux voix cible : preset voix → preset FX (vague 2) → l'ingé ouvre les deux
sends à la main, à l'oreille. « Le logiciel prépare la cuisine, le chef
assaisonne. »

---

## Retours de la communauté (premier post FB, novembre 2026)

Première présentation d'InspireAir sur un groupe Facebook français Behringer XR.
Retours positifs ; demandes concrètes à traiter comme backlog de presets :

- **Voix** : féminine (micro Sennheiser), masculine (Sennheiser e835) —
  demande explicite d'un membre du groupe.
- **Guitares** : acoustique en DI, électrique (SM58) — demande explicite ;
  une remarque nuancée d'un autre utilisateur (« moins utile pour la guitare
  électrique ») confirme que la valeur perçue porte sur les instruments
  **à traitement** (kick, snare, OH, chant, sax, trompette).
- **Cuivres** : sax, trompette — cités spontanément comme prioritaires.

Enseignements :

- La demande du monde réel correspond à la taxonomie existante — pas de
  refonte à prévoir, l'arborescence est validée de l'extérieur.
- Les demandes arrivent avec des micros précis (e835, SM58) : le format
  « preset documenté avec micros conseillés » répond exactement à l'attente.
- Un utilisateur du groupe envisage de passer à Linux grâce au projet —
  candidat potentiel au rôle de bêta-testeur Windows le moment venu (la
  compilation Windows sera testée par un volontaire, pas livrée à l'aveugle).

### Deuxième vague de retours (fin novembre 2026)

Suite au même post FB (commentaires supplémentaires) :

- **Un sonorisateur de la communauté** : recherche une **reverb courte et discrète**, introuvable
  à son goût sur X-Air — première demande **FX** de la communauté ; abonde la
  vague 2 (presets de processeurs `/fx/`). Réponse donnée avec une recette
  manuelle (Plate, decay 1,2–1,5 s, pre-delay 10–20 ms, filtres 200 Hz/6–7 kHz,
  retour bas) et l'annonce que la vague 2 couvrira ce besoin.
- **Un candidat bêta-testeur** : travaille « essentiellement sur la Xair18 », demande à
  être tenu au courant → **candidat bêta-testeur** ; confirmation utile : la
  X-Air 18 parle le même protocole OSC (port 10024), les presets seront
  directement compatibles.
- **Un membre du groupe** : a demandé « un git ? » — **lien GitHub déjà partagé
  publiquement** en réponse (première diffusion du dépôt sur le groupe).
- Le bug de sauvegarde/écrasement de X-Air Edit (voir « Enquête classée ») a
  été annoncé sur le groupe par l'utilisateur ; rapport FR/EN disponibles.
- Enthousiasme simple : trois membres du groupe (« merci pour les
  amateurs ») ; un MP entrant annoncé (pseudonyme) ;
  une demande hors périmètre (PDF construction du studio — affaire personnelle).

### Première objection sérieuse : « à quoi bon ? » (FB, fin novembre 2026)

Commentateur expérimenté : « le seul outil dont vous avez besoin ce sont vos
oreilles » ; un groupe unique = une scène sauvegardée suffit ; groupes
différents = on reprend de zéro ; risque de « mixer avec le nez collé à
l'écran » ; on apprend seulement en réglant soi-même.

**Notre positionnement (réponse publiée)** : donner raison sur tout le vrai
(les oreilles jugent, un preset ne mixe pas, le risque est réel), puis
préciser — InspireAir ne remplace pas l'écoute, il remplace **la page
blanche** ; jamais de faders/gains touchés ; tranches = points de départ
documentés (micro, placement, pourquoi de chaque valeur) ; public cible = ce
qui change de lieu/groupe et les débutants ; convergence finale : « la
destination, c'est vos oreilles ».

À exploiter plus tard : FAQ du README, page « Philosophie » de la GUI. La
formule « remplacer la page blanche, pas l'écoute » résume le projet.

---

## Autres idées en réserve

- ~~Suffixage automatique des paires dans le moteur de kit (« OH G » / « OH D »)~~ :
  fait le 12 décembre 2026 (GUI et CLI).
- Variantes grosse caisse Batte / Résonance ; caisse claire Top+Bottom.
- Styles par diff : dériver « Funk sec », « Jazz ouvert » du socle Rock punchy.
- Capture « Aspirer la tranche » en un clic dans la GUI.
- **Retours musiciens (FB, fin novembre 2026)** : suggestion d'une interface
  simplifiée pour que les musiciens gèrent leurs retours. **Hors périmètre
  assumé** (décision utilisateur : « je n'en veux pas dans InspireAir car ce
  n'est pas du tout l'idée de départ ») — InspireAir ne touche jamais aux
  faders/sends (règle d'or) et reste une bibliothèque, pas un outil de mixage ;
  besoin déjà couvert par Mixing Station (vues retours). Gardé en mémoire : un
  jour possible de *documenter* des recettes de retours (papier, pas logiciel).

### Découverte terrain (autopsie de scenes, novembre 2026)

Les **types** de gate (GATE / EXP2 / EXP4) et de compresseur (PEAK / RMS) ne
sont pas dans le modèle InspireAir : le push ne les touche jamais, la RAZ les
laisse en place. Les scenes réelles montrent des reliques héritées (EXP4 sur
les OH, RMS sur CH 09, EXP2 survivants sur des canaux neutralisés). À ajouter
au modèle (schema + codecs + capture + push) pour : une RAZ qui remet les
types à GATE/PEAK, et un grab/compare fidèle au dix-millième près y compris
sur les types.

## Enquête classée : crash de X-Air Edit à l'écrasement de scène (novembre 2026)

Enquête menée avec l'utilisateur sur le PC studio (`mvmstudio-ThinkCentre-M715q`,
Linux Mint 22, X-Air Edit **1.8.1**, XR18 fw 1.19). Symptôme : sauvegarder une
scène **par-dessus un fichier existant** fait planter X-Air Edit (figeage,
panneau jaune furtif, fermeture brutale). La console continue de mixer — aucun
danger pour le son ni les scènes.

### Faits établis

1. **Fichiers sains** : autopsie des deux `.scn` (original + post-RAZ), les deux
   complets de `/config` à `/headamp/24`, chargeables. Le fichier n'est jamais en cause.
2. **Crash 100 % reproductible** : sauvegarde écrasée = mort instantanée ;
   sauvegarde sous **nouveau nom** = toujours OK.
3. **Silence total de l'application** : lancée depuis un terminal avec
   `2>&1 | tee`, le log reste à **0 octet**. Crash bas niveau, pas un simple
   message d'erreur.
4. **Preuve noyau (`sudo dmesg`)** — quatre crashs consignés, **tous à la même
   instruction** du binaire (`ip 8e599b`, module `X-AIR-Edit[416000+57f000]`),
   dont les deux crashs historiques de l'utilisateur :

       X-AIR-Edit[2722]: segfault at 30f9 ip 00000000008e599b error 4 in X-AIR-Edit[4e599b,416000+57f000]
       X-AIR-Edit[10557]: segfault at 646c700a ip 00000000008e599b error 4 in X-AIR-Edit[4e599b,416000+57f000]
       traps: X-AIR-Edit[15516] general protection fault ip:8e599b in X-AIR-Edit[4e599b,416000+57f000]
       traps: X-AIR-Edit[16138] general protection fault ip:8e599b in X-AIR-Edit[4e599b,416000+57f000]

   Crash **déterministe**, dans le chemin « confirmer l'écrasement » du binaire
   lui-même (piste probable : le dialogue de confirmation natif Qt sous Linux).

### Nouvel essai du 15 décembre 2026 : défaut toujours présent

- Essai sur le **PC Maître**, un autre PC que celui du studio (enquête de
  novembre) : le défaut est donc reproduit sur **deux machines**.
- X-Air Edit 1.8.1 supprimé puis réinstallé depuis une nouvelle extraction du
  zip, XR18 en firmware 1.26. Charger plusieurs scènes : aucun problème.
  Réécrire une scène d'essai **sous le même nom** : figeage, puis plantage.
- **Preuve noyau sur le PC Maître : même instruction qu'en novembre**
  (`ip 8e599b`) :

      traps: X-AIR-Edit[11050] general protection fault ip:8e599b error:0 in X-AIR-Edit[416000+57f000]

- **Même plantage sous d'autres systèmes**, essayés le même soir : Linux Mint
  22.3 (PC Maître), Zorin OS 18 et MX Linux, avec un
  zip **retéléchargé** pour ces essais.
- **Conclusion** : défaut du programme X-Air Edit 1.8.1 pour Linux. Ni le PC, ni
  le zip, ni la distribution, ni le firmware n'y changent rien. La règle ci-dessous reste
  valable.

### Réponse de Behringer et trace complète (19 décembre 2026)

- Behringer **confirme** : défaut de X-AIR-Edit sous Linux, pas de la console.
  Contournement conseillé : le même que la règle ci-dessous.
- Dernière réponse du support (19 décembre) : rapport enregistré avec la trace,
  les distributions et les firmwares ; **ni date de correction, ni notification
  promise**. C'est donc au mainteneur de guetter une version de X-Air Edit
  supérieure à 1.8.1, puis de refaire l'essai plusieurs fois de suite.
- Lancé seul dans un terminal, le programme se ferme sans aucun message. Trace
  obtenue avec `gdb` (PC Maître, Mint 22.3, firmware 1.26) :

      SIGSEGV, Segmentation fault
      #0 0x8e599b juce::WeakReference<juce::Component>::Master::getSharedPointer(juce::Component*)
      #1 0x8665bc juce::Component::exitModalState(int)
      #2 0x4b68a9 Cpresetselect::buttonClicked(juce::Button*)
      #3 0x87c3a5 juce::Button::sendClickMessage()

- **Cause confirmée par Behringer le 19 décembre 2026**, après réception de la
  trace : le clic sur « Overwrite » ferme une fenêtre déjà détruite en mémoire.
  Aucune date de correction annoncée.
- Sous `gdb` avec les adresses fixes (son réglage par défaut), l'écrasement a
  réussi une fois ; avec les adresses aléatoires rétablies
  (`set disable-randomization off`), il plante. Le défaut est donc masqué, pas
  absent, quand « ça marche ».

### Règle d'or (désormais basée sur des preuves, pas une superstition)

**Ne jamais sauvegarder en écrasant un fichier existant dans X-Air Edit.**
Toujours : enregistrer sous un **nom nouveau** (suffixe de date/version si
besoin), puis faire le ménage dans le **gestionnaire de fichiers**. Ce comportement
est aussi un principe de conception pour la GUI InspireAir : jamais
d'écrasement en place, toujours un historique/versionné.

### Reste à faire (non bloquant)

- ~~Signalement du bug à Behringer~~ : **ticket n° 1000048** ouvert le 15 décembre
  2026 (étapes, preuves noyau des deux PC, distributions, firmwares). Défaut
  confirmé par Behringer ; trace `gdb` transmise et cause confirmée le
  19 décembre. Attendre une version corrigée et la tester avec une scène bidon.
- Curiosité à tester un jour : répondre « y » dans le terminal au moment de la
  question « Are you sure you want to overwrite it? » (le texte de confirmation
  s'affiche parfois côté terminal — la réponse au clavier n'a pas encore été
  tentée).

## Signature : Mistral et Vibe Code (décision du 29 novembre 2026)

L'utilisateur veut que la signature crédite Mistral **et** Vibe Code.

Décision actée :

1. **En attendant que le projet soit public** : styliser le texte « Mistral
   (Vibe Code) » avec les couleurs de la palette InspireAir (azur/violet onde)
   — pas d'usage du logo officiel Mistral AI sans autorisation.
2. **Quand le projet sera public** : demander l'autorisation officielle
   d'utiliser le logo Mistral AI, et ne l'intégrer qu'après accord écrit.

**Ajout du 11 décembre 2026** : l'utilisateur crédite aussi **Claude
(Anthropic)**, qui a contribué à la consolidation du noyau (garde-fou OSC,
couche services, découpage de la GUI). Même règle : texte seul, pas de logo
Anthropic sans autorisation.

Signature actuelle de la GUI (panneau latéral, 4 lignes centrées) :
« Conception oliveval17-max / avec Mistral (Vibe Code) / et Claude
(Anthropic) / d'après les travaux de P. Maillot ».

## Diamètres de fûts : stratégie des variantes (décision du 29 novembre 2026)

Observation utilisateur : les batteurs ont des fûts de tailles variées —
caisses claires 13"/14"/15"/Piccolo, grosses caisses 18"/20"/22"/24",
toms jusqu'au 18" (absent de notre kit actuel). Le diamètre change la
hauteur de pitch et donc toutes les fréquences de travail de la tranche.

**Option A actée** (la plus logique et la plus prudente) :

1. **Maintenant** : la taxonomie est prête — les tailles intègrent la
   nomenclature des fichiers (`snare-13-...`, `grosse-caisse-18-...`,
   `tom-basse-18-...`) ; le tri logique des cartes ordonne déjà par
   diamètre (mécanisme validé avec les toms 12-13-14-16).
2. **À la séance d'écoute (~mi-décembre)** : validation à l'oreille des
   **références** de chaque famille — caisse claire (13" du kit FMR vs
   standard 14" du preset), grosse caisse (22" du preset, peau Powerstroke
   clear), toms 12/13/14/16.
3. **Ensuite** : dérivation des variantes depuis la référence validée
   (transposition des fréquences, documentée dans les notes), avec
   validation à l'oreille possible par le batteur (oreille absolue).

**Pourquoi pas l'option B (tout créer maintenant)** : publier des standards
non validés affaiblirait le positionnement « remplacer la page blanche,
pas l'écoute » — l'argument qui a répondu à l'objection de la communauté.
Le coût d'attente est faible (séance à ~15 jours).

## Confidentialité : convention CNIL/RGPD (décision du 1er décembre 2026)

Décision du porteur de projet, actée avec l'agent : **InspireAir ne
constitue pas un fichier de noms et de prénoms** (RGPD/CNIL : les
prénoms + noms sont des données personnelles ; une bibliothèque publique
qui en contiendrait créerait des obligations sans fin pour un projet
communautaire bénévole).

**Option stricte actée** — le dépôt entier est anonymisé :

1. **Presets (fichiers distribués)** : champ `author` limité aux
   pseudonymes (`oliveval17-max`) ou mentions collectives — jamais de
   prénom + nom.
2. **Mention de validation tierce** : « **Validé par un tiers de la
   communauté InspireAir** » (+ date éventuelle) — le signal de confiance
   revient au collectif, sans donnée personnelle.
3. **ROADMAP (journal public)** : les membres de la communauté sont
   désignés par des rôles (« un sonorisateur de la communauté », « un
   candidat bêta-testeur »...) ; anonymisation rétroactive effectuée le
   1er décembre 2026.
4. **Exception assumée : attributions publiées** — les crédits vers des
   œuvres déjà publiées par leurs auteurs restent (P. Maillot — socle
   certifié du format filaire, K. Mitchell, pseudonyme herve8940,
   oliveval17-max, Mistral, Claude) : ce sont des références publiques de travaux
   existants, pas un fichier de la communauté.

## Premier standard FX validé par un tiers (1er décembre 2026)

- Le sonorisateur de la communauté qui recherchait une **reverb courte et
  discrète** (vague 2 FX, fin novembre) a appliqué la recette standardisée
  (Plate, decay 1,2–1,5 s, pre-delay 10–20 ms, filtres 200 Hz/6–7 kHz,
  retour bas) et **confirme à l'oreille : « c'est parfait »**.
- **Première validation externe du projet** : circuit
  standardisation mathématique → oreille d'un tiers → confirmation.
- La recette deviendra le premier preset FX du dépôt (`reverb-courte-
  discrete`, vague 2) si le valideur transmet ses valeurs finales affinées
  à l'oreille — portée par la mention « Validé par un tiers de la
  communauté InspireAir » (convention CNIL/RGPD ci-dessus).

## GUI milestone 1.3 : « Mes tranches » + courbes calculées (1er décembre 2026)

Feu vert utilisateur sur trois propositions actées ensemble :

1. **« Mes tranches »** — bouton normal en bas du panneau latéral (les gros
   boutons restent réservés à Pousser/Annuler) : la bibliothèque personnelle
   où l'utilisateur sauvegardera ses propres réglages par instrument. Stockage
   **hors dépôt** (`~/.local/share/inspireair/mes-tranches/`, XDG) : les
   standards restent versionnés Git et jamais pollués. Même taxonomie
   (Instrument → Élément → Style). État vide explicite — la sauvegarde des
   réglages depuis la console arrive avec la connexion (milestone 2).
2. **Mini-courbe d'EQ dans les cartes** (~96×48 px, à droite de l'encart) —
   **dessinée par calcul** à partir des données du preset (pas d'image
   stockée : la courbe EST celle du preset, et « Mes tranches » en profite
   automatiquement). Échelle log 20 Hz–20 kHz, ±15 dB, jaune X-Air Edit
   (#ffd54a) : coup d'œil pédagogique sur ce qu'on va charger.
3. **Courbes du gate et du compresseur : en vue détail, pas sur les cartes** —
   la carte répond à UNE question (la signature tonale = l'EQ) ; le détail
   (grand) affiche la courbe de transfert du compresseur (ligne coudée,
   métaphore VST) et le couloir du gate. Courbes visibles dans les deux
   modes (ce sont des visualisations de données, pas des explications).

Implémentation : logique pure dans `gui/library.py` (`_band_gain_db`,
`eq_curve_db`, `comp_curve_points`, `gate_curve_points`, `personal_root`,
`scan_personal_library`) ; widgets Qt `EqCurveWidget` / `TransferCurveWidget`
dans `gui/app.py`. Approximation visuelle (réponse polynomiale), pas une
simulation DSP — suffisant pour le coup d'œil.

## BandPilot : contact direct et interopérabilité (1er décembre 2026)

Suite de la section « BandPilot : projet complémentaire découvert » :

- **Contact direct établi** : échange privé avec le concepteur de BandPilot
  (pseudonyme herve8940). L'utilisateur a complimenté le projet et indiqué
  sa table (XR18) ; le concepteur a demandé si les presets InspireAir
  pouvaient s'intégrer dans BandPilot.
- **L'utilisateur a référencé BandPilot le premier** dans son git ; le
  concepteur répondra par un lien réciproque **« quand on sera sûr que
  c'est totalement fonctionnel »** — même prudence que la nôtre
  (rien de promu avant validation), bon signe pour la collaboration.
- **Complémentarité confirmée de part et d'autre** : BandPilot = interface
  délibérément simple pour piloter le déroulé (balance guidée, retours) ;
  InspireAir = bibliothèque de tranches de départ, pas de mixage — « le mix
  se fait grâce à l'humain, InspireAir est juste un guide pour bien
  démarrer » (formulation de l'utilisateur, à réutiliser).
- **Interopérabilité à tester après la séance d'écoute** : BandPilot est
  « full compatible presets Mixing Station et X-Air » ; notre export `.chn`
  fournit le pont naturel. Test : export des standards certifiés → import
  BandPilot. Aucun développement avant la certification à l'oreille.
- **README** : section « Écosystème » ajoutée, avec le lien vers BandPilot
  et la distinction piloter/fournir des tranches.

## Premier test d'interopérabilité lancé : .chn transmis à BandPilot (1er décembre 2026)

- Le preset grosse caisse « Kick 22 » a été exporté en `.chn` (12 lignes :
  3 d'en-tête + 9 lignes OSC — config nom/couleur, gate, compresseur 9
  paramètres, 4 bandes EQ) et **transmis en privé au concepteur de
  BandPilot** pour test d'import dans son logiciel.
- Cadrage assumé : c'est un **test de format**, pas une publication — le
  fichier de travail est validé sur le kit FMR ; la version définitivement
  certifiée (séance d'écoute à venir) sera transmise ensuite.
- Point technique signalé au testeur : l'export omet volontairement la
  ligne `/preamp` (gain + fader jamais exportés, sécurité cross-setup) —
  donc le HPF à 30 Hz n'y figure pas ; gate/comp/EQ, si.
- Attente du retour : ce que BandPilot lit, ignore, ou interprète mal —
  premier exercice réel du circuit « retours à deux portes » avec un tiers,
  et première validation d'interopérabilité avant le milestone 2.

## Usage de BandPilot précisé par son concepteur (2 décembre 2026)

- Information transmise par le concepteur de BandPilot (pseudonyme
  herve8940) : son projet sert à **préparer les pistes pour jouer au
  click & cues** en live — l'univers du playback (backs, nappes,
  déclenchements synchronisés au métronome).
- **Complémentarité confirmée** : BandPilot côté pistes/playback (outille
  le musicien), InspireAir côté tranches de console (outille le
  sonorisateur). Les deux projets se rejoignent via le format `.chn`,
  pont d'interopérabilité entre bibliothèque de tranches et application
  de déroulé.

## Interopérabilité .chn : état exact après les premiers échanges (2 décembre 2026)

Précision importante : la validation d'interopérabilité repose sur le
**message du concepteur de BandPilot** (« Ça fonctionne ») après import de
notre Kick 22 dans son logiciel. Une capture d'écran BandPilot montrant un
preset chargé a d'abord été interprétée à tort comme notre preset importé :
elle montrait en réalité le **fichier `.chn` personnel du concepteur**
affiché dans son application.

- **Sens InspireAir → BandPilot : validé.** Notre Kick 22 exporté au format
  strip X-Air Edit a été importé avec succès par le concepteur.
- **Coquille attrapée par le concepteur** (premier exercice réel du circuit
  « retours à deux portes ») : l'export écrivait les commutateurs `/gate` et
  `/dyn` en filaire `0/1` au lieu du `ON/OFF` textuel du strip réel X-Air
  Edit (`/eq` était déjà correct). Corrigé le jour même, test de régression
  ajouté, fichier re-exporté et vérifié par aller-retour complet (toutes
  valeurs identiques, HPF absent par conception).
- **Sens BandPilot → InspireAir : en test, partiel.** Le concepteur a
  transmis son `.chn` personnel au **format hiérarchique** (`/preamp/hpon`,
  `/gate/on`, `/dyn/ratio`…), différent du strip agrégé certifié. Import en
  test sandbox : **HPF + 4 EQ complets** ; gate/comp **partiellement lus**
  (mode, range, attack, release ignorés) ; **seuils gate/comp absents de
  son fichier** (question posée au concepteur : normal ou tronqué ?).
- **Validation à deux sens : non acquise** — seul le sens sortant est
  certifié à ce stade.
- **Lacune modèle identifiée** : le filtre side-chain du gate réel
  (`/gate/filter`, ex. `ON 5.0 4k52`) n'est pas modélisé dans notre Preset —
  futur champ possible, à décider à part.

## 13 décembre 2026 — la bibliothèque repart de « Standard »

Décision du mainteneur : les presets « Rock punchy » et « Funk sec » (ex-FMR)
venaient de recherches de courbes et d'essais, **pas de réglages vérifiés à
l'oreille**. Donc :

- « Grosse caisse Funk sec » est **supprimée** de la bibliothèque ;
- les presets « Rock punchy » sont **renommés « Standard »** (mêmes
  références de micros) ;
- chaque courbe est ensuite **affinée une par une**, à partir de données
  publiées, puis **corrigée à l'oreille** en balance réelle (le mainteneur et
  son fils à la batterie) — exactement le parcours d'un débutant.

Les styles « Rock punchy », « Funk sec »… restent connus du logiciel (anciens
fichiers, futurs réglages d'amis musiciens).

## 13 décembre 2026 — couleurs et noms des tranches

- **Une couleur par famille** dans tous les presets livrés (palette X-Air) :
  batterie rouge, percussions rouge inversé, basse bleue, guitares vertes,
  claviers cyan, voix magenta, cuivres et vents jaune. Vérifié par
  `tests/test_couleurs_familles.py`.
- Noms de tranches renommés par le mainteneur : « Bass Guitar »,
  « Rythm Guitar » (« Rhythm Guitar » dépasserait les 12 caractères de la
  console), « Lead Guitar », « Keyboard ».

