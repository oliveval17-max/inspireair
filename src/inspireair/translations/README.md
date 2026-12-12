# Traduire InspireAir

Le français est la langue d'origine. Chaque autre langue a **un fichier** ici :

| Fichier             | Langue   |
|---------------------|----------|
| `inspireair_en.ts`  | anglais  |
| `inspireair_de.ts`  | allemand |

Ajouter une langue = ajouter son code dans `scripts/traductions.sh` (ligne
`LANGS=`), relancer le script, traduire le nouveau fichier. Aucun code à écrire.

## Traduire

1. Ouvrez le fichier `.ts` avec **Qt Linguist** (`pyside6-linguist`, fourni
   avec PySide6) ou n'importe quel éditeur de texte.
2. Pour chaque `<source>` (le français), écrivez la traduction dans
   `<translation>`.
3. Règles :
   - Gardez les emplacements `{nom}` tels quels (`{count}`, `{where}`,
     `{title}`…) : le logiciel les remplit. Vous pouvez les déplacer dans la
     phrase, pas les renommer.
   - Les pluriels sont des phrases séparées (« 1 canal » / « {count} canaux ») :
     traduisez chacune entièrement.
   - Gardez `\n` (retours à la ligne) et les symboles ⚠ ✓ ✖ ↺.
   - Vocabulaire du métier plutôt que mot-à-mot (allemand : *Klangregelung*,
     *Rauschsperre*…). En cas de doute, laissez la ligne vide : le texte
     français s'affiche à la place.
4. Compilez : `scripts/traductions.sh --qm` (crée les `.qm`, que le logiciel
   charge au lancement).

## Essayer une langue

> **État actuel : aucune langue n'est encore traduite.** Les fichiers `.ts`
> contiennent les textes à traduire, mais aucun fichier compilé `.qm`
> n'existe : `INSPIREAIR_LANG=en inspireair-gui` affiche donc encore
> l'interface en français. C'est normal.

Une fois un fichier traduit et compilé (`scripts/traductions.sh --qm`) :

```bash
INSPIREAIR_LANG=en inspireair-gui
```

Sans cette variable, InspireAir suit la langue du système ; une langue pas
encore traduite reste en français.

## Pour les développeurs

Tout texte montré à l'utilisateur passe par `tr()` (`inspireair/i18n.py`),
avec un texte écrit tel quel — jamais de f-string dans `tr()` :

```python
from inspireair.i18n import tr
label.setText(tr("Canal cible"))
tr("Envoi vers {where}…").format(where=...)
```

Après avoir ajouté des textes, relancez `scripts/traductions.sh` : les
nouveaux textes apparaissent dans chaque `.ts`, sans rien effacer de ce qui
est déjà traduit. Si vous l'oubliez, la CI échoue : elle relance le script
et vérifie que les `.ts` du dépôt n'ont pas changé. Deux tests veillent : `tests/test_i18n_code.py` (chaque
`tr()` reçoit un texte littéral) et `tests/test_i18n.py` (pseudo-traduction de
tous les écrans : un texte oublié fait échouer la CI).

Les **données** ne passent pas par ici : noms de sections, éléments, styles
(identifiants neutres dans les fichiers, voir `taxonomy.py`), notes de prise
de son des presets, noms des tranches de la console.
