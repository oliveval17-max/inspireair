# Plan correctif — 4ᵉ revue de Mistral (12 décembre 2026, soir)

> Statut : **lot F fait** (PR #36) ; **lot G fait** (PR #37) : G1, G2 et G3
> (console émulée : `tests/xr18_emulator.py`, `tests/test_emulator.py`).
>
> Statut d'origine : plan uniquement, aucun code. Chaque point a été revérifié par
> Claude sur `main` (commit cbec9b9). Les numéros de ligne cités par Mistral
> ont un peu bougé, mais les constats sont exacts.
> Méthode habituelle : un test qui **échoue** d'abord, puis la correction.

## Verdict de la revue

Note **9/10**, « aucun bug bloquant », « un logiciel fiable que je ferais
tourner en répétition sans crainte ». Les sept points relevés sont mineurs.
Ce qui manque pour le 10 selon Mistral : les points 1 et 2, un test contre
une console émulée, une bibliothèque plus fournie, un seul mainteneur.

## Lot F — À corriger (une PR)

| # | Constat (vérifié) | Correction prévue |
|---|---|---|
| F1 | **Aspirer / sauvegarde d'annulation** : si la console répond à `/config` sans la couleur, on retient `color: 0` (noir), qui serait renvoyé plus tard. | Couleur absente → `None` (« ne pas toucher »), comme le modèle le permet déjà. Test. |
| F2 | **Import X-Air Edit** : un fichier qui ne contient que la couleur crée un preset au **nom vide** ; le pousser **effacerait le nom** de la tranche. | Le nom devient facultatif, comme la couleur : absent = on ne touche pas au nom. Seul un nom **explicitement vide** (`name: ""`, Tranche neutre) efface. Tests : import couleur seule, Tranche neutre inchangée. |
| F5 | Compresseur capturé sans ratio → ratio 5:1 inventé (valeur 7 par défaut). | Ratio absent → valeur par défaut du modèle, documentée (ou bloc ignoré). Test. |
| F7 | Coquille « écrelle log » (`gui/widgets.py`). | « échelle log ». |

## Lot G — À trancher avec le mainteneur

- **G1. Annuler sur une autre console (point 4).** La sauvegarde garde
  l'adresse IP, jamais vérifiée. Mais **bloquer sur l'IP serait une erreur** :
  une même console peut changer d'adresse (box, DHCP) entre deux concerts.
  Proposition : retenir aussi le **nom et le modèle** de la console (`/xinfo`)
  et, s'ils diffèrent au moment d'annuler, **prévenir** (« Cette sauvegarde
  vient de la console XR18-MVM ; vous êtes connecté à … : restaurer quand
  même ? ») sans bloquer.
- **G2. Accès partagé entre fils d'exécution (point 3).** Bénin en Python
  (verrou global de l'interpréteur), mais propre à faire : l'état « occupé »
  et la connexion ne sont modifiés que dans le fil de l'interface, via les
  signaux Qt. Sans effet visible ; priorité basse.
- **G3. Test contre une console émulée (remarque pour le 10/10).** Un faux
  XR18 qui **écoute vraiment en OSC/UDP** sur l'ordinateur (adresse locale) :
  on vérifierait les vrais paquets envoyés (adresses, types, ordre, pacing)
  et un aller-retour Pousser → Aspirer → Comparer complet, sans console.
  Ne remplace pas l'essai sur ta XR18, mais protège le protocole à chaque
  modification. Proposition : oui, après le lot F.

## Pris acte, sans action

- **Point 6 — OSC sans accusé de réception** : inhérent au protocole X-Air,
  déjà documenté. Le bouton « Comparer » reste le moyen de vérifier qu'un
  envoi est bien arrivé.
- **Bibliothèque réduite, un seul mainteneur** : c'est la feuille de route
  (presets demandés par le groupe Facebook, traductions, contributions).

## Ordre proposé

1. **Lot F** (une PR).
2. **G1 et G3** après ton accord ; **G2** quand ça arrange.
