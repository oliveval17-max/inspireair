# Batterie « Standard » : calcul des courbes (à valider, puis à l'oreille)

> **Validé à l'oreille le 24/12/2026** au studio MVM : toutes les courbes d'EQ
> ci-dessous ont été gardées telles quelles. Seuls des seuils de gate et de
> compresseur ont été retouchés (toms 13, 14, 16 et charley). Détail dans
> `seance-batterie-2026-12-24.md`.

> Méthode validée par le mainteneur (13/12/2026) : pour chaque bande, plage
> donnée par plusieurs sources ; fréquence au **centre logarithmique** de la
> plage (√(basse × haute)) ; **gains modérés** ; compensation des micros
> (docs/studio-mvm-micros-et-voix.md). Les gates et compresseurs actuels sont
> gardés, sauf mention : les sources en disent peu.

## Grosse caisse — EV PL33 (tranche 3)

| Bande | Sources | Actuel | Proposé |
|---|---|---|---|
| HPF | (grave utile jusqu'à ~40 Hz) | 30 Hz | **30 Hz** (inchangé) |
| Punch | 60-80 Hz | 55 Hz +4 | **69 Hz +3**, Q 2 |
| Carton | 400-600 Hz | 350 Hz −5 | **490 Hz −4**, Q 1,6 |
| Attaque | 2,5-5 kHz | 3,2 kHz +4 | **3,5 kHz +2**, Q 1,2 |
| Aigus | — (le PL33 s'arrête à 10 kHz) | 10 kHz +2 | **inactive** |

## Caisse claire — Shure SM57 (tranche 8)

| Bande | Sources | Actuel | Proposé |
|---|---|---|---|
| HPF | 80-200 Hz | 100 Hz | **125 Hz** |
| Corps | 150-250 Hz | 200 Hz +3,5 | **190 Hz +2**, Q 2 |
| Carton | 300-500 Hz | 450 Hz −4 | **390 Hz −3**, Q 2 |
| Attaque | 2-3,5 kHz | 3,5 kHz +4 | **2,6 kHz +1,5**, Q 1,8 (le SM57 a déjà sa bosse de présence) |
| Aigus | — | 8 kHz +2,5 | **inactive** (présence du SM57) |

## Toms — t.bone CD 55 (12, 13, 14) et BD 200 (16)

Plages : corps des toms aigus 100-200 Hz, des toms basses 70-100 Hz ;
carton 400-600 Hz (aigus), 300-500 Hz (basses) ; attaque 3-4 kHz (aigus),
2-3 kHz (basses) ; HPF 50-70 Hz.

| Réglage | Tom 12 (CD 55) | Tom 13 (CD 55) | Tom 14 (CD 55) | Tom 16 (BD 200) |
|---|---|---|---|---|
| HPF | 65 Hz | 60 Hz | 55 Hz | 50 Hz |
| Corps | 140 Hz +2 | 120 Hz +2 | 100 Hz +2 | 80 Hz +2 |
| Carton | 490 Hz −3 | 490 Hz −3 | 390 Hz −3 | 390 Hz −3 |
| Attaque | 3,5 kHz +2 | 3,5 kHz +2 | 2,4 kHz +1,5 | 2,4 kHz **+1** (bosse de présence du BD 200) |
| Aigus (actuel 5-7 kHz) | inactive | inactive | inactive | inactive |

Actuel : corps +4 dB, carton −4 dB, étagère aiguë +1,5 à +2 dB. Le CD 55
s'arrête à 12 kHz : pas d'« air » à chercher.

## Charley — t.bone SC 1000 (cellule du Rode M3) (tranche 9)

| Bande | Sources | Actuel | Proposé |
|---|---|---|---|
| HPF | 300-500 Hz | 200 Hz | **390 Hz** |
| Bas-médium | « clang » ~200 Hz, carton 300-600 Hz | 400 Hz −4 | **inactive** (le HPF s'en charge) |
| Présence | — | 2,5 kHz +2 | **inactive** |
| Brillance | 7-10 kHz (étagère douce) | étagère 8 kHz +3 | **étagère 8,4 kHz +2** |
| Compresseur | rien dans les sources | 2,5:1 | **coupé** |

## Overheads — Rode M3 (tranches 10-11)

| Bande | Sources | Actuel | Proposé |
|---|---|---|---|
| HPF | grondement sous 200 Hz | 150 Hz | **150 Hz** (inchangé ; le M3 descend déjà) |
| Boue | 300-700 Hz | 500 Hz −3 | **460 Hz −3**, Q 1,6 |
| Attaque | 1-3 kHz | 4 kHz +1,5 | **1,7 kHz +1**, Q 1,2 |
| Air | 10-20 kHz | étagère 12 kHz +3 | **étagère 14 kHz +2** |

## Sources

iZotope (EQ cheat sheet, mixer le charley, égaliser une batterie),
eMastered (toms, charley, batterie), ProSoundWeb (toms), zZounds (toms),
Music Guy Mixing (toms en live), Guitar Center (EQ cheat sheet), « For
Dummies » (repères), Yamaha (EQ), FOH Online ; fiches micros : voir
docs/studio-mvm-micros-et-voix.md.
