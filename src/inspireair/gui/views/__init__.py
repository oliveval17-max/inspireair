"""Vues de la fenêtre principale, une par fichier.

Chaque vue est un « mixin » de InspireAirWindow (gui/window.py) : elle
construit sa page et sait s'afficher, en partageant l'état de la fenêtre
(bibliothèque, mode Novice/Pro, fil d'Ariane, panneau latéral).

- home.py    : Accueil (carte « Ma salle », raccourcis de sections)
- section.py : liste des presets d'une section, et « Mes tranches »
- detail.py  : détail d'un preset (courbes, valeurs, notes)
"""
from inspireair.gui.views.detail import DetailViewMixin
from inspireair.gui.views.home import HomeViewMixin
from inspireair.gui.views.section import SectionViewMixin

__all__ = ["DetailViewMixin", "HomeViewMixin", "SectionViewMixin"]
