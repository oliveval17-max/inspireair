# Séance batterie et percussions — jeudi 24 décembre 2026

## Résultats — séance faite le 24 décembre 2026

Au studio MVM, avec le batteur à la batterie. Scène finale gardée par le
mainteneur, vérifiée ligne à ligne. Ces réglages sont reportés dans les presets
livrés, dont les notes ont été réécrites.

| Preset | Gain d'entrée | Verdict |
|---|---|---|
| Grosse caisse 22" | +23,5 dB | validé tel quel (« profond ») |
| Caisse claire 13" | +13,5 dB | validé tel quel ; notes fantômes et rimshots justes |
| Overheads G / D | +10,5 / +12,5 dB | validés ; gains baissés à cause d'un larsen sur OH G |
| Tom alto 12" | +10 dB | validé tel quel |
| Tom médium 13" | +9 dB | gate −45 → −50,5 dB ; compresseur −20 → −37,5 dB |
| Tom basse 14" | +11 dB | gate −42 → −39,5 dB ; compresseur −18 → −20,5 dB |
| Tom basse 16" | +12,5 dB | gate −42 → −30 dB ; compresseur −18 → −28 dB ; polarité inversée |
| Charley | +13 dB | gate −58 → −48 dB ; plage de 45 dB confirmée |
| Rototoms | +5 dB | validé tel quel |

- **Aucune EQ corrigée** : toutes jugées justes, souvent discrètes.
- **Aucune compensation de compresseur** nécessaire : la décision des 0 dB
  envoyés est confirmée.
- Le kit entier a été jugé **très cohérent**, avec beaucoup de marge de volume.
- Appris en route : une première sauvegarde contenait des erreurs de
  manipulation (rototoms sans preset, EQ restée coupée sur deux toms). Comparer
  la scène finale aux valeurs annoncées les a révélées. Réflexe à garder.

## Fiche de préparation (gardée pour les prochaines séances)

But : valider **à l'oreille** les presets Standard de la batterie et des
rototoms. Une tranche est validée quand elle sonne bien seule, **puis** dans le
kit entier. « Rien à changer » est un résultat : le noter aussi.

## Avant (la veille si possible)

- [ ] La batterie a été **réaccordée le 22 décembre** : laisser les peaux se
  stabiliser, et vérifier l'accord juste avant la séance. Les presets seront
  validés sur cet accord-là.

- [ ] Mettre à jour InspireAir **sur le PC qui servira** : le fermer, relancer la
  commande d'installation du README. Contrôle : la note de la grosse caisse
  contient « InspireAir l'envoie toujours à 0 dB ».
- [ ] Enregistrer la scène de la console dans X-Air Edit, sous un **nouveau
  nom**. Ne jamais écraser un fichier : X-Air Edit 1.8.1 plante.
- [ ] Dans X-Air Edit, ne pas cliquer sur « Synchronize » si le sens affiché est
  « PC -> Mixer » : les réglages de la console pourraient être écrasés.

## Au début

1. Façade baissée. Régler les **gains d'entrée** avec de vraies frappes, fortes
   et douces. C'est à faire **avant** les presets : les seuils des gates et des
   compresseurs dépendent de ce niveau, et InspireAir n'y touche jamais.
2. Envoyer la batterie (« Kit complet… ») et **vérifier l'élément en face de
   chaque canal** : l'ordre des tranches du studio peut différer des kits livrés.
3. Attendre « Kit envoyé ». Si « Envoi à vérifier » s'ouvre : capture d'écran.

## Pour chaque tranche

1. **Gate** : s'ouvre-t-il à chaque frappe, même douce ? Coupe-t-il la fin du son ?
2. **EQ** : le couper et le rallumer dans X-Air Edit. Est-ce mieux avec ?
3. **Compresseur** : même essai. Monter la compensation doucement, si besoin.
4. Corriger à l'oreille, une chose à la fois.
5. Ouvrir le preset dans InspireAir, bon canal choisi, puis **Comparer** :
   capture d'écran des écarts.
6. **Aspirer…** avec la variante `Séance 24-12`, et une phrase dans les notes.

## Les tranches, dans l'ordre conseillé

| ✓ | Preset | À écouter en priorité | Compensation conseillée | Canal, verdict |
|---|---|---|---|---|
| ☐ | Grosse caisse 22" | punch à 69 Hz, batte à 3,5 kHz, carton retiré à 490 Hz | +6 dB | |
| ☐ | Caisse claire 13" | corps à 190 Hz ; le gate (−28 dB) garde-t-il les notes fantômes ? | +3 dB | |
| ☐ | Overheads (2 canaux) | équilibre des cymbales, caisse claire au centre, pas de gate | +3 dB | |
| ☐ | Tom alto 12" | corps à 140 Hz, fin de note non coupée | +5 dB | |
| ☐ | Tom médium 13" | corps à 120 Hz, même famille que le 12" | +5 dB | |
| ☐ | Tom basse 14" | corps à 100 Hz, fin de note non coupée | +5 dB | |
| ☐ | Tom basse 16" | corps à 80 Hz, différence nette avec le 14" | +5 dB | |
| ☐ | Charley | **gate** : plage de 45 dB alors que la note le dit « modéré » ; jeu léger et ouvertures | (compresseur coupé) | |
| ☐ | Rototoms | tout : aucune source sérieuse, c'est le preset le plus fragile | +5 dB | |

## À la fin

- [ ] Écouter **tout le kit**, puis avec les autres instruments si possible.
- [ ] Enregistrer la scène finale sous un **nouveau nom**, par exemple
  `batterie-2026-12-24.scn` : elle servira aussi à corriger l'import des scènes.
- [ ] Garder les captures, la scène, ce tableau et les tranches aspirées
  (dossier `~/.local/share/inspireair/mes-tranches`).

Ensuite : reporter les écarts dans les presets livrés, réécrire leurs notes
(point 3.5) et les marquer « validé à l'oreille, 24 décembre 2026 ». Une
tranche non écoutée reste « calculée ».
