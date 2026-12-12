# « Ma salle » — tableau du questionnaire (brouillon à valider à l'oreille)

> Statut : **brouillon de Claude, à relire et corriger par le mainteneur**.
> Aucune ligne de code avant validation. Une fois validé, ce tableau sera
> rangé dans un fichier de données (affinable sans toucher au code).

## Ce que disent les données publiées (recherche du 12 décembre 2026)

Chaque matériau a un **coefficient d'absorption** par bande de fréquences :
0 = il renvoie tout le son, 1 = il absorbe tout. Valeurs typiques relevées
(125 Hz → 4 kHz) :

| Matériau | 125 Hz | 500 Hz | 2 kHz | 4 kHz | Ce que ça veut dire |
|---|---|---|---|---|---|
| Béton brut | 0,02 | 0,03 | 0,04 | 0,07 | renvoie **tout**, graves comme aigus |
| Brique, carrelage, marbre | 0,01-0,03 | 0,01-0,03 | 0,02-0,05 | 0,02-0,07 | idem |
| Vitre | 0,35 | 0,18 | 0,07 | 0,04 | absorbe un peu les graves, **renvoie les aigus** |
| Plâtre sur ossature | 0,30 | 0,10 | 0,04 | 0,05 | absorbe un peu les graves, renvoie le reste |
| Lambris bois | 0,27 | 0,22 | 0,10 | 0,07 | un peu plus doux |
| Moquette sur béton | 0,02-0,08 | 0,14-0,60 | 0,60-0,72 | 0,65 | **mange les aigus**, pas les graves |
| Rideaux épais | 0,15-0,30 | 0,55-0,65 | 0,59-0,70 | 0,71 | idem, un peu de médiums |
| Public (salle pleine) | 0,40 | 0,80 | 0,90 | 0,85 | absorbe beaucoup, **surtout médiums et aigus** |

### Matériaux de plafond et de cloison courants en France (ajout du 12/12, soir)

Demande du mainteneur : son studio est traité en Knauf Organic Twin
(Heradesign), et beaucoup de salles communales ont des plafonds en Knauf
Organic simple.

| Produit (fiche fabricant) | 125 Hz | 250 Hz | 500 Hz | 1 kHz | 2 kHz | 4 kHz | αw |
|---|---|---|---|---|---|---|---|
| Heradesign Fine 25 mm, posé sans vide ni isolant | 0,05 | 0,15 | 0,30-0,35 | 0,85-0,95 | 0,75-0,80 | 0,80 | 0,40-0,50 |
| Heradesign Fine 25 mm, avec 100 mm d'isolant derrière | 0,15 | 0,55 | 0,90 | 0,60 | 0,70 | 0,70 | 0,70 |
| Knauf Organic (simple) | — | — | — | — | — | — | 0,75 |
| Knauf Organic Minéral / Twin (laine de bois + laine minérale) | — | — | — | — | — | — | > 0,85 |
| Plaque de plâtre **perforée** (Gyptone, Prégybel), plénum 200 mm | — | — | — | — | — | — | 0,45-0,75 |
| Plaque de plâtre **pleine**, même « phonique » (Placo Phonique, Siniat Solidroc, Prégyplac dB) | ~0,30 | ~0,15 | ~0,10 | ~0,05 | ~0,04 | ~0,05 | faible |

Ce qu'il faut en retenir :

- **La laine de bois (Organic, Heradesign) absorbe surtout à partir de
  500 Hz - 1 kHz** ; dans les graves (125-250 Hz) elle absorbe peu, **sauf
  si un isolant ou un vide d'air est posé derrière**. Une salle des fêtes
  avec plafond Organic a donc des médiums et des aigus maîtrisés, mais des
  **graves qui peuvent encore traîner**.
- **Le Twin / Minéral** (âme en laine minérale) absorbe nettement mieux
  (αw supérieur à 0,85).
- **Piège de vocabulaire** : le placo « phonique » (Placo Phonique, Solidroc,
  Prégyplac dB) sert à **isoler** entre deux pièces (bloquer le bruit du
  voisin), **pas à absorber** dans la salle. À l'intérieur, il renvoie le son
  comme un plâtre ordinaire. Seules les plaques **perforées** (avec laine
  derrière) absorbent.
- **Vocabulaire pour l'interface** : « isoler » = empêcher le son de
  passer d'une pièce à l'autre (masse, étanchéité) ; « corriger
  l'acoustique » = maîtriser les réflexions dans la salle (absorption).
  « Insonoriser » est ambigu en français : à éviter dans InspireAir. Un même
  produit peut aider aux deux (ex. Heradesign avec isolant derrière,
  atténuation annoncée jusqu'à 55 dB) ; le placo phonique, lui, ne fait que
  le premier.
- Les valeurs dépendent beaucoup de la **pose** (vide, isolant, plénum) :
  le questionnaire reste une estimation.

Conséquences utiles pour InspireAir :

1. **Les surfaces dures (béton, carrelage, tôle, verre) n'absorbent presque
   rien** : la salle « traîne » sur toutes les fréquences.
2. **Ce qui absorbe (moquette, rideaux, public) agit surtout sur les
   médiums et les aigus**, presque pas sur les graves : dans une salle
   traitée ou pleine, **les graves restent le problème**.
3. **Salle vide / salle pleine** : confirmé par les chiffres — le public
   absorbe fortement à partir de 500 Hz.
4. **Petites salles** : en dessous d'environ 200 Hz (salles de moins de
   300 m³), le son n'est plus « diffus » : certaines fréquences graves
   précises résonnent (modes de la pièce). Leur fréquence se **calcule** à
   partir des dimensions : **f ≈ 172 / dimension en mètres** (puis ×2, ×3…).
   Exemple : plafond à 2,5 m → 69, 138, 206 Hz.
5. **Le larsen n'a pas de fréquence universelle** : il dépend du micro, de
   l'enceinte, de la salle et de la position (une même salle peut renforcer
   une fréquence de ±12 dB d'un endroit à l'autre). D'où l'importance de la
   vraie mesure : le questionnaire ne peut donner que des **zones probables**.

## Le tableau proposé

Chaque réponse ajoute des **points de difficulté** et des **zones à
surveiller**. Légende de la colonne « Fondé sur » : **D** = données publiées
ci-dessus ; **T** = expérience terrain, **à valider à l'oreille**.

| Question | Réponse | Points | Zones à surveiller | Fondé sur |
|---|---|---|---|---|
| Murs | Béton, brique, pierre | +2 | graves et bas-médiums qui traînent (125-500 Hz), aigus durs | D |
| | Tôle (hangar) | +2 | tout traîne ; souvent grande hauteur ; résonances de structure possibles | D (réflexion), T (résonances) |
| | Plâtre / placo (plein, même « phonique ») | +1 | médiums et aigus renvoyés | D |
| | Bois, lambris | 0 | — | D |
| Plafond (matériau) | Dalles en laine de bois (Knauf Organic, Heradesign) | −1 | (médiums-aigus absorbés ; graves 125-250 Hz peuvent rester) | D |
| | Laine de bois + laine minérale (Organic Twin / Minéral) | −2 | (absorption forte, y compris un peu de graves) | D |
| | Plâtre perforé (Gyptone, Prégybel) | −1 | (médiums-aigus absorbés) | D |
| | Plâtre plein, même « phonique » | +1 | médiums et aigus renvoyés | D |
| | Béton, tôle apparente | +2 | tout est renvoyé | D |
| Plafond (hauteur) | Bas (moins de 3 m) | +1 | résonances graves calculées depuis la hauteur (ex. 2,5 m → 69, 138, 206 Hz) | D |
| | Haut (plus de 5 m) | +1 | réverbération longue | D |
| | Moyen | 0 | — | |
| Vitres | Beaucoup | +1 | aigus durs (2-4 kHz) | D |
| | Peu | 0 | — | |
| Sol | Carrelage, béton | +1 | tout est renvoyé | D |
| | Parquet | 0 | — | D |
| | Moquette | −1 | (les aigus sont absorbés) | D |
| Habillage | Salle nue | +1 | — | D |
| | Meublée | 0 | — | |
| | Rideaux épais | −1 | (médiums-aigus absorbés ; les graves restent) | D |
| Taille | Bar, petite salle | +1 | résonances graves (80-250 Hz) | D |
| | Moyenne | 0 | — | |
| | Grande salle | +1 | réverbération longue | D |
| Scène | Étroite, façade proche des micros | +2 | larsen des voix, zone fréquente 1-3 kHz | T |
| | Confortable | 0 | — | |

**Indicateur estimé** (somme des points) — seuils proposés, à ajuster :
0 à 2 → facile ; 3 à 5 → moyenne ; 6 et plus → difficile.

**Zones affichées** : la réunion des zones des réponses, rangées par nombre
de réponses qui y mènent (la plus citée en premier).

## Une idée en plus (à discuter) : les dimensions

Question facultative, plutôt pour le mode Pro : « longueur, largeur, hauteur
approximatives ». InspireAir **calcule** alors les résonances graves
probables (f ≈ 172 / dimension, et multiples, jusqu'à ~250 Hz) au lieu
d'une plage vague. C'est la partie la plus solide scientifiquement du
questionnaire.

## Questions pour le mainteneur

1. Les **points** et les **seuils** te semblent-ils refléter ton vécu ?
2. La **tôle** : quelles fréquences entends-tu « chanter » dans les hangars ?
3. Les **salles des fêtes** typiques : où ça bourdonne, d'expérience ?
4. La **scène étroite** : la zone 1-3 kHz pour les voix, juste ?
5. La question des **dimensions** : utile, ou trop technique ?

## Sources

- Coefficients d'absorption : akustik.ua (béton, rideaux), base de données
  de pyroomacoustics (carrelage, moquettes, vitre 3 mm), cours EELE 217 de
  Montana State University (vitre, plâtre, public), sengpielaudio (sols,
  sièges), Wikipedia « Absorption (acoustics) ».
- Modes de pièce et fréquence de Schroeder : Wikipedia « Room modes » et
  « Room acoustics », cours d'acoustique de l'université de Trieste,
  Institute of Acoustics (petites salles de musique, 2025).
- Larsen : Shure, « Feedback: Fact and Fiction » et « How to control
  feedback in a sound system ».
- Bâtiments métalliques : Metal Architecture, Commercial Acoustics.
- Laine de bois : fiche technique Knauf Ceiling Solutions « HERADESIGN Fine »,
  documentation Heradesign (eboss.co.nz), fiches produits Knauf France
  (Organic, Organic Minéral), Batiproduits (Organic).
- Plâtre : fiches Placo (Gyptone Line, Quattro), Batiproduits (Siniat
  Prégybel, Solidroc, Prégyplac dB).
