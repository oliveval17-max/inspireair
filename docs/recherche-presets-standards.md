# Presets « standards » : ce que disent les sources (recherche du 12 décembre 2026)

> Statut : **recherche et brouillons, à valider à l'oreille** par le
> mainteneur ; décisions de nommage prises le 12/12/2026 (voir plus bas). Aucun preset n'est ajouté à la bibliothèque avant validation.
> Les chiffres sont des **points de départ** : toutes les sources le répètent,
> une même voix ou un même instrument sonne différemment d'un musicien, d'un
> micro et d'une salle à l'autre.

## Méthode

- Sources croisées : fabricants (Shure, Yamaha, Sennheiser), presse
  spécialisée (Sound On Sound, Premier Guitar, MusicRadar), revendeurs et
  formateurs (Sweetwater, Guitar Center, iZotope, Produce Like A Pro,
  « For Dummies »).
- On ne retient une plage que si **plusieurs sources indépendantes**
  convergent ; sinon elle est marquée **fragile**.
- Traduction sur la XR18 : **HPF + 4 bandes** (PEQ, ou étagère grave/aiguë
  sur les bandes 1 et 4). Si une source propose plus de 4 corrections, on
  garde les plus utiles en live (couper avant d'amplifier — règle unanime).
- Neutralité : ces brouillons sont des **points de départ « standard »**,
  pas un style. Le nom de style est à décider (voir questions).

## Ce qui fait consensus (toutes sources)

| Plage | Effet | Accord des sources |
|---|---|---|
| 20-80 Hz | puissance, grondement (souvent inutile hors grosse caisse, basse) | fort |
| 80-250 Hz | là où « tout se rejoint » ; trop = brouillon | fort |
| 200-500 Hz | boue, « carton » | fort |
| 450 Hz-1 kHz | son « nasal », « klaxon » (honk) | moyen |
| 2-5 kHz | clarté, présence ; trop = agressif | fort |
| 5-8 kHz | sifflantes (« s ») | fort |
| 8 kHz et + | air, brillance | fort |

Règles unanimes : **filtre passe-haut sur presque toutes les tranches** ;
**couper avant d'amplifier** ; amplifier avec parcimonie.

## 1. Voix lead (micro dynamique type Sennheiser e835 / Shure SM58)

Sources : un passe-haut vers 80 Hz pour une voix d'homme (Shure), un peu plus
haut pour une voix de femme ; boue 200-500 Hz ; présence 2,5-4,5 kHz ;
sifflantes 6-10 kHz ; air vers 10 kHz.

**Particularité e835** : le micro a déjà une **bosse de présence douce vers
4-5 kHz** et peu d'effet de proximité (Sennheiser, Sound On Sound). Donc :
ne pas ré-amplifier 4-5 kHz ; peu de correction de grave nécessaire.

| Réglage | Voix homme, e835 | Voix femme, e835 |
|---|---|---|
| HPF | 90 Hz | 120 Hz |
| Bande 1 (PEQ) | 250 Hz, −2 dB, Q 1,4 (boue) | 300 Hz, −2 dB, Q 1,4 |
| Bande 2 (PEQ) | 3 kHz, +1 dB, Q 1,4 (clarté, sous la bosse du micro) | 3 kHz, +1 dB, Q 1,4 |
| Bande 3 (PEQ) | 7,5 kHz, −2 dB, Q 3 (sifflantes) | 8 kHz, −2 dB, Q 3 |
| Bande 4 (étagère aiguë) | 10 kHz, +1 dB (air) | 10 kHz, +1 dB |
| Compresseur | 3:1, attaque 3 ms, relâche 250 ms, seuil à régler (réduction visée 3-6 dB) | idem |

Compresseur : Sound On Sound donne 2:1 à 5:1, attaque 1-3 ms, relâche
250-350 ms comme points de départ pour une voix.

## 2. Guitare acoustique en DI (capteur piézo)

Sources : le piézo sonne « nasal » et demande une **coupe profonde dans les
médiums** (Sound On Sound) ; le « quack » se trouve **entre 1 et 3 kHz**
(plusieurs sources) ; le piézo sonne aussi « carton » dans le bas-médium ;
le grave gonflé masque le reste → passe-haut (Premier Guitar) ; trop de
5 kHz rend le son métallique, cassant.

| Réglage | Brouillon |
|---|---|
| HPF | 100 Hz |
| Bande 1 (PEQ) | 250 Hz, −3 dB, Q 1 (carton) |
| Bande 2 (PEQ) | 1,5 kHz, −5 dB, Q 2 (quack — **à affiner à l'oreille entre 1 et 3 kHz**) |
| Bande 3 (PEQ) | 5 kHz, −1 dB, Q 2 (éviter le cassant) |
| Bande 4 (étagère aiguë) | 8 kHz, +2 dB (brillance) |
| Compresseur | 3:1, attaque 10 ms, relâche 150 ms (son très dynamique : Sound On Sound) |

## 3. Saxophone (micro)

Sources : **plénitude vers 120 Hz** pour les vents ; **1-2 kHz fait
« canarder » le sax**, à éviter ; passe-haut **sous 100 Hz** ; « honk »
450 Hz-1 kHz (fragile : sources génériques).

| Réglage | Brouillon |
|---|---|
| HPF | 90 Hz |
| Bande 1 (PEQ) | 150 Hz, +1 dB, Q 1 (corps) |
| Bande 2 (PEQ) | 600 Hz, −2 dB, Q 1,4 (honk — fragile) |
| Bande 3 (PEQ) | 1,5 kHz, −3 dB, Q 2 (canard) |
| Bande 4 (étagère aiguë) | 8 kHz, +1 dB |
| Compresseur | 2,5:1, attaque 10 ms, relâche 150 ms |

## 4. Trompette (micro) — **fragile**

Les sources sont **peu nombreuses et se contredisent** : certaines
proposent d'amplifier 3-8 kHz pour la brillance, d'autres de couper
2,5-4 kHz quand c'est agressif. La trompette est déjà très brillante et
puissante en live : on part sur des **coupes douces**, à valider en
répétition.

| Réglage | Brouillon |
|---|---|
| HPF | 150 Hz |
| Bande 1 (PEQ) | 250 Hz, −2 dB, Q 1 (boue) |
| Bande 2 (PEQ) | 1 kHz, −2 dB, Q 1,4 (nasal) |
| Bande 3 (PEQ) | 3 kHz, −2 dB, Q 2 (agressivité) |
| Bande 4 | inactive (à décider à l'oreille) |
| Compresseur | 2:1, attaque 10 ms, relâche 150 ms (léger) |

## Pas encore cherché

Basse électrique, guitare électrique, claviers, chœurs, voix parlée.

## Décisions du mainteneur (12 décembre 2026)

1. **Style « Standard »** (pas « Départ ») : c'est la base de la base
   d'InspireAir. La bibliothèque sera ensuite enrichie de vrais réglages
   venus d'amis musiciens (musette, pop, metal…), chacun avec un nom de style
   spécifique, à l'image de « Rock punchy ».
2. **Un preset par micro** pour les voix (on commence par l'e835).
3. **Guitare acoustique DI** : un seul preset, avec la note « quack à affiner
   entre 1 et 3 kHz ».
4. **Trompette** : reste en **brouillon** (hors bibliothèque) jusqu'à
   validation par un trompettiste.

## Sources

Shure (« EQ I.Q. », conseils de mixage pour lieux de culte), Sennheiser
(fiche e835), Sound On Sound (revue de la série Evolution, mixage de
guitares acoustiques en live, compression de voix), Yamaha (« Equalization »,
guide Tips & Tricks 2020), Sweetwater (« 8 Essential EQ Tips for Live
Sound »), Guitar Center (« EQ cheat sheet »), Premier Guitar (DI
acoustiques), MusicRadar (son électro-acoustique), Nail The Mix (quack
piézo), Lynda (égalisation des cuivres), « For Dummies » (repères
d'égalisation), Soundshock Audio (trompette).
