# « Ma salle » — stade 1 : synthèse de conception

> Statut : **relue par le mainteneur le 12/12/2026** ; décisions du lot E
> (revue Mistral n° 3) en fin de page. Aucune ligne de code avant sa
> validation. Décisions de la séance du 12 décembre 2026 : voir
> `ROADMAP.md`, section « Ma salle ».

## En une phrase

Un **profil de salle** par lieu, rangé chez l'utilisateur comme « Mes
tranches », qui montre **à quel point la salle est difficile** et **quelles
fréquences surveiller**, puis **propose** des corrections, sans jamais rien
envoyer sans accord.

## Vocabulaire (ce que l'utilisateur lit)

- « Ma salle », « profil de salle », « fréquences à surveiller »,
  « suggestion », « estimation ».
- Indicateur : **Salle facile / moyenne / difficile**.
- Bannis : « jauge », « larsen impossible », toute promesse de résultat.

## Le parcours, étape par étape

**1. Entrée.** La carte « Ma salle » de l'accueil ouvre la liste des profils
enregistrés, plus un bouton « Nouveau profil ». Chaque profil porte le nom du
lieu choisi par l'utilisateur (« Salle des fêtes de X »).

**2. Questionnaire (facultatif, pensé pour le novice).** Six ou sept questions
à choix simples :

- murs : béton / tôle / bois / plâtre ;
- plafond : bas / moyen / haut ;
- vitres : peu / beaucoup ;
- sol : carrelage / parquet / moquette ;
- habillage : salle nue / meublée / rideaux ;
- taille : bar / petite salle / grande salle ;
- scène : étroite, enceintes de façade proches des micros ?

Résultat : un **profil estimé** (indicateur + plages de fréquences
« probables » à surveiller), marqué « **Estimation — à confirmer par une
mesure** ».

**3. Mesure guidée (manuelle au stade 1).**

1. L'utilisateur coche les micros à mesurer. Les micros des fûts de batterie
   sont **décochés par défaut** et peuvent être cochés si besoin.
2. « **Préparer la mesure** » : InspireAir sauvegarde l'état des tranches
   cochées, puis les remet à neutre (HPF, EQ, gate, comp à plat). Le **gain
   d'entrée n'est jamais touché**.
3. Le guide explique, avec des mots simples : ouvrir X-Air Edit, onglet EQ de
   la tranche, bouton **RTA** ; clap ou voix ; monter le volume de façade
   **doucement et progressivement**, et noter la fréquence dès qu'un son
   commence à « chanter ».
4. L'utilisateur saisit, pour chaque micro : la **fréquence** et son
   **risque** (faible / moyen / élevé). Il peut aussi noter des fréquences « de salle »,
   valables pour tous les micros.
5. « **Terminer la mesure** » : InspireAir remet les tranches comme avant
   (même mécanisme que « Annuler »).

**4. Résultat, côte à côte.**

- À gauche, l'**indicateur** Salle facile / moyenne / difficile.
- À droite, les **fréquences à surveiller**, rangées par micro, puis celles
  de la salle.
- Une mention honnête : « Mesure faite salle vide : le public absorbe une
  partie du son, surtout les aigus. Une fois pleine, la salle peut être plus
  facile. »

**5. Suggestions (rien ne part sans accord).**

- **Larsen d'un micro → sur sa tranche.** InspireAir montre les 4 bandes du
  preset en place et la correction proposée (creux étroit et profond sur la
  fréquence).
  - S'il reste une bande libre, il l'utilise.
  - Sinon, il propose de **remplacer la bande la moins importante** du preset,
    en montrant clairement ce qui change. C'est le compromis d'ingé son, rendu
    visible.
  - L'envoi passe par « Pousser », donc avec sauvegarde, et « Annuler » permet
    de revenir en arrière.
- **Salle qui « sonne » → EQ de la sortie générale**, en complément, seulement
  si la mesure le montre. C'est la seule ouverture de la règle d'or : l'EQ du
  Main LR, jamais le fader ni le mute.
- **Égaliseur en insert** : seulement proposé, jamais automatique.
  L'utilisateur choisit quel effet remplacer.

**6. Enregistrer et revenir.** Le profil est rangé dans le dossier personnel,
hors dépôt. Au concert suivant dans le même lieu :

- « **Comparer** » met la nouvelle mesure face au profil enregistré
  (fréquences communes, nouvelles, disparues) ;
- « **Affiner** » complète le profil ;
- l'enregistrement **garde l'ancienne version**.

## Novice et Pro

| | Novice | Pro |
|---|---|---|
| Ton | Pédagogique (« cette salle a tendance à chanter vers 250 Hz… ») | Valeurs : fréquence, gain, Q |
| Questionnaire | Proposé en premier | Disponible, pas mis en avant |
| Suggestions | Formulées, avec confirmation avant envoi | Détaillées et modifiables, sans confirmation (comme aujourd'hui) |

## Ce que le stade 1 ne fait pas

- L'analyse automatique par l'USB (stade 2).
- La détection d'un larsen en direct (stade 3).
- Les retours de scène (bus monitors) : dans un second temps.

## Réponses du mainteneur (12 décembre 2026)

1. **Indicateur** : il dépend du **nombre de fréquences parasites**.
   Aucune → salle facile ; 2 ou 3 → salle moyenne ; au-delà → salle
   difficile. Le **risque** de chaque fréquence peut aggraver la note ; si
   c'est trop compliqué, on se limite au nombre de fréquences.
   **Validé** : 1 seule fréquence = salle facile ; une fréquence à risque
   élevé compte double (simple addition). Règle finale : 0-1 → facile ;
   2-3 → moyenne ; 4 et plus → difficile.
2. **Plages « probables » du questionnaire** : pas d'idée arrêtée. Claude
   rédige un premier tableau d'après les règles d'acoustique connues,
   marqué « à valider à l'oreille », relu par le mainteneur.
3. **« Risque » plutôt que « force »** : la force d'un larsen dépend de la
   taille de la boucle (plus on la referme, plus elle monte). On parle donc de
   **risque faible / moyen / élevé**. Définition pratique : plus la fréquence
   se met à « chanter » tôt, à volume bas, plus le risque est élevé.
4. **Place dans l'interface** :
   - la carte « **Ma salle** » reste sur l'accueil, sous « Bienvenue dans
     InspireAir » : elle ouvre la fonction complète (nouveau profil,
     questionnaire, mesure) ;
   - un bouton « **Mes salles** » s'ajoute dans le panneau latéral,
     **au-dessus de « Mes tranches »** : il n'ouvre que les salles
     enregistrées par l'utilisateur.

## Décisions du lot E (revue Mistral n° 3, séance du 12 décembre 2026)

1. **Une seule fréquence à risque élevé** : la règle reste (risque élevé =
   2 points → salle **moyenne**). « Difficile » garde son sens : beaucoup de
   problèmes à la fois. En contrepartie, **toute fréquence à risque élevé
   s'affiche en tête de liste, en rouge**, avec la mention « chante dès un
   volume bas » : l'indicateur résume la salle, la liste dit où est le danger.
2. **Estimation contre mesure** :
   - la **mesure remplace l'estimation** : c'est elle qui donne l'indicateur,
     les fréquences à surveiller et la base des suggestions ;
   - l'estimation reste visible **en note** (« Estimé avant mesure :
     difficile — Mesuré : moyenne ») : le novice apprend à lire une salle ;
   - sans mesure, le profil affiche l'estimation avec « **Estimation — à
     confirmer par une mesure** » et ne propose **aucune correction à
     envoyer** : on ne touche pas la console sur une supposition.
3. **Sortie générale : règle des 2 micros** :
   - une fréquence retrouvée sur **au moins 2 micros** devient une
     « fréquence de salle » ; « même fréquence » = moins d'un tiers d'octave
     d'écart (environ ±12 %, ex. 250 et 280 Hz) ;
   - une fréquence de salle se corrige **une seule fois**, sur l'EQ de la
     sortie générale, jamais en plus sur chaque micro (pas de double creux) ;
   - les fréquences notées « de salle » à la main sont aussi candidates ;
   - toujours une proposition, jamais un envoi automatique ;
   - **la règle est expliquée à l'écran** : petite icône « ? » à côté des
     fréquences de salle, qui ouvre une mini-fenêtre d'information (demande
     du mainteneur).
4. **Les 4 bandes sont prises : quelle bande utiliser ?** Règle en deux
   temps, validée par le mainteneur (« le genre de compromis où l'on trouve
   la justesse à l'oreille ») :
   1. **une bande travaille déjà près de la fréquence** (moins d'un tiers
      d'octave) → on la **modifie** au lieu de sacrifier : si elle creuse,
      creuser un peu plus et plus étroit ; si elle renforce, c'est sans doute
      elle qui nourrit le larsen → réduire le renfort ou le changer en creux ;
   2. **sinon**, sacrifier la bande au **gain le plus faible** (celle qui
      agit le moins sur le son).

   Dans les deux cas : courbe **avant / après** côte à côte, changement dit
   en clair (« La bande 2 (+1 dB à 800 Hz, effet léger) devient un creux de
   −6 dB à 270 Hz ») ; **en mode Pro, choix d'une autre bande possible** ;
   rien ne part sans accord, « Annuler » reste possible.
5. **Pendant une mesure** :
   1. « Pousser », « Kit » et « Annuler » sont **grisés** (bulle : « Mesure
      en cours — terminez-la d'abord ») ; une **bannière** rappelle la mesure
      en cours, avec « Terminer la mesure » toujours à portée ;
   2. X-Air Edit reste libre (on ne peut pas le bloquer), mais l'utilisateur
      est prévenu : « Terminer la mesure » remet les tranches comme avant la
      mesure, en remplaçant un réglage fait entre-temps dans X-Air Edit ;
   3. **mesure inachevée** (plantage, coupure, ordinateur éteint) : au
      lancement suivant, InspireAir la **détecte** et propose aussitôt de
      remettre les tranches comme avant — sinon elles resteraient à neutre
      (sans HPF ni EQ) juste avant un concert. L'état « mesure en cours » est
      donc **écrit sur disque** dès « Préparer la mesure ».
6. **Retour aux (17-18) dans une mesure** : mesurable (il a un EQ), mais
   **décoché par défaut** comme les fûts (souvent une source en ligne :
   clavier, lecteur) ; mention dans la liste : « Retour aux : seul l'EQ est
   remis à neutre (pas de HPF, gate ni compresseur sur cette tranche) ».
7. **Format du fichier de profil** : YAML lisible et modifiable à la main,
   comme les presets, avec un **numéro de format** (`format: 1`) pour que
   les stades suivants ajoutent des informations sans jamais perdre ni
   convertir un profil existant ; noms de champs **neutres (anglais)** dans
   le fichier, comme les presets ; anciennes versions rangées à côté,
   datées. Esquisse (champs en français pour la lecture) :

   ```yaml
   format: 1
   salle: Salle des fêtes de X
   notes: Scène étroite, façade très proche des micros.
   estimation:
     indicateur: difficile
   mesure:
     date: 2026-12-20
     frequences:
       - {frequence: 270, risque: élevé, micro: 1}
       - {frequence: 3100, risque: moyen, portee: salle}
   ```

**Lot E terminé** : les 7 questions de la revue de Mistral sont tranchées.
Reste avant le code : le tableau des plages « probables » du questionnaire
(brouillon de Claude, à valider à l'oreille). Relecture de cette section
proposée par Mistral.
