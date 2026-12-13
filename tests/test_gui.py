"""Tests de l'interface InspireAir.

Les tests de logique pure (library.py) tournent partout.
Les tests Qt sont skippés si PySide6 ou un affichage n'est pas disponible.
"""
from __future__ import annotations

import os

import pytest

# --- Logique pure (sans Qt) -------------------------------------------------
from inspireair.gui.library import (
    ICON_PATH,
    SECTIONS,
    format_freq,
    format_ratio,
    preset_title,
    scan_library,
)


def test_icon_baptisee_presente():
    """L'icône officielle existe (baptême commit 23056e3)."""
    assert ICON_PATH.exists()


def test_sections_taxonomie():
    assert SECTIONS[:2] == ["Batterie", "Percussions"]
    assert "Voix" in SECTIONS
    assert "Cuivres & Vents" in SECTIONS


def test_scan_library_remplit_batterie():
    library = scan_library()
    assert len(library["Batterie"]) >= 2
    instruments = set()
    for presets in library.values():
        for _path, preset in presets:
            instruments.add(preset.instrument)
    assert "Batterie" in instruments


def test_scan_library_sections_conues():
    library = scan_library()
    assert set(SECTIONS) <= set(library)


def test_format_freq():
    assert format_freq(100) == "100 Hz"
    assert format_freq(3200) == "3.2 kHz"


def test_format_ratio():
    assert format_ratio(3.0) == "3:1"
    assert format_ratio(2.5) == "2.5:1"


def test_watermark_side_plus_grand():
    """Retour utilisateur milestone 1.1 : filigrane nettement plus grand.

    Avant : 55 % du petit côté ; désormais 85 % — sur une vue de contenu
    typique (870×620), on passe d'environ 341 px à environ 527 px de côté.
    L'opacité reste 0.07 (validée à l'œil par l'utilisateur).
    """
    from inspireair.gui.library import WATERMARK_RATIO, watermark_side

    assert watermark_side(870, 620) == int(620 * 0.85)
    assert watermark_side(870, 620) > int(620 * 0.55)  # strictement plus grand qu'avant
    assert watermark_side(870, 620, ratio=0.55) == int(620 * 0.55)  # ratio surchargé
    assert watermark_side(0, 620) == 0  # garde-fou vue pas encore dimensionnée
    assert WATERMARK_RATIO == 0.85


def test_bascule_novice_pro():
    """Milestone 1.2 : la bascule Novice/Pro alterne bien les deux modes."""
    from inspireair.gui.library import VALID_MODES, other_mode

    assert other_mode("novice") == "pro"
    assert other_mode("pro") == "novice"
    assert set(VALID_MODES) == {"novice", "pro"}


def test_mode_pro_donnees_brutes():
    """Mode Pro : valeurs brutes sans explications, conformes au YAML."""
    from inspireair.gui.library import format_raw_processing

    _path, preset = scan_library()["Batterie"][0]
    lines = format_raw_processing(preset)
    assert lines and all(isinstance(line, str) for line in lines)
    joined = "\n".join(lines)
    # Valeurs brutes : unités et libellés techniques, pas de prose pédagogique
    assert "HPF" in joined or "GATE" in joined or "EQ" in joined
    assert "dB" in joined and "ms" in joined
    # Un preset sans compresseur ne produit pas de ligne COMP
    if preset.comp is None:
        assert not any(line.startswith("COMP") for line in lines)


def test_mode_pro_preset_voix_valeurs_exactes():
    """Les données brutes du mode Pro reprennent les valeurs du YAML."""
    from inspireair.gui.library import format_raw_processing

    for presets in scan_library()["Voix"]:
        _path, preset = presets
        if preset.element == "Lead" and preset.variant == "Micro e835":
            joined = "\n".join(format_raw_processing(preset))
            assert "HPF : ON 100 Hz" in joined
            assert "ratio 3:1" in joined
            assert "seuil -18 dB" in joined
            assert "250 Hz -2 dB" in joined
            return
    pytest.fail("preset lead-homme-e835-standard introuvable dans la bibliothèque")


def test_preset_title_avec_config():
    path, preset = scan_library()["Batterie"][0]
    if preset.config is not None and preset.config.name:
        assert preset_title(path, preset) == preset.config.name


# --- Fenêtre Qt (skippée sans PySide6 / sans libGL) --------------------------
try:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    from inspireair.gui.app import InspireAirWindow

    _QT_DISPONIBLE = True
except ImportError:
    _QT_DISPONIBLE = False

pytestmark_qt = pytest.mark.skipif(not _QT_DISPONIBLE, reason="PySide6 indisponible ici")


@pytest.fixture(scope="module")
def window():
    QApplication.instance() or QApplication([])
    return InspireAirWindow()


@pytest.mark.skipif(not _QT_DISPONIBLE, reason="PySide6 indisponible ici")
def test_panneau_lateral_sections(window):
    labels = [window.nav.item(i).text() for i in range(window.nav.count())]
    assert labels == ["Accueil"] + SECTIONS


@pytest.mark.skipif(not _QT_DISPONIBLE, reason="PySide6 indisponible ici")
def test_navigation_section_batterie(window):
    rows = [window.nav.item(i).text() for i in range(window.nav.count())]
    window.nav.setCurrentRow(rows.index("Batterie"))
    assert window.stack.currentIndex() == InspireAirWindow.PAGE_SECTION
    assert "Batterie" in window.breadcrumb_text()


@pytest.mark.skipif(not _QT_DISPONIBLE, reason="PySide6 indisponible ici")
def test_ouverture_detail_preset(window):
    path, preset = window.library["Batterie"][0]
    window.open_detail("Batterie", path, preset, "Test")
    assert window.stack.currentIndex() == InspireAirWindow.PAGE_DETAIL
    assert "Test" in window.breadcrumb_text()


@pytest.mark.skipif(not _QT_DISPONIBLE, reason="PySide6 indisponible ici")
def test_retour_accueil(window):
    window.nav.setCurrentRow(0)
    assert window.stack.currentIndex() == InspireAirWindow.PAGE_HOME
    assert window.breadcrumb_text() == "Accueil"


@pytest.mark.skipif(not _QT_DISPONIBLE, reason="PySide6 indisponible ici")
def test_gros_boutons_desactives_milestone_1(window):
    """Pousser/Annuler : présents, gros, mais désactivés (pas encore de console)."""
    assert window.btn_push.text() == "Pousser"
    assert window.btn_undo.text() == "Annuler"
    assert not window.btn_push.isEnabled()
    assert not window.btn_undo.isEnabled()


@pytest.mark.skipif(not _QT_DISPONIBLE, reason="PySide6 indisponible ici")
def test_page_section_defilable(window):
    """Retour utilisateur : la section Batterie doit avoir un ascenseur —
    toutes les cartes (jusqu'au Tom 16 et au-delà) doivent rester accessibles
    même si le contenu dépasse la hauteur de la fenêtre."""
    from PySide6.QtWidgets import QScrollArea

    window.open_section("Batterie")
    page = window.stack.widget(InspireAirWindow.PAGE_SECTION)
    scrolls = page.findChildren(QScrollArea)
    assert scrolls, "la page section doit contenir une QScrollArea"
    assert scrolls[0].widgetResizable()
    assert window.section_layout.count() > 1  # cartes bien présentes dedans


@pytest.mark.skipif(not _QT_DISPONIBLE, reason="PySide6 indisponible ici")
def test_fenetre_tient_dans_lecran(window):
    """Retour utilisateur : la fenêtre ne doit jamais dépasser l'écran
    (sinon bas coupé + boutons de titre inaccessibles)."""
    from PySide6.QtWidgets import QApplication

    screen = QApplication.primaryScreen()
    if screen is None:
        pytest.skip("pas d'écran disponible")
    available = screen.availableGeometry()
    assert window.width() <= available.width()
    assert window.height() <= available.height()


@pytest.mark.skipif(not _QT_DISPONIBLE, reason="PySide6 indisponible ici")
def test_bascule_novice_pro_bouton_barre_detat(window):
    """Milestone 1.2 : le bouton de mode bascule et met à jour la vue."""
    from inspireair.gui.library import other_mode

    initial = window.mode
    window.toggle_mode()
    assert window.mode == other_mode(initial)
    assert "Pro" in window.mode_button.text() or "Novice" in window.mode_button.text()
    window.toggle_mode()  # retour à l'état initial pour les autres tests
    assert window.mode == initial


@pytest.mark.skipif(not _QT_DISPONIBLE, reason="PySide6 indisponible ici")
def test_clic_section_deja_selectionnee(window):
    """Retour utilisateur : depuis un détail, cliquer « Batterie » dans le
    panneau latéral doit remonter à la section Batterie (avant : rien)."""
    path, preset = window.library["Batterie"][0]
    window.open_detail("Batterie", path, preset, "Test")
    assert window.stack.currentIndex() == InspireAirWindow.PAGE_DETAIL
    window._nav_item_clicked(window.nav.item(
        [window.nav.item(i).text() for i in range(window.nav.count())].index("Batterie")
    ))
    assert window.stack.currentIndex() == InspireAirWindow.PAGE_SECTION
    assert window.breadcrumb_text() == "Accueil › Batterie"


@pytest.mark.skipif(not _QT_DISPONIBLE, reason="PySide6 indisponible ici")
def test_fil_dariane_cliquable(window):
    """Retour utilisateur : le fil d'Ariane doit permettre de remonter.
    Le crumb « Batterie » du détail re-ouvre la section ; « Accueil » rentre."""
    path, preset = window.library["Batterie"][0]
    window.open_detail("Batterie", path, preset, "Test")
    assert window.breadcrumb_text() == "Accueil › Batterie › Test"
    window._go_home()
    assert window.stack.currentIndex() == InspireAirWindow.PAGE_HOME
    assert window.breadcrumb_text() == "Accueil"
    # Simuler le clic sur le crumb Accueil (même handler que le bouton)
    window.open_section("Batterie")
    assert window.breadcrumb_text() == "Accueil › Batterie"


@pytest.mark.skipif(not _QT_DISPONIBLE, reason="PySide6 indisponible ici")
def test_mes_tranches_bouton_et_vue_vide(window):
    """Milestone 1.3 : bouton « Mes tranches » + vue personnelle avec état
    vide explicite (la sauvegarde console arrive au milestone 2)."""
    assert window.btn_mes_tranches.text() == "Mes tranches"
    window.open_personal()
    assert window.stack.currentIndex() == InspireAirWindow.PAGE_SECTION
    assert "Mes tranches" in window.breadcrumb_text()
    texts = [
        window.section_layout.itemAt(i).widget().text()
        for i in range(window.section_layout.count())
        if window.section_layout.itemAt(i).widget()
    ]
    assert any("Aucune tranche sauvegardée" in t for t in texts)


@pytest.mark.skipif(not _QT_DISPONIBLE, reason="PySide6 indisponible ici")
def test_mini_courbe_dans_les_cartes(window):
    """Milestone 1.3 : les cartes avec EQ/HPF portent leur mini-courbe."""
    from inspireair.gui.app import EqCurveWidget

    window.open_section("Batterie")
    page = window.stack.widget(InspireAirWindow.PAGE_SECTION)
    assert page.findChildren(EqCurveWidget), "les cartes batterie doivent avoir une courbe"


@pytest.mark.skipif(not _QT_DISPONIBLE, reason="PySide6 indisponible ici")
def test_courbes_dans_la_vue_detail(window):
    """Milestone 1.3 : le détail affiche courbe EQ + transfert comp + gate."""
    from inspireair.gui.app import EqCurveWidget, TransferCurveWidget

    path, preset = window.library["Batterie"][0]
    window.open_detail("Batterie", path, preset, "Test")
    page = window.stack.widget(InspireAirWindow.PAGE_DETAIL)
    assert page.findChildren(EqCurveWidget), "courbe EQ attendue en détail"
    assert page.findChildren(TransferCurveWidget), "courbes comp/gate attendues en détail"


@pytest.mark.skipif(not _QT_DISPONIBLE, reason="PySide6 indisponible ici")
def test_clic_reel_sur_crumb_section(window):
    """Bug constaté : le crumb « Batterie » du détail restait muet — la lambda
    connectée à clicked() recevait le booléen du signal à la place de la
    section. On clique ici le vrai bouton pour reproduire le signal."""
    from PySide6.QtWidgets import QPushButton

    path, preset = window.library["Batterie"][0]
    window.open_detail("Batterie", path, preset, "Test")
    crumbs = window.breadcrumb.findChildren(QPushButton)
    labels = [c.text() for c in crumbs]
    assert "Accueil" in labels and "Batterie" in labels
    for crumb in crumbs:
        if crumb.text() == "Batterie":
            crumb.click()  # émet clicked(False) comme un vrai clic souris
            break
    assert window.stack.currentIndex() == InspireAirWindow.PAGE_SECTION
    assert window.breadcrumb_text() == "Accueil › Batterie"


def test_dossier_personnel_hors_depot():
    """« Mes tranches » vit hors du dépôt (XDG) — les standards ne sont jamais
    pollués par les réglages personnels (milestone 1.3, acté)."""
    import pathlib

    from inspireair.gui.library import personal_root, scan_personal_library

    root = personal_root()
    assert "inspireair" in str(root)
    assert "mes-tranches" in str(root)
    assert not str(root).startswith(str(pathlib.Path.cwd()))  # hors dépôt
    # Avec XDG_DATA_HOME surchargé, la racine suit
    import os
    old = os.environ.get("XDG_DATA_HOME")
    try:
        os.environ["XDG_DATA_HOME"] = "/tmp/xdg-test"
        assert str(personal_root()).startswith("/tmp/xdg-test")
    finally:
        if old is None:
            os.environ.pop("XDG_DATA_HOME", None)
        else:
            os.environ["XDG_DATA_HOME"] = old
    # Scan d'un dossier vide/inexistant : sections présentes, aucun preset
    personal = scan_personal_library()
    assert all(len(v) == 0 for v in personal.values())


def test_courbe_eq_calculée():
    """Miniature EQ : la courbe suit le preset (HPF coupe le grave, boost
    de présence vers 3,2 kHz) — calcul, pas image stockée."""
    from inspireair.gui.library import eq_curve_db

    _path, preset = next(
        (p, pr) for p, pr in scan_library()["Voix"]
        if pr.element == "Lead" and pr.tessiture == "Homme"
    )
    points = eq_curve_db(preset, n_points=64)
    assert len(points) == 64
    freqs = [f for f, _ in points]
    assert freqs[0] == 20.0 and abs(freqs[-1] - 20000.0) < 1.0  # log 20 Hz → 20 kHz
    by_f = points
    # à ~40 Hz (sous la coupure HPF à 100 Hz) : nettement atténué
    g40 = min((g for f, g in by_f if 35 <= f <= 45), default=None)
    assert g40 is not None and g40 < -5.0
    # vers 3,2 kHz (bande +2.5) : au-dessus de zéro
    g3k = max((g for f, g in by_f if 2800 <= f <= 3800), default=None)
    assert g3k is not None and g3k > 1.0


def test_courbe_compresseur():
    """Transfert comp : unité sous seuil, pente 1/ratio au-dessus, makeup."""
    from inspireair.gui.library import comp_curve_points
    from inspireair.model import Comp

    comp = Comp(on=True, thr=-18.0, ratio=3.0, knee=2.0, mgain=2.0)
    pts = dict(comp_curve_points(comp))
    assert pts[-60.0] == -58.0  # unité + makeup
    assert abs(pts[0.0] - (-18.0 + 18.0 / 3.0 + 2.0)) < 0.5  # -18+6+2 = -10


def test_courbe_gate():
    """Couloir du gate : fermé = entrée − plage, ouvert = 1:1."""
    from inspireair.gui.library import gate_curve_points
    from inspireair.model import Gate

    gate = Gate(on=True, thr=-28.0, range=18.0)
    pts = dict(gate_curve_points(gate))
    assert pts[-60.0] == -78.0  # fermé
    assert pts[0.0] == 0.0      # ouvert


def test_chemin_affiche_relatif_au_depot():
    """La vue détail affiche presets/... (pas /home/utilisateur/...) :
    captures d'écran publiables sans exposer le nom de machine."""
    from inspireair.gui.library import display_path

    path, _preset = scan_library()["Voix"][0]
    shown = display_path(path)
    assert shown.startswith("presets/")
    assert "/home/" not in shown


def test_hihat_bien_orthographie():
    """Coquille signalée : « HiHat » → « Hi-Hat » (graphie anglaise standard)."""
    library = scan_library()
    for path, preset in library["Batterie"]:
        if path.stem.startswith("charley"):
            assert preset.config is not None and preset.config.name == "Hi-Hat"
            assert preset.element == "Charley"  # l'élément reste en français
            return
    pytest.fail("preset charley introuvable")


def test_ordre_logique_des_toms():
    """Les toms doivent se suivre par diamètre : 12, 13, 14, 16 (pas 12-14-16-13)."""
    library = scan_library()
    stems = [p.stem for p, _ in library["Batterie"]]
    tom_stems = {
        "tom-alto-12": None,
        "tom-medium-13": None,
        "tom-basse-14": None,
        "tom-basse-16": None,
    }
    for i, stem in enumerate(stems):
        for prefix in tom_stems:
            if stem.startswith(prefix):
                tom_stems[prefix] = i
    assert None not in tom_stems.values(), f"toms manquants : {tom_stems}"
    order = sorted(tom_stems, key=lambda k: tom_stems[k])
    assert order == ["tom-alto-12", "tom-medium-13", "tom-basse-14", "tom-basse-16"]


def test_elements_toms_corriges():
    """La coquille « Tom basse 14-16 » sur les deux fichiers doit être corrigée."""
    library = scan_library()
    elements = {p.stem: preset.element for p, preset in library["Batterie"]}
    basse = {k: v for k, v in elements.items() if k.startswith("tom-basse-14")}
    assert list(basse.values()) == ["Tom basse 14"]
    basse16 = {k: v for k, v in elements.items() if k.startswith("tom-basse-16")}
    assert list(basse16.values()) == ["Tom basse 16"]


@pytest.mark.skipif(not _QT_DISPONIBLE, reason="PySide6 indisponible ici")
def test_bascule_mode_depuis_mes_tranches(window):
    """Depuis la vue « Mes tranches », la bascule Novice/Pro ne doit pas
    lever d'IndexError et doit re-rendre la vue personnelle."""
    window.open_personal()
    window.toggle_mode()
    assert window.stack.currentIndex() == InspireAirWindow.PAGE_SECTION
    assert "Mes tranches" in window.breadcrumb_text()


@pytest.mark.skipif(not _QT_DISPONIBLE, reason="PySide6 indisponible ici")
def test_detail_preset_sans_hpf_n_affiche_pas_off(window):
    """C3 (revue Mistral n° 3) : absent ≠ désactivé, comme pour le gate et le comp."""
    from dataclasses import replace

    from PySide6.QtWidgets import QLabel

    if window.mode != "novice":
        window.toggle_mode()  # la vue Novice décrit le traitement en phrases
    path, preset = window.library["Batterie"][0]
    window.open_detail("Batterie", path, replace(preset, hpf=None), "Test")
    assert any(w.text().startswith("• Gate") or w.text().startswith("• EQ") for w in window.findChildren(QLabel))
    texts = [w.text() for w in window.findChildren(QLabel) if w.isVisibleTo(window)]
    assert not any(t.startswith("• HPF") for t in texts)
