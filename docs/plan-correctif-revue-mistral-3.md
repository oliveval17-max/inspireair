# Plan correctif — 3ᵉ revue de Mistral (12 décembre 2026)

> Statut : **lots B et A faits** (PR #31, #32), **lots C et D faits**
> (sauf C6 et D4, volontairement reportés). **Lot E tranché** le 12/12/2026 :
> décisions dans `conception-ma-salle-stade-1.md`.
>
> Statut d'origine : plan uniquement, aucun code. Chaque point a été revérifié par
> Claude sur `main` (commit 4612c74) avant d'entrer dans ce plan.
> Méthode pour chaque correction : d'abord un test qui **échoue** et prouve
> le défaut, puis la correction, puis la suite complète.

## Verdict de la revue

Le socle est jugé solide : garde-fous réels et testés, codecs cohérents,
CI exemplaire. La mécanique de traduction est saine. Aucun défaut bloquant
pour l'usage actuel. Les défauts relevés sont des **trous de robustesse**,
surtout dans la CLI et dans des cas rares.

## Lot A — Robustesse (une PR, petite, priorité haute)

| # | Défaut (vérifié) | Correction prévue |
|---|---|---|
| A1 | CLI : fichier absent ou YAML cassé → message technique brut (« traceback ») au lieu d'un message clair. | Ajouter `OSError` et `yaml.YAMLError` au filet de `cli.main()`. Tests : fichier absent, YAML cassé. |
| A2 | GUI : si la console tombe juste **après** un envoi réussi, la relecture des noms échoue hors du filet : aucun message, la fenêtre reste sur « Envoi… ». | Mettre la relecture des noms dans le filet (son échec ne doit pas annuler le succès de l'envoi : message discret « noms non relus »). Test avec une fausse console qui tombe après l'envoi. |
| A3 | Une valeur de type d'EQ inattendue venant de la console fait planter Aspirer/Comparer (erreur non rattrapée). | Décodage protégé : valeur hors liste → erreur claire « type d'EQ inconnu reçu de la console ». Test. **Défense en profondeur** (remarque de Mistral) : le filet des gestes de la GUI (`ConsoleController._gesture`) reçoit en dernier recours une prise générale, qui émet toujours un message d'échec : aucune erreur imprévue ne doit laisser la fenêtre sans réponse. |
| A4 | Un fichier de kit (CLI) peut viser les canaux 17 **et** 18, qui sont la même tranche (retour aux) : le second envoi et sa sauvegarde écrasent le premier. | `plan_kit` refuse deux canaux qui partagent la même adresse console (comparer le préfixe OSC, pas le numéro). Test. |
| A5 | Le mot « jauge » (banni) est encore sur la carte « Ma salle » de l'accueil. | Reformuler la carte, sans « jauge » (texte proposé au mainteneur), puis **relancer `scripts/traductions.sh`** pour que les fichiers de langue ne gardent pas l'ancien texte. |

## Lot B — Version 0.1.2 (décision du mainteneur requise) — **le plus urgent**

Le changement de licence (MIT → GPL v3) a eu lieu **sans changer le numéro
de version** : NOTICE dit que « 0.1.1 » était sous MIT, alors que le code
actuel, toujours numéroté 0.1.1, est sous GPL. Ambiguïté juridique et
technique (l'historique d'annulation parle aussi de « versions ≤ 0.1.1 »).

- Passer à **0.1.2** (`pyproject.toml`, `__init__.py`).
- NOTICE : « 0.1.1 et avant : MIT ; à partir de 0.1.2 : GPL v3 ».
- Commentaire d'historique d'annulation : même seuil, sans ambiguïté.
- **Urgence (précision de Mistral)** : `install.sh` réinstalle depuis `main`
  (`pipx install --force`). Tant que le numéro reste 0.1.1, chaque
  utilisateur qui relance l'installateur reçoit du code GPL sous un numéro
  qui désigne aussi la version MIT. À faire **avant toute autre diffusion**.

## Lot C — Petites incohérences (une PR, priorité basse)

- C1. Pause de 15 ms inutile après le **dernier** message envoyé.
- C2. Comparer : 999,6 Hz s'affiche « 1000 Hz » au lieu de « 1 kHz ».
- C3. Vue détail : un preset **sans** HPF affiche « HPF : OFF » ; afficher
  « absent » comme pour le gate et le compresseur.
- C4. Kit : une paire stéréo posée **3 fois ou plus** donne silencieusement le
  côté D au 3ᵉ canal → refuser avec un message clair. Posée une fois = côté G
  (assumé) ; deux fois = G puis D (comportement voulu des kits livrés, cf.
  `test_kit_une_ligne_par_canal_noms_figes`) : inchangés.
- C5. Raccourci du menu : chemin mieux protégé (guillemets, caractères
  spéciaux) ; droits de fichier habituels.
- C6. (Plus tard) Le schéma accepte encore « Homme/Femme » en tessiture,
  pour les anciens fichiers : à retirer lors d'une future version.

## Lot D — Traductions (réserves mineures)

- D1. Test de pseudo-traduction : reconnaître aussi les paires **L/R**, pas
  seulement G/D.
- D2. Test : resserrer la tolérance « sous-chaîne d'une donnée », qui pourrait
  laisser passer un oubli.
- D3. Guide du traducteur : dire clairement qu'**aucune langue n'est encore
  traduite**, donc que `INSPIREAIR_LANG=en` reste en français pour l'instant.
- D4. Le jour où un `.qm` existera : contrôle en CI que les fichiers compilés
  sont à jour.
- D5. Dès maintenant : contrôle en CI que les fichiers `.ts` sont **à jour
  avec le code** (relancer `scripts/traductions.sh` et échouer si quelque
  chose change). Ainsi, un oubli comme celui signalé pour A5 est détecté
  automatiquement. Le job CI **appelle le script lui-même** (mêmes options
  `-locations none -no-obsolete`), puis compare avec `git diff --exit-code`
  sur les seuls `.ts` — sinon l'outil réécrit des attributs sans rapport et
  la CI échoue à tort.

## Lot E — « Ma salle » : décisions à prendre ensemble AVANT le code

Mistral relève des trous de conception justes. À trancher avec le mainteneur
(rien n'est décidé ici) :

1. **Indicateur et fréquence unique à risque élevé.** Avec la règle actuelle,
   une seule fréquence à risque élevé compte 2 → « moyenne ». Faut-il aller
   plus loin : « difficile » si elle chante dès un volume bas ?
2. **Estimation contre mesure.** Proposition : la mesure **remplace**
   l'estimation dans le profil ; l'estimation reste visible comme note
   (« estimé : difficile, mesuré : moyenne »).
3. **Quand proposer l'EQ de la sortie générale ?** Proposition : une même
   fréquence retrouvée sur **au moins 2 micros** = fréquence « de salle ».
4. **Quelle bande du preset sacrifier** quand les 4 sont prises (c'est le cas
   principal : le kit Rock punchy utilise ses 4 bandes) ? Règle à définir,
   par exemple la bande au gain le plus faible, ou celle dont la fréquence est
   la plus proche de la fréquence à couper (on la transforme en creux).
5. **Pousser pendant la mesure.** Proposition : « Pousser » et « Kit »
   désactivés entre « Préparer » et « Terminer la mesure », pour que la
   restauration reste sans ambiguïté.
6. **Retour aux (17-18).** S'il est coché pour la mesure, montrer qu'il n'a
   ni HPF, ni gate, ni compresseur à neutraliser.
7. **Format du fichier de profil** fixé dès le stade 1 (fréquence, risque,
   portée, notes) avec un **numéro de version interne**, pour qu'« Affiner »
   et les futures évolutions ne demandent pas de migration.

## Ordre proposé (révisé après les précisions de Mistral)

1. **Lot B** d'abord (après accord sur le numéro 0.1.2), puis **Lot A**.
2. **Lots C et D** ensemble, quand ça arrange.
3. **Lot E** en séance de conception, avant le premier code de « Ma salle ».
   Mistral propose de relire la section amendée de
   `conception-ma-salle-stade-1.md` une fois les décisions prises.

## Relecture du plan par Mistral

Plan jugé fidèle, complet et bien découpé ; ordre B → A → C+D → E validé.
Précisions intégrées ci-dessus : A3 (défense en profondeur), C4 (seuil de
3 poses), D5 (mêmes options que le script).

## Offres de Mistral

- Tests d'échec minimaux pour A1 à A4 : Claude écrit les siens d'abord
  (méthode habituelle), puis les compare à ceux de Mistral s'il les fournit.
- Relecture de la conception « Ma salle » amendée (lot E).
