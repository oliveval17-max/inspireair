# Identité visuelle d'InspireAir — concepts d'icône

Trois concepts d'icône d'application en SVG, dessinés avec les principes actés
dans `docs/ROADMAP.md` (section GUI) : thème sombre, rendu « pro », aucune
représentation littérale d'instrument, lisibilité de 16 px à 512 px, un seul
accent coloré (bleu azur — la couleur de l'air).

## Concept A — `icon-concept-a-fader.svg` : « La tranche qui respire »

Un fader vertical (le geste central de la console) dont le curseur est propulsé
par trois courbes de souffle. Littéral console + souffle explicite.

## Concept B — `icon-concept-b-onde.svg` : « L'onde inspirée »

Une onde sonore (dégradé rose → violet → azur) traversée par un halo d'air,
avec deux échos de souffle au-dessus et en dessous. Le plus abstrait, le plus
« applis modernes ».

## Concept C — `icon-concept-c-knob.svg` : « Le knob d'air »

Un knob (rotary d'EQ) dont l'anneau est partiellement allumé et qui « expire »
deux courbes d'air. Compact, très lisible en petit.

## Concept D — `icon-concept-d-autoreverse.svg` : « Autoreverse »

Le symbole « autoreverse » des platines cassettes années 80 (doubles chevrons
◀◀ / ▶▶) — qui signifie littéralement **inspirer / expirer**, la tagline du
projet — avec une onde sonore qui traverse le symbole. Clin d'œil musical
nostalgique, lisible en petit.

## Concept E — `icon-concept-e-demi-fleches.svg` : « Demi-flèches »

Le **vrai** symbole autoreverse des platines cassettes : deux flèches
horizontales entrelacées — la flèche du haut avec sa demi-pointe supérieure
pointant à droite (inspirer), celle du bas avec sa demi-pointe inférieure
pointant à gauche (expirer). Idée de l'utilisateur.

## Concept F — `icon-concept-f-composition.svg` : « La composition »

Le **mix proposé par l'utilisateur** : le fader du concept A (curseur dans le
tiers supérieur), l'onde sinusoïdale du concept B traversant l'échelle au
milieu, et les demi-flèches autoreverse du concept E juste en dessous. Les trois
motifs racontent ensemble : le geste (fader), le son (onde), le souffle
(inspirer/expirer).

---

## Choix et itérations

Les cinq sont des **candidats** : on choisit, on ajuste (couleurs, courbes,
épaisseurs) puis l'élu deviendra `inspireair-icon.svg` (base de l'icône
d'application et du filigrane de la fenêtre principale).

### Aperçu PNG (pour visualiser sur mobile)

Chaque concept a son rendu PNG 512×512 du même nom (`.png`), affiché comme une
vraie image par GitHub même sur smartphone. Les SVG restent la source de vérité
(modifiables au quart de degré).

**Note sur les coins** : les PNG d'icône ont les coins **transparentes**
(comportement normal d'une icône d'application) — GitHub les affiche donc sur
le fond gris de sa page. `icon-concept-f-composition-preview.png` est la
version posée sur fond sombre (le fond réel de la future GUI), pour juger
l'icône dans son cadre.
