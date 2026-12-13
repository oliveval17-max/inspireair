# Basse, guitares, rototoms, clavier « Standard » : calcul (à valider)

> Même méthode que la batterie (centre logarithmique des plages publiées,
> gains modérés). Sources de plus en plus maigres pour certains instruments :
> chaque tableau dit ce qui est **solide** et ce qui est **fragile**.
> Sur la XR18, les bandes 1 et 4 peuvent aussi être un **filtre coupe-bas
> (LCut)** ou **coupe-haut (HCut)** : utile pour le clavier (retour aux, sans
> HPF) et pour couper le « grésillement » des simulations d'ampli.

## Basse — DI via Zoom B1on, simulation d'ampli (tranche 1)

| Bande | Sources | Proposé |
|---|---|---|
| HPF | rien d'utile sous 30-40 Hz | **35 Hz** |
| Plénitude | 80-200 Hz | **126 Hz +2**, Q 1,4 (au-dessus du punch de la grosse caisse à 69 Hz : chacun sa place) |
| Boue | 200-400 Hz | **280 Hz −3**, Q 1,6 |
| Grognement / définition | 700 Hz-1 kHz | **840 Hz +2**, Q 1,4 |
| Haut | rien d'utile au-dessus de ~5 kHz | **coupe-haut (HCut) 5 kHz** |
| Compresseur | ratio 2:1 à 4:1 | **3:1**, attaque 10 ms, relâche 150 ms (temps à l'oreille) |

Solide.

## Guitares — DI via Zoom G1X on, simulation d'ampli et de baffle (12-13)

Plages : coupe-bas 80-125 Hz ; boue 200-400 Hz ; zone dure 2,5-4 kHz
(rythmique) qui est aussi la zone de présence d'un solo (lead) ; coupe-haut
6,3-7,5 kHz pour un son saturé, jusqu'à 12 kHz pour un son clair ; la
rythmique laisse le haut à la lead.

| Bande | Rythmique (12) | Lead (13) |
|---|---|---|
| HPF | 100 Hz | 100 Hz |
| Bande 1 (PEQ) | 280 Hz −3, Q 1,6 | 280 Hz −3, Q 1,6 |
| Bande 2 (PEQ) | 3,2 kHz **−2**, Q 2 (laisse la place) | 3,2 kHz **+2**, Q 1,4 (présence du solo) |
| Bande 3 | 0 dB (neutre) | 0 dB (neutre) |
| Bande 4 (HCut) | **6,9 kHz** | **9,5 kHz** |
| Compresseur | coupé (la simulation compresse déjà) | coupé |

Solide pour les filtres et la boue ; la répartition rythmique / lead est une
règle de mixage courante, à confirmer à l'oreille.

## Rototoms — t.bone CD 55 (tranche 2) — **fragile**

Aucune source sérieuse sur les rototoms en live. Hypothèse : des toms plus
petits et plus aigus → on part de la règle des toms aigus, décalée vers le
haut du corps (120-200 Hz).

| Bande | Proposé |
|---|---|
| HPF | 80 Hz |
| Corps | 155 Hz +2, Q 1,8 |
| Carton | 490 Hz −3, Q 1,8 |
| Attaque | 3,5 kHz +2, Q 1,4 |
| Haut | 0 dB (le CD 55 s'arrête à 12 kHz) |
| Gate / compresseur | comme les toms |

## Clavier — jacks sur le retour aux 17-18 (EQ seulement)

Pas de HPF ni de compresseur sur ce retour : le coupe-bas se fait avec la
bande 1 réglée en **LCut**. Plages : coupe-bas 100-200 Hz en groupe (la basse
tient le grave) ; « carton » du piano 200-315 Hz ; creux léger 2-4 kHz pour
laisser la présence aux voix.

| Bande | Proposé |
|---|---|
| Bande 1 (LCut) | **140 Hz** |
| Bande 2 (PEQ) | **250 Hz −3**, Q 1,4 |
| Bande 3 (PEQ) | **2,8 kHz −2**, Q 1,4 |
| Bande 4 | 0 dB (neutre) |

Solide pour un clavier « d'accompagnement » dans un groupe. Un clavier en
solo (piano seul) demanderait l'inverse : plus de grave et de brillance.

## Sources

Basse : Ledger Note, Produce Like A Pro, Gear4music, Violet Recording,
iZotope, ProSoundWeb, Yamaha (EQ, compression de basse).
Guitares : Line 6 et The Fretboard (forums d'utilisateurs de simulateurs),
Beat Kitchen, Sound On Sound, Premier Guitar, Mastering.com, Riffhard,
Guitar World, QSC, Sweetwater.
Clavier : QSC, Yamaha (EQ, guide Tips & Tricks), Beat Kitchen.
Rototoms : par analogie avec les toms (docs/batterie-standard-calcul.md).
