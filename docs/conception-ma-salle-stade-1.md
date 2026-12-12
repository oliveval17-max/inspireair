# « Ma salle » — stade 1 : synthèse de conception

> Statut : **à relire par le mainteneur**. Aucune ligne de code avant sa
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
4. L'utilisateur saisit, pour chaque micro : la **fréquence** et sa force
   (léger / net / fort). Il peut aussi noter des fréquences « de salle »,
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

## Questions ouvertes pour le mainteneur

1. **Calcul de l'indicateur** : à partir de quoi décide-t-on « facile /
   moyenne / difficile » ? Proposition : le nombre de fréquences notées et
   leur force, plus les réponses au questionnaire tant qu'il n'y a pas de
   mesure.
2. **Plages « probables » du questionnaire** : tableau de correspondance à
   écrire ensemble (votre vécu de terrain + règles d'acoustique connues).
3. **Force du larsen** : trois niveaux (léger / net / fort), est-ce assez ?
4. **Place dans l'interface** : une page « Ma salle » à part, ouverte depuis
   l'accueil, ou une entrée dans le panneau latéral, comme « Mes tranches » ?
