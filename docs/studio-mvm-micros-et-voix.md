# Studio MVM : micros, et calcul des voix « Standard »

> Statut : **recherche et propositions, à valider puis à corriger à
> l'oreille** en balance réelle. Aucun preset modifié avant validation.

## Plan de scène (XR18 « MVM », 13 décembre 2026)

| Tranche | Instrument | Micro / source |
|---|---|---|
| 1 | Basse | DI via Zoom B1on (multi-effets, simulation d'ampli) |
| 2 | Rototoms | t.bone CD 55 |
| 3 | Grosse caisse | Electro-Voice PL33 |
| 4 | Tom basse 16 | t.bone BD 200 |
| 5-7 | Toms 14, 13, 12 | t.bone CD 55 |
| 8 | Caisse claire | Shure SM57 |
| 9 | Charley | t.bone SC 1000 (même cellule que le Rode M3, d'après le mainteneur) |
| 10-11 | Overheads G / D | Rode M3 |
| 12-13 | Guitares rythmique et lead | DI via Zoom G1X on (multi-effets) |
| 14 | Lead Vox homme | Shure SM58S |
| 15 | Lead Vox femme | Sennheiser e945 |
| 16 | Chœurs | Shure SM58 |
| 17-18 | Clavier G / D | sortie jack stéréo 6,35 → deux jacks mono 6,35 sur le retour aux, **sans DI** (niveau ligne ; EQ seulement) |

## Ce que disent les fabricants (et ce que ça change)

| Micro | Données publiées | Conséquence pour le preset |
|---|---|---|
| **EV PL33** (grosse caisse) | 20 Hz-10 kHz ; voix « taillée » pour la grosse caisse, conçue pour demander peu ou pas d'EQ ; les graves montent quand on s'approche à moins de 15 cm | rien au-dessus de 10 kHz : **l'étagère aiguë à 10 kHz ne sert à rien** ; gains modérés |
| **t.bone CD 55** (toms 12-13-14, rototoms) | 50 Hz-12 kHz, cardioïde | rien sous 50 Hz ni au-dessus de 12 kHz : pas d'« air » à chercher |
| **t.bone BD 200** (tom 16) | 20 Hz-16 kHz ; **bosse de présence à partir de 3 kHz** ; renfort vers 100 Hz si le micro est loin (> 1 m) | l'attaque est déjà poussée par le micro : **moins de boost vers 3-5 kHz** |
| **Shure SM57** (caisse claire) | 40 Hz-15 kHz ; bosse de présence là où se trouve le « claquement » ; grave atténué (moins de grosse caisse) | **peu ou pas de boost dans les aigus** ; corps vers 150-250 Hz |
| **Rode M3** (overheads ; et charley via le t.bone SC 1000, même cellule) | 40 Hz-20 kHz ; environ −3 dB à 100 Hz et −10 dB à 40 Hz ; filtre interne 80 Hz | le micro coupe déjà un peu le grave : HPF console comme filet de sécurité |
| **Shure SM58** (voix homme, chœurs) | 50 Hz-15 kHz ; médiums « éclaircis », grave atténué ; **effet de proximité +6 à +10 dB vers 100 Hz** quand on chante collé | **HPF un peu plus haut** que pour l'e835 (qui a peu d'effet de proximité) |
| **Sennheiser e945** (voix femme) | 40 Hz-18 kHz, supercardioïde ; **présence +5 dB de 3 à 6 kHz**, pic secondaire à 10 kHz | plus brillant que l'e835 : **moins de boost de présence, pas d'étagère aiguë** |
| **Sennheiser e835** (référence) | 40 Hz-16 kHz ; présence douce vers 4-5 kHz ; peu d'effet de proximité | c'est la courbe vérifiée à l'oreille, gardée intacte |

## Les voix : calcul à partir de la courbe e835 (vérifiée à l'oreille)

Référence e835 homme : HPF 100 Hz ; 250 Hz −2 dB (Q 2,5) ; 3,2 kHz +2,5 dB
(Q 1,2) ; étagère aiguë 10 kHz +1,5 dB ; compresseur 3:1, seuil −18 dB,
attaque 20 ms, relâche 180 ms.

Règles de calcul :

1. **Micro** : on compense l'écart de réponse avec l'e835 (proximité,
   présence, aigus) — tableau ci-dessus.
2. **Femme** : la fondamentale est plus haute ; HPF et coupe de « boue »
   montent du même rapport (× 1,2) ; présence inchangée (consonnes au même
   endroit).
3. **Compresseur** : identique à l'e835 (comportement de la voix, pas du
   micro).

| Réglage | SM58 homme | SM58 femme | e945 homme | e945 femme |
|---|---|---|---|---|
| HPF | 110 Hz | 130 Hz | 100 Hz | 120 Hz |
| Bande 1 (PEQ) | 250 Hz −2 dB, Q 2,5 | 300 Hz −2 dB, Q 2,5 | 250 Hz −2 dB, Q 2,5 | 300 Hz −2 dB, Q 2,5 |
| Bande 2 (PEQ) | 3,2 kHz +2,5 dB, Q 1,2 | 3,2 kHz +2,5 dB, Q 1,2 | 3,2 kHz +1 dB, Q 1,2 | 3,2 kHz +1 dB, Q 1,2 |
| Bande 3 (étagère aiguë) | 10 kHz +1,5 dB | 10 kHz +1,5 dB | inactive | inactive |
| Compresseur | comme l'e835 | comme l'e835 | comme l'e835 | comme l'e835 |

Pourquoi :

- **SM58** : présence proche de l'e835 → on garde ; effet de proximité
  fort → HPF +10 Hz.
- **e945** : déjà +5 dB entre 3 et 6 kHz et un pic à 10 kHz → la présence
  descend à +1 dB et l'étagère aiguë est retirée, sinon la voix deviendrait
  dure.

### Chœurs (SM58)

Les chœurs doivent soutenir la voix lead sans la masquer : les sources
conseillent un passe-haut plus haut, jusqu'à 200 Hz pour les voix d'appoint.
Proposition : la courbe SM58 (homme ou femme), **HPF à 180 Hz**, présence
réduite à +1 dB pour laisser la place à la voix lead.

## Questions pour le mainteneur

1. ~~Charley~~ : réponse du mainteneur — le t.bone SC 1000 reprend la
   cellule du Rode M3 ; on utilise donc les données du M3.
2. ~~Clavier~~ : réponse du mainteneur — jack stéréo vers deux jacks mono,
   sans DI, sur le retour aux.
3. ~~Ancienne voix femme~~ : réponse du mainteneur — **retirée**, remplacée
   par les voix femme SM58 et e945. Vérifications formelles prévues avec
   deux chanteuses (une professionnelle, une amatrice).
4. ~~Chœurs~~ : réponse du mainteneur — **un seul preset « Chœurs SM58 »**,
   on fait simple.

## Sources

Electro-Voice (fiche PL33), Thomann (fiches t.bone CD 55, BD 200), Rode
(fiche technique M3) et Sound On Sound (essai du M3), Shure (guide SM58,
« How to read a microphone frequency response chart », fiche SM57),
Sennheiser (fiche e945, comparatif e945 / e935), Recordinghacks (courbe de
l'e945), Sound On Sound (série Evolution, e835), FOH Online (chœurs).
