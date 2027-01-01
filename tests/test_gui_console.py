"""Milestone 2 : la fenêtre connectée à une (fausse) console.

Le contrôleur tourne en mode synchrone avec une fausse XR18 : on rejoue une
vraie séance — connexion, ouverture d'un preset, Pousser, Annuler — et les
cas qui tournent mal. Les réglages Qt (QSettings) vont dans un dossier
temporaire : la configuration de l'utilisateur n'est jamais touchée.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# exc_type=ImportError : PySide6 installé mais Qt inutilisable (libEGL absente…)
# doit sauter ces tests, pas planter toute la suite.
QtWidgets = pytest.importorskip("PySide6.QtWidgets", exc_type=ImportError)

from console_fakes import with_pushed
from PySide6.QtCore import QSettings

from inspireair.client import ConsoleInfo, XAirError
from inspireair.gui.app import InspireAirWindow
from inspireair.gui.connect_dialog import ConnectDialog
from inspireair.gui.console import ConsoleController

FMR = {
    "config": ["Overhd G", 4, 0, 0],
    "preamp": [0.5, 0, 1, 1, 0.82],
    "gate": [1, 3, 0.09375, 0.7894737, 0.0416667, 0.64, 0.72, 0],
    "dyn": [1, 0, 0, 1, 0.1833333, 7, 0.2, 0.0, 0.15, 0.46, 0.41, 1.0, 0, 0],
    "eq": [1],
    "eq/1": [2, 0.265, 0.5, 0.4647887],
}
INFO = ConsoleInfo("192.0.2.41", "XR18-Salle", "XR18", "1.19")


class FakeXR18:
    def __init__(self, host: str) -> None:
        self.host = host
        self.online = True
        self.pushed: list[tuple[str, object]] = []
        self.names = {12: "Lead Guitar", 17: "Kybd G-D"}

    def info(self) -> ConsoleInfo:
        if not self.online:
            raise XAirError("pas de réponse")
        return INFO

    def ping(self) -> bool:
        return self.online

    def push(self, items):
        self.pushed.extend(items)
        return len(items)

    def capture(self, channel, nodes=None):
        if not self.online:
            raise XAirError("pas de réponse")
        prefix = f"/ch/{channel:02d}" if channel <= 16 else "/rtn/aux"
        replies = {f"{prefix}/{node}": list(values) for node, values in FMR.items()}
        replies[f"{prefix}/config"] = [self.names.get(channel, ""), 4, 0, 0]
        return with_pushed(replies, self.pushed, prefix)


@pytest.fixture
def setup(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))  # Mes tranches de test
    QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    QSettings.setPath(QSettings.Format.NativeFormat, QSettings.Scope.UserScope, str(tmp_path / "qt"))
    QSettings("InspireAir", "InspireAir").clear()
    fake = FakeXR18("192.0.2.41")
    controller = ConsoleController(
        client_factory=lambda host: fake,
        discover_fn=lambda: [INFO],
        synchronous=True,
        snapshot_dir=tmp_path / "snapshots",
    )
    window = InspireAirWindow(console=controller)
    calls = {"confirm": [], "alert": [], "answer": True}

    def confirm(title, text, yes_label="Oui"):
        calls["confirm"].append(text)
        return calls["answer"]

    window.confirm = confirm
    window.alert = lambda title, text: calls["alert"].append(text)
    calls["inform"] = []
    window.inform = lambda title, text, details="": calls["inform"].append(text + details)
    yield window, fake, calls
    window.close()


def open_snare(window) -> None:
    for path, preset in window.library["Batterie"]:
        if preset.element == "Caisse claire":
            window.open_detail("Batterie", path, preset, "Caisse claire test")
            return
    raise AssertionError("caisse claire introuvable")


def choose_channel(window, channel: int) -> None:
    window.channel_combo.setCurrentIndex(window.channel_combo.findData(channel))


def test_hors_connexion_boutons_inactifs(setup) -> None:
    window, _, _ = setup
    open_snare(window)
    assert window.status_console.text() == "Console : non connectée"
    assert not window.btn_push.isEnabled() and not window.btn_undo.isEnabled()
    assert "Console…" in window.btn_push.toolTip()


def test_connexion_voyant_et_ip_memorisee(setup) -> None:
    window, _, _ = setup
    window.connect_console("192.0.2.41")
    assert window.status_console.text() == "XR18 · 192.0.2.41 · fw 1.19"
    assert window.saved_host() == "192.0.2.41"
    assert not window.btn_push.isEnabled()  # aucun preset ouvert
    open_snare(window)
    assert window.btn_push.isEnabled()


def test_connexion_impossible(setup) -> None:
    window, fake, _ = setup
    fake.online = False
    window.connect_console("192.0.2.41")
    assert window.status_console.text() == "Console : non connectée"
    assert "ne répond pas" in window.statusBar().currentMessage()
    assert window.saved_host() == ""


def test_pousser_en_novice_avec_confirmation_puis_annuler(setup) -> None:
    window, fake, calls = setup
    window.connect_console("192.0.2.41")
    open_snare(window)
    choose_channel(window, 2)
    assert not window.btn_undo.isEnabled()  # rien à annuler sur ce canal

    window.push_current()
    assert "Canal 2" in calls["confirm"][0] and "Annuler" in calls["confirm"][0]
    addresses = [address for address, _ in fake.pushed]
    assert addresses and all(a.startswith("/ch/02/") for a in addresses)
    assert addresses[-1].startswith("/ch/02/gate/")
    assert "Canal 2 :" in window.statusBar().currentMessage()  # sans nom avant l'envoi
    assert window.btn_undo.isEnabled()

    fake.pushed.clear()
    window.undo_current()
    assert "Remettre 02 · Snare 13" in calls["confirm"][1]  # nom relu après l'envoi
    assert fake.pushed and "restauré" in window.statusBar().currentMessage()
    assert ("/ch/02/config/name", "") in fake.pushed  # tranche sans nom : nom effacé
    assert window.channel_combo.itemText(1) == "Canal 2"


def test_pousser_refuse_par_l_utilisateur(setup) -> None:
    window, fake, calls = setup
    calls["answer"] = False
    window.connect_console("192.0.2.41")
    open_snare(window)
    window.push_current()
    assert calls["confirm"] and fake.pushed == []


def test_mode_pro_sans_confirmation_et_cases_de_blocs(setup) -> None:
    window, fake, calls = setup
    window.connect_console("192.0.2.41")
    window.toggle_mode()  # Pro
    try:
        open_snare(window)
        assert set(window.block_checks) >= {"hpf", "eq", "gate"}
        window.block_checks["gate"].setChecked(False)
        window.push_current()
        assert calls["confirm"] == []
        addresses = [address for address, _ in fake.pushed]
        assert addresses and not any("/gate/" in a for a in addresses)

        fake.pushed.clear()
        for check in window.block_checks.values():
            check.setChecked(False)
        window.push_current()
        assert fake.pushed == [] and "Cochez au moins un bloc" in calls["alert"][-1]
    finally:
        window.toggle_mode()  # retour Novice


def test_retour_aux_previent_des_blocs_ignores(setup) -> None:
    window, fake, calls = setup
    window.connect_console("192.0.2.41")
    open_snare(window)
    choose_channel(window, 17)
    window.push_current()
    assert "Aux G/D · Kybd G-D" in calls["confirm"][0]
    assert "pas de comp, gate, hpf" in calls["confirm"][0]
    assert fake.pushed and all(a.startswith("/rtn/aux/") for a, _ in fake.pushed)
    assert "Ignorés" in window.statusBar().currentMessage()


def test_console_perdue_pendant_l_envoi(setup) -> None:
    window, fake, calls = setup
    window.connect_console("192.0.2.41")
    open_snare(window)
    fake.online = False
    window.push_current()
    assert fake.pushed == [] and "ne répond pas" in calls["alert"][0]
    assert window.status_console.text() == "Console : non connectée"
    assert not window.btn_push.isEnabled()


def test_dialogue_recherche_remplit_l_ip(setup) -> None:
    window, _, _ = setup
    dialog = ConnectDialog(window.console, "", window)
    dialog.start_search()
    assert dialog.results.count() == 1
    assert dialog.host() == "192.0.2.41"
    assert "trouvée" in dialog.search_status.text()


def test_mode_arriere_plan_reel(tmp_path) -> None:
    """Sans synchronous : le geste tourne dans un autre fil, le résultat revient."""
    import time

    from PySide6.QtCore import QCoreApplication, QThreadPool

    QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    fake = FakeXR18("192.0.2.41")
    controller = ConsoleController(client_factory=lambda host: fake, snapshot_dir=tmp_path)
    events: list[str] = []
    controller.connected.connect(lambda info: events.append(f"connected {info.model}"))
    controller.task_done.connect(lambda kind, report: events.append(f"{kind} {report.channel}"))

    def wait_for(count: int) -> None:
        deadline = time.monotonic() + 5
        while len(events) < count and time.monotonic() < deadline:
            QThreadPool.globalInstance().waitForDone(50)
            QCoreApplication.processEvents()

    controller.connect_to("192.0.2.41")
    wait_for(1)
    from inspireair.gui.library import scan_library

    _, preset = scan_library()["Batterie"][0]
    controller.push(preset, 5)
    wait_for(2)
    assert events == ["connected XR18", "push 5"]
    assert not controller.busy and fake.pushed


def test_noms_des_tranches_dans_le_selecteur(setup) -> None:
    """Le sélecteur affiche « 12 · Lead Guitar » : on voit sur quoi on pousse."""
    window, _, calls = setup
    assert window.channel_combo.itemText(11) == "Canal 12"
    window.connect_console("192.0.2.41")
    assert window.channel_combo.itemText(11) == "12 · Lead Guitar"
    assert window.channel_combo.itemText(0) == "Canal 1"  # tranche sans nom
    assert window.channel_combo.itemText(16) == "Aux G/D · Kybd G-D"

    open_snare(window)
    choose_channel(window, 12)
    window.push_current()
    assert "sur 12 · Lead Guitar ?" in calls["confirm"][0]
    assert window.statusBar().currentMessage().startswith("12 · Lead Guitar :")
    # Le preset a renommé la tranche : le sélecteur suit la console.
    assert window.channel_combo.itemText(11).startswith("12 · Snare")

    window.console.disconnect()
    assert window.channel_combo.itemText(11) == "Canal 12"


# --- Aspirer / Comparer -------------------------------------------------------

LEAD = {
    "instrument": "Guitares",
    "element": "Lead",
    "variant": None,
    "tessiture": None,
    "style": "Ma balance",
    "notes": "Marshall, SM57 au bord du cône.",
}


def test_aspirer_et_comparer_inactifs_hors_connexion(setup) -> None:
    window, _, _ = setup
    open_snare(window)
    assert not window.btn_grab.isEnabled() and not window.btn_compare.isEnabled()
    window.connect_console("192.0.2.41")
    assert window.btn_grab.isEnabled() and window.btn_compare.isEnabled()
    window._go_home()
    assert window.btn_grab.isEnabled() and not window.btn_compare.isEnabled()


def test_aspirer_range_la_tranche_dans_mes_tranches(setup, tmp_path) -> None:
    from inspireair.storage import load_preset

    window, _, calls = setup
    window.connect_console("192.0.2.41")
    choose_channel(window, 12)
    seen = {}

    def details(captured, where):
        seen["where"], seen["blocks"] = where, captured.blocks()
        return dict(LEAD)

    window.ask_grab_details = details
    window.grab_current()
    path = tmp_path / "data" / "inspireair" / "mes-tranches" / "guitares" / "lead-ma-balance.yaml"
    assert path.exists()
    saved = load_preset(path)
    assert (saved.instrument, saved.element, saved.notes) == ("Guitares", "Lead", LEAD["notes"])
    assert saved.gate and saved.comp and saved.eq and saved.hpf  # tout est lu, sauf le gain
    assert seen["where"] == "12 · Lead Guitar"
    assert window.breadcrumb_text() == "Accueil › Mes tranches"
    assert "aspirée" in window.statusBar().currentMessage()

    # Une deuxième fois : on demande avant d'écraser.
    calls["answer"] = False
    path.write_text("# version précédente\n" + path.read_text(), encoding="utf-8")
    window.grab_current()
    assert "lead-ma-balance.yaml" in calls["confirm"][-1]
    assert path.read_text(encoding="utf-8").startswith("# version précédente")


def test_aspirer_abandonne(setup, tmp_path) -> None:
    window, _, _ = setup
    window.connect_console("192.0.2.41")
    window.ask_grab_details = lambda captured, where: None
    window.grab_current()
    assert not (tmp_path / "data" / "inspireair" / "mes-tranches").exists()


def test_comparer_explique_les_ecarts(setup) -> None:
    window, _, calls = setup
    window.connect_console("192.0.2.41")
    open_snare(window)
    choose_channel(window, 3)
    window.compare_current()
    text = calls["inform"][0]
    assert "écarts entre « Caisse claire test » et Canal 3" in text
    assert "Gate — seuil : preset -28 dB, console -72.5 dB" in text


def test_comparer_apres_aspirer_identique(setup) -> None:
    window, _, calls = setup
    window.connect_console("192.0.2.41")
    window.ask_grab_details = lambda captured, where: dict(LEAD)
    window.grab_current()
    from inspireair.gui.library import scan_personal_library

    path, preset = scan_personal_library()["Guitares"][0]
    window.open_detail("Guitares", path, preset, "Lead")
    window.compare_current()
    assert calls["inform"][-1].startswith("✓ Canal 1 correspond au preset « Lead »")


def test_dialogue_aspirer_valeurs_et_validation(setup) -> None:
    from inspireair.gui.grab_dialog import GrabDialog, blocks_summary
    from inspireair.gui.library import scan_library

    _, preset = scan_library()["Batterie"][0]
    dialog = GrabDialog(preset, "12 · Lead Guitar", section="Guitares", element="Lead Guitar")
    assert dialog.values()["instrument"] == "Guitares"
    assert dialog.values()["element"] == "Lead Guitar"
    assert dialog.values()["style"] == "Ma balance"
    assert "EQ (" in blocks_summary(preset)
    dialog.element_combo.setCurrentText("")
    dialog._accept_if_valid()
    assert dialog.result() == 0 and "élément" in dialog.error.text()


def test_traduction_francaise_de_qt() -> None:
    from PySide6.QtCore import QCoreApplication

    from inspireair.gui.app import install_qt_french

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    if install_qt_french(app):
        assert QCoreApplication.translate("QMessageBox", "Show Details...") != "Show Details..."


# --- Bouton ↻ (relire les noms) -------------------------------------------------


def test_rafraichir_les_noms_des_tranches(setup) -> None:
    """Une tranche renommée dans X-Air Edit : ↻ met le sélecteur à jour."""
    window, fake, _ = setup
    assert not window.btn_refresh.isEnabled()
    window.connect_console("192.0.2.41")
    assert window.btn_refresh.isEnabled()
    assert window.channel_combo.itemText(4) == "Canal 5"
    fake.names[5] = "Bass DI"  # renommée dans X-Air Edit
    fake.names[12] = ""  # nom effacé
    window.refresh_channel_names()
    assert window.channel_combo.itemText(4) == "05 · Bass DI"
    assert window.channel_combo.itemText(11) == "Canal 12"
    assert window.statusBar().currentMessage() == "Noms des tranches à jour."


def test_rafraichir_console_perdue(setup) -> None:
    window, fake, calls = setup
    window.connect_console("192.0.2.41")
    fake.online = False
    window.refresh_channel_names()
    assert "ne répond pas" in calls["alert"][0]
    assert window.status_console.text() == "Console : non connectée"
    assert not window.btn_refresh.isEnabled()


def test_comparer_en_pro_ne_porte_que_sur_les_blocs_coches(setup) -> None:
    window, _, calls = setup
    window.connect_console("192.0.2.41")
    window.toggle_mode()  # Pro
    try:
        open_snare(window)
        for block, check in window.block_checks.items():
            check.setChecked(block == "gate")
        window.compare_current()
        lines = [line for line in calls["inform"][0].splitlines() if line.startswith("•")]
        assert lines and all(line.startswith("• Gate") for line in lines)
    finally:
        window.toggle_mode()


# --- Kit complet (par canal) ---------------------------------------------------

DRUMS = {1: "Kick 22", 2: "Snare 13", 3: "HiHat", 4: "Tom 12", 5: "Tom 13", 6: "Tom 14",
         7: "Tom 16", 8: "OH G/D", 9: "OH G/D", 12: "Lead Guitar"}


def open_kit(window):
    window.run_kit_dialog = lambda dialog: None  # ne bloque pas en test
    window.open_section("Batterie")
    assert window.kit_button is not None
    window.kit_button.click()
    dialog = window.kit_dialog
    dialog.kit_combo.setCurrentIndex(dialog.kit_combo.findText("Kit batterie Standard 9 micros"))
    return dialog


def elements_by_channel(dialog) -> dict[int, str]:
    return {channel: preset.element for channel, preset in dialog.plan()}


def test_kit_une_ligne_par_canal_noms_figes(setup) -> None:
    window, fake, _ = setup
    fake.names = dict(DRUMS)
    window.connect_console("192.0.2.41")
    dialog = open_kit(window)
    assert list(dialog.rows) == [*range(1, 17), 17]  # canaux fixes, dans l'ordre
    assert elements_by_channel(dialog) == {
        1: "Grosse caisse", 2: "Caisse claire", 3: "Charley", 4: "Tom alto 12",
        5: "Tom médium 13", 6: "Tom basse 14", 7: "Tom basse 16", 8: "Overhead", 9: "Overhead",
    }
    # La paire d'overheads devient deux tranches nommées G et D.
    assert dialog.element_on(8).config.name == "OH G"
    assert dialog.element_on(9).config.name == "OH D"
    assert dialog.element_on(12) is None  # Lead Guitar : rien
    assert dialog.hint.text() == "9 canaux à envoyer, 8 non touchés."
    assert not dialog.undo_button.isEnabled()
    assert "Aucun kit envoyé" in dialog.undo_button.toolTip()


def test_kit_pousse_tout_puis_annule(setup) -> None:
    window, fake, calls = setup
    fake.names = dict(DRUMS)
    window.connect_console("192.0.2.41")
    dialog = open_kit(window)
    dialog.push_requested.emit()
    assert "sur 9 canaux" in calls["confirm"][0]
    assert "• Grosse caisse · Micro unique → 01 · Kick 22" in calls["confirm"][0]
    touched = sorted({address.split("/")[2] for address, _ in fake.pushed})
    assert touched == [f"{n:02d}" for n in range(1, 10)]
    assert "Kit envoyé : 9 canaux" in dialog.status.text()
    assert dialog.undo_button.isEnabled()

    fake.pushed.clear()
    dialog.undo_requested.emit()
    assert "9 canaux" in calls["confirm"][1]
    assert sorted({a.split("/")[2] for a, _ in fake.pushed}) == [f"{n:02d}" for n in range(1, 10)]
    assert "Kit annulé" in dialog.status.text()


def test_kit_choix_manuel_et_nom_suspect_meme_en_pro(setup) -> None:
    window, fake, calls = setup
    fake.names = dict(DRUMS)
    window.connect_console("192.0.2.41")
    window.toggle_mode()  # Pro : pas de confirmation… sauf nom suspect
    try:
        dialog = open_kit(window)
        snare = dialog.element_on(2)
        dialog.choose(2, None)
        dialog.choose(12, snare)  # caisse claire sur « Lead Guitar »
        assert dialog.rows[12][1].text() == "⚠ nom différent"
        assert "1 nom à vérifier" in dialog.hint.text()
        calls["answer"] = False
        dialog.push_requested.emit()
        assert "⚠ Nom différent" in calls["confirm"][0] and "« Lead Guitar »" in calls["confirm"][0]
        assert fake.pushed == []
    finally:
        window.toggle_mode()


def test_kit_seulement_quelques_elements_et_hors_connexion(setup) -> None:
    window, fake, calls = setup
    dialog = open_kit(window)  # pas de console : on peut préparer, pas envoyer
    assert not dialog.push_button.isEnabled()
    assert dialog.hint.text().startswith("Connectez d'abord la console")
    dialog.clear()
    window.connect_console("192.0.2.41")
    assert not dialog.push_button.isEnabled()
    assert dialog.hint.text() == "Choisissez au moins un élément à envoyer."
    kick = next(p for p in dialog.menu if p.element == "Grosse caisse" and p.style == "Standard")
    dialog.choose(1, kick)
    assert dialog.push_button.isEnabled()
    dialog.push_requested.emit()
    assert "sur 1 canal ?" in calls["confirm"][0]
    assert sorted({a.split("/")[2] for a, _ in fake.pushed}) == ["01"]


def test_confirmation_au_dessus_de_la_fenetre_du_kit(setup) -> None:
    """Le message de confirmation doit s'ouvrir sur la fenêtre modale active."""
    from PySide6.QtWidgets import QApplication

    window, _, _ = setup
    dialog = open_kit(window)
    original = QApplication.activeModalWidget
    QApplication.activeModalWidget = staticmethod(lambda: dialog)
    try:
        assert window.dialog_parent() is dialog
    finally:
        QApplication.activeModalWidget = original
    assert window.dialog_parent() is window


def test_boutons_desactives_ont_un_style(setup) -> None:
    from inspireair.gui.theme import DARK_QSS

    assert "QPushButton#MesTranches:disabled" in DARK_QSS
    assert "QPushButton:disabled" in DARK_QSS


def test_pas_de_bouton_kit_sans_kit(setup) -> None:
    window, _, _ = setup
    window.open_section("Cuivres & Vents")  # aucun kit ne touche cette section
    assert window.kit_button is None


def test_kit_elements_non_reconnus_non_places(setup) -> None:
    """Un élément sans nom correspondant n'écrase pas un élément reconnu ; il reprend
    le canal du fichier s'il est libre, signalé « ⚠ nom différent » (13/12)."""
    window, fake, _ = setup
    fake.names = {4: "Tom Medium", 5: "Tom Alto", 6: "Kick", 7: "Blabla", 8: "HiHat",
                  9: "Overhd G", 10: "Overhd D", 12: "Snare 13"}
    window.connect_console("192.0.2.41")
    dialog = open_kit(window)
    assert elements_by_channel(dialog) == {
        4: "Tom médium 13", 5: "Tom alto 12", 6: "Grosse caisse", 7: "Tom basse 16",
        8: "Charley", 9: "Overhead", 10: "Overhead", 12: "Caisse claire",
    }
    # Tom basse 14 : son canal du fichier (6) est pris par la grosse caisse reconnue.
    assert "Non placés" in dialog.status.text() and "Tom basse 14" in dialog.status.text()
    assert "nom différent" in dialog.rows[7][1].text()


def test_titres_de_section_ne_se_superposent_pas(setup) -> None:
    """Retour terrain du 12 décembre : « Voixres & Vents », « Batterie & Vents »."""
    from PySide6.QtWidgets import QLabel

    window, _, _ = setup
    for section in ["Cuivres & Vents", "Voix", "Batterie", "Guitares", "Batterie"]:
        window.open_section(section)
        QtWidgets.QApplication.processEvents()
        page = window.section_layout.parentWidget()
        titles = [
            label.text() for label in page.findChildren(QLabel)
            if label.objectName() == "Title" and label.parent() is not None
        ]
        assert titles == [section], titles
    kit_buttons = [b for b in page.findChildren(QtWidgets.QPushButton) if b.text() == "Kit complet…"]
    assert len(kit_buttons) == 1



# --- Kit v3 : paires, libellés, tranche neutre, styles, kit libre ------------------


def menu_labels(dialog, channel=1) -> list[str]:
    combo = dialog.rows[channel][0]
    return [combo.itemText(i) for i in range(combo.count())]


def test_kit_menus_du_style_avec_rien_neutre_et_paires(setup) -> None:
    window, _, _ = setup
    dialog = open_kit(window)  # Standard
    labels = menu_labels(dialog)
    assert labels[0] == "— rien (canal non touché) —"
    assert labels[1] == "↺ Tranche neutre (remise à zéro)"
    assert not any("Funk sec" in label for label in labels)  # style du kit seulement
    assert "Charley · Standard  « Hi-Hat »" in labels  # le Hi-Hat se reconnaît
    assert "Overhead G · Paire A-B · Standard  « OH G »" in labels
    assert "Overhead D · Paire A-B · Standard  « OH D »" in labels
    assert dialog.rows[12][1].text() == "non touché"


def test_kit_libre_et_styles_meles_proposent_toute_la_batterie(setup) -> None:
    window, _, _ = setup
    window.run_kit_dialog = lambda dialog: None
    window.open_section("Batterie")
    window.kit_button.click()
    dialog = window.kit_dialog
    # Neutralité : « Kit libre » en premier et sélectionné à l'ouverture.
    assert dialog.kit_combo.currentIndex() == 0
    assert dialog.kit.free and dialog.plan() == []
    labels = menu_labels(dialog)
    # Toute la batterie de la bibliothèque, tous styles confondus.
    drums = {p.element for _, p in window.library["Batterie"]}
    assert all(any(element in label for label in labels) for element in drums)
    assert any("Standard" in label for label in labels)


def test_kit_tranche_neutre_remet_a_zero_sans_alerte(setup) -> None:
    window, fake, calls = setup
    fake.names = dict(DRUMS)
    window.connect_console("192.0.2.41")
    dialog = open_kit(window)
    dialog.clear()
    dialog.choose(12, dialog.neutral)  # « Lead Guitar » : remise à zéro
    assert dialog.rows[12][1].text() == "remise à zéro" and dialog.mismatches() == []
    dialog.push_requested.emit()
    assert "• Tranche neutre · RAZ → 12 · Lead Guitar" in calls["confirm"][0]
    assert "Les 16 autres canaux ne sont pas touchés." in calls["confirm"][0]
    sent = dict(fake.pushed)
    assert sent["/ch/12/gate/on"] == 0 and sent["/ch/12/dyn/on"] == 0
    assert sent["/ch/12/config/name"] == ""  # remise à zéro : nom effacé (choix A du 12/12)
    assert "/ch/12/config/color" not in sent  # couleur laissée telle quelle


def test_kit_noms_a_jour_apres_envoi(setup) -> None:
    """Capture du 12/12 : la confirmation et les ⚠ doivent parler des mêmes noms."""
    window, fake, calls = setup
    fake.names = dict(DRUMS)
    window.connect_console("192.0.2.41")
    dialog = open_kit(window)
    dialog.push_requested.emit()  # renomme 8 et 9 en « OH G » / « OH D »
    assert dialog.rows[8][2].text() == "OH G" and dialog.rows[9][2].text() == "OH D"
    assert dialog.mismatches() == []
    dialog.push_requested.emit()
    assert "⚠" not in calls["confirm"][1]


# --- Annuler à plusieurs niveaux ---------------------------------------------------


def test_annuler_plusieurs_fois_retrouve_l_origine(setup) -> None:
    window, _, _ = setup
    window.connect_console("192.0.2.41")
    choose_channel(window, 2)
    for path, preset in window.library["Batterie"]:
        if preset.element in ("Grosse caisse", "Caisse claire"):
            window.open_detail("Batterie", path, preset, preset.style)
            window.push_current()
    assert window.console.undo_depth(2) == 2
    assert "encore 2 retours possibles" in window.btn_undo.toolTip()

    window.undo_current()
    assert "Encore 1 retour possible." in window.statusBar().currentMessage()
    assert "dernier retour possible" in window.btn_undo.toolTip()
    window.undo_current()
    assert "état d'origine" in window.statusBar().currentMessage()
    assert not window.btn_undo.isEnabled()


def test_kits_empiles_puis_refus_si_canal_retouche(setup) -> None:
    window, fake, calls = setup
    fake.names = dict(DRUMS)
    window.connect_console("192.0.2.41")
    dialog = open_kit(window)
    dialog.push_requested.emit()
    dialog.push_requested.emit()  # deux kits envoyés
    assert len(window.kit_history()) == 2
    assert "Encore 1 kit avant lui." in dialog.undo_button.toolTip()

    # Canal 2 retouché seul après le dernier kit : Annuler le kit refuse et explique.
    open_snare(window)
    choose_channel(window, 2)
    window.push_current()
    assert not dialog.undo_button.isEnabled()
    assert "retouché seul" in dialog.undo_button.toolTip()
    window.undo_kit()
    assert "annulez d'abord ce canal" in calls["alert"][-1]

    window.undo_current()  # on annule d'abord la caisse claire seule…
    assert dialog.undo_button.isEnabled()
    dialog.undo_requested.emit()  # … puis le 2e kit
    assert "Encore 1 kit annulable." in dialog.status.text()
    dialog.undo_requested.emit()  # … puis le 1er
    assert window.kit_history() == []
    assert not dialog.undo_button.isEnabled()


def test_cadre_console_regroupe_les_gestes_du_canal(setup) -> None:
    from PySide6.QtWidgets import QFrame

    window, _, _ = setup
    box = window.findChild(QFrame, "ConsoleBox")
    assert box is not None
    for widget in (window.channel_combo, window.btn_refresh, window.btn_grab,
                   window.btn_compare, window.btn_push, window.btn_undo):
        assert box.isAncestorOf(widget)
    assert not box.isAncestorOf(window.btn_mes_tranches)  # côté bibliothèque



def test_confirmation_d_annuler_indique_les_retours_restants(setup) -> None:
    window, _, calls = setup
    window.connect_console("192.0.2.41")
    open_snare(window)
    choose_channel(window, 4)
    window.push_current()
    window.push_current()
    window.undo_current()
    assert "2 retours possibles sur ce canal, celui-ci compris." in calls["confirm"][-1]
    window.undo_current()
    assert "C'est le dernier retour possible" in calls["confirm"][-1]


def test_confirmation_d_annuler_le_kit_indique_les_kits_restants(setup) -> None:
    window, fake, calls = setup
    fake.names = dict(DRUMS)
    window.connect_console("192.0.2.41")
    dialog = open_kit(window)
    dialog.push_requested.emit()
    dialog.push_requested.emit()
    dialog.undo_requested.emit()
    assert "2 kits annulables à la suite, celui-ci compris." in calls["confirm"][-1]
    dialog.undo_requested.emit()
    assert "C'est le dernier kit annulable." in calls["confirm"][-1]


# --- Retour terrain : kit de 17 canaux sur une vraie console (≈ 10-15 s) ----------


def test_kit_lent_affiche_envoi_en_cours_puis_kit_envoye(tmp_path, monkeypatch) -> None:
    """Vrai mode arrière-plan, console lente : jamais « Connectez d'abord » pendant l'envoi."""
    import threading
    import time

    from PySide6.QtCore import QCoreApplication, QThreadPool

    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    QSettings.setPath(QSettings.Format.NativeFormat, QSettings.Scope.UserScope, str(tmp_path / "qt"))
    QSettings("InspireAir", "InspireAir").clear()
    gate = threading.Event()

    class SlowXR18(FakeXR18):
        def push(self, items):
            gate.wait(5)  # la « console » ne répond que quand le test le décide
            return super().push(items)

    fake = SlowXR18("192.0.2.41")
    fake.names = dict(DRUMS)
    controller = ConsoleController(client_factory=lambda host: fake, snapshot_dir=tmp_path / "s")
    window = InspireAirWindow(console=controller)
    window.confirm = lambda *args: True

    def pump(condition, seconds=5.0):
        end = time.monotonic() + seconds
        while not condition() and time.monotonic() < end:
            QThreadPool.globalInstance().waitForDone(20)
            QCoreApplication.processEvents()

    window.connect_console("192.0.2.41")
    pump(lambda: controller.is_connected)
    dialog = open_kit(window)
    dialog.push_requested.emit()
    pump(lambda: controller.busy, 2)
    QCoreApplication.processEvents()
    assert dialog.hint.text() == "Envoi en cours vers la console… patientez."
    assert "environ" in dialog.status.text() and "secondes" in dialog.status.text()
    gate.set()
    pump(lambda: "Kit envoyé" in dialog.status.text())
    assert "Kit envoyé : 9 canaux" in dialog.status.text()
    assert not dialog.hint.text().startswith(("Envoi en cours", "Connectez"))
    window.close()


def test_kit_en_echec_le_dit_dans_la_fenetre(setup) -> None:
    window, fake, calls = setup
    fake.names = dict(DRUMS)
    window.connect_console("192.0.2.41")
    dialog = open_kit(window)
    original = fake.capture

    def capture(channel, nodes=None):
        if channel == 7:
            raise XAirError("pas de réponse")
        return original(channel, nodes)

    fake.capture = capture
    dialog.push_requested.emit()
    assert dialog.status.text().startswith("✖ Envoi du kit impossible : Capture du snapshot undo")
    assert "canal 7" in calls["alert"][-1] and fake.pushed == []


# --- Plan correctif, revue Mistral n° 3 (lot A) --------------------------------


def test_relecture_des_noms_qui_echoue_apres_un_envoi_reussi(setup, monkeypatch) -> None:
    """A2 : l'envoi a réussi ; la relecture des noms plante → message, pas de silence."""
    from inspireair import services

    window, fake, calls = setup
    window.connect_console("192.0.2.41")
    open_snare(window)
    choose_channel(window, 2)

    def boom(client, channels=None):
        raise RuntimeError("imprévu")

    monkeypatch.setattr(services, "read_channel_names", boom)
    window.push_current()
    assert fake.pushed  # l'envoi est bien parti
    assert window.btn_undo.isEnabled()  # et reste annulable
    assert calls["alert"] and "noms des tranches" in calls["alert"][-1]
    assert not window.console.busy


def test_erreur_imprevue_pendant_un_geste_toujours_signalee(setup, monkeypatch) -> None:
    """A3, défense en profondeur : toute erreur imprévue donne un message."""
    from inspireair import services

    window, _, calls = setup
    window.connect_console("192.0.2.41")
    open_snare(window)
    choose_channel(window, 2)

    def boom(*args, **kwargs):
        raise IndexError("hors liste")

    monkeypatch.setattr(services, "push_preset", boom)
    window.push_current()
    assert calls["alert"] and "hors liste" in calls["alert"][-1]
    assert not window.console.busy


def test_annuler_sur_une_autre_console_previent_meme_en_pro(setup) -> None:
    """G1 (revue Mistral n° 4) : prévenir, sans bloquer, si la sauvegarde vient d'ailleurs."""
    from dataclasses import replace

    window, fake, calls = setup
    window.connect_console("192.0.2.41")
    assert fake.console_name == "XR18-Salle"
    open_snare(window)
    choose_channel(window, 2)
    if window.mode != "pro":
        window.toggle_mode()
    window.push_current()
    # Même adresse IP, mais une autre console (autre salle, autre box…).
    window.console.info = replace(window.console.info, name="XR18-Autre")
    calls["answer"] = False
    pushed = len(fake.pushed)
    window.undo_current()
    assert calls["confirm"] and "XR18-Salle" in calls["confirm"][-1]
    assert len(fake.pushed) == pushed  # refusé : rien envoyé
    calls["answer"] = True
    window.undo_current()
    assert len(fake.pushed) > pushed  # accepté : restauré quand même


def test_etat_du_controleur_modifie_dans_le_fil_de_l_interface(tmp_path) -> None:
    """G2 (revue Mistral n° 4) : connexion et « occupé » ne changent que dans le fil
    de l'interface ; les tâches de fond le demandent par signal."""
    import time

    from PySide6.QtCore import QCoreApplication, QThread, QThreadPool

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    fake = FakeXR18("192.0.2.41")
    writes: list[tuple[str, bool]] = []

    class Spy(ConsoleController):
        def __setattr__(self, name, value):
            if name in ("client", "info", "busy"):
                writes.append((name, QThread.currentThread() is app.thread()))
            super().__setattr__(name, value)

    controller = Spy(client_factory=lambda host: fake, snapshot_dir=tmp_path)
    done: list[str] = []
    controller.task_done.connect(lambda kind, report: done.append(kind))

    def wait(predicate) -> None:
        deadline = time.monotonic() + 5
        while not predicate() and time.monotonic() < deadline:
            QThreadPool.globalInstance().waitForDone(20)
            QCoreApplication.processEvents()

    controller.connect_to("192.0.2.41")
    wait(lambda: controller.is_connected and not controller.busy)
    from inspireair.gui.library import scan_library

    _, preset = scan_library()["Batterie"][0]
    controller.push(preset, 5)
    wait(lambda: done and not controller.busy)
    fake.online = False
    controller.push(preset, 6)  # console muette → déconnexion depuis la tâche de fond
    wait(lambda: not controller.is_connected and not controller.busy)
    assert writes and all(in_gui for _, in_gui in writes), writes


def test_kit_sur_console_sans_aucun_nom_suit_le_fichier(setup, test_kit) -> None:
    """Retour terrain du 13/12 : console remise à zéro (aucune tranche nommée) →
    le kit se place d'après son fichier, au lieu de ne rien placer du tout."""
    window, fake, _ = setup
    fake.names = {channel: "" for channel in range(1, 18)}
    window.connect_console("192.0.2.41")
    window.run_kit_dialog = lambda dialog: None
    window.open_section("Batterie")
    window.kit_button.click()
    dialog = window.kit_dialog
    dialog.kit_combo.setCurrentIndex(dialog.kit_combo.findText(TEST_KIT_NAME))
    placed = elements_by_channel(dialog)
    assert sorted(placed) == list(range(1, 18))
    assert placed[1] == "Basse" and placed[3] == "Grosse caisse" and placed[17] == "Clavier polyvalent"
    assert dialog.status.text() == "Éléments placés d'après le fichier du kit."


def test_kit_nom_inconnu_reprend_le_canal_du_fichier_s_il_est_libre(setup, test_kit) -> None:
    """Retour terrain du 13/12 : une tranche au nom inconnu ne doit pas faire sauter
    l'élément prévu pour elle dans le fichier du kit."""
    window, fake, _ = setup
    fake.names = {1: "Truc", 3: "Kick 22", 8: "Snare 13", 17: "Machin"}
    window.connect_console("192.0.2.41")
    window.run_kit_dialog = lambda dialog: None
    window.open_section("Batterie")
    window.kit_button.click()
    dialog = window.kit_dialog
    dialog.kit_combo.setCurrentIndex(dialog.kit_combo.findText(TEST_KIT_NAME))
    placed = elements_by_channel(dialog)
    assert sorted(placed) == list(range(1, 18))
    assert placed[1] == "Basse" and placed[17] == "Clavier polyvalent"


TEST_KIT_NAME = "Kit complet 17 tranches (test)"


@pytest.fixture
def test_kit(monkeypatch):
    """Ajoute aux kits livrés le kit de test 17 tranches (jamais livré)."""
    from inspireair.gui import actions
    from inspireair.kit import list_kits, load_kit_info

    extra = load_kit_info(Path(__file__).parent / "data" / "kit-complet-17-tranches.yaml")

    def with_test_kit(section=None):
        kits = list_kits(section=section)
        return kits + [extra] if section is None or section in extra.sections else kits

    monkeypatch.setattr(actions, "list_kits", with_test_kit)


# --- Lot 1 du 15 décembre 2026 : un envoi incomplet ne passe jamais pour réussi ---


def test_reglages_non_confirmes_signales_et_annuler_gardable(setup) -> None:
    window, fake, calls = setup
    window.connect_console("192.0.2.41")
    open_snare(window)
    choose_channel(window, 2)
    window.push_current()
    assert calls["alert"] == []  # tout confirmé : aucun message en plus
    push = fake.push
    fake.push = lambda items: push([i for i in items if not i[0].endswith("/eq/1/g")]) or len(items)
    window.undo_current()
    assert "Restauration incomplète" in calls["alert"][-1]
    assert "EQ bande 1 — gain" in calls["alert"][-1]
    assert window.btn_undo.isEnabled()  # la sauvegarde est gardée
    fake.push = push
    window.undo_current()
    assert len(calls["alert"]) == 1 and not window.btn_undo.isEnabled()


def test_kit_interrompu_annulable_apres_reconnexion(setup) -> None:
    window, fake, calls = setup
    fake.names = dict(DRUMS)
    window.connect_console("192.0.2.41")
    dialog = open_kit(window)
    push = fake.push

    def cut(items):
        if items[0][0].startswith("/ch/03/"):
            raise OSError(101, "Network is unreachable")
        return push(items)

    fake.push = cut
    dialog.push_requested.emit()
    assert "Envoi interrompu" in dialog.status.text() and "3 canaux" in calls["alert"][-1]
    assert window.last_kit_channels() == [1, 2, 3]
    assert not window.console.is_connected
    fake.push = push
    window.connect_console("192.0.2.41")
    dialog.undo_requested.emit()
    assert "Kit annulé : 3 canaux restaurés." in dialog.status.text()
    assert window.kit_history() == []


def test_blocs_du_mode_pro_visibles_et_cliquables(setup) -> None:
    """Un bloc se lit d'un coup d'œil : coche et azur s'il part, gris sinon."""
    window, fake, _ = setup
    window.connect_console("192.0.2.41")
    window.toggle_mode()  # Pro
    try:
        open_snare(window)
        assert [chip.text() for chip in window.block_checks.values()] == [
            "✓ Nom/couleur", "✓ HPF", "✓ EQ", "✓ Comp", "✓ Gate"
        ]
        chip = window.block_checks["config"]
        chip.click()
        assert chip.text() == "Nom/couleur" and "Ne sera pas envoyé" in chip.toolTip()
        window.push_current()
        assert fake.pushed and not any("/config/" in address for address, _ in fake.pushed)
        chip.click()
        assert chip.text() == "✓ Nom/couleur"
    finally:
        window.toggle_mode()  # retour Novice


def test_version_installee_en_bas_de_la_fenetre(monkeypatch, tmp_path):
    """Point 2.0 : voir d'un coup d'œil si la mise à jour est passée."""
    from inspireair.gui import window as window_module

    QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    QSettings.setPath(QSettings.Format.NativeFormat, QSettings.Scope.UserScope, str(tmp_path))
    monkeypatch.setattr(window_module, "version_label", lambda: "0.1.2 (4769efc)")
    controller = ConsoleController(
        client_factory=lambda host: FakeXR18(host), discover_fn=list, synchronous=True
    )
    window = InspireAirWindow(console=controller)
    assert window.version_label.text() == "InspireAir 0.1.2 (4769efc)"


# --- Annuler montre la date et prévient avant d'écraser (essai du 1er janvier 2027) ---


def age_snapshots(tmp_path, channels) -> None:
    """Vieillit la dernière sauvegarde de ces canaux (15 décembre 2026)."""
    for channel in channels:
        path = max((tmp_path / "snapshots").glob(f"undo-ch{channel:02d}-*.yaml"))
        lines = path.read_text(encoding="utf-8").splitlines()
        lines = ["saved_at: '2026-12-15T12:08:35+00:00'" if line.startswith("saved_at") else line
                 for line in lines]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_annuler_montre_l_heure_de_l_envoi(setup) -> None:
    window, _, calls = setup
    window.connect_console("192.0.2.41")
    open_snare(window)
    window.push_current()
    window.undo_current()
    assert "Envoyé aujourd'hui à" in calls["confirm"][-1] and "⚠" not in calls["confirm"][-1]


def test_annuler_previent_si_la_tranche_a_change_meme_en_pro(setup) -> None:
    window, fake, calls = setup
    window.connect_console("192.0.2.41")
    open_snare(window)
    window.toggle_mode()
    window.push_current()
    fake.pushed.append(("/ch/01/eq/2/g", 0.9))  # retouché à la main dans X-Air Edit
    before = len(fake.pushed)
    calls["answer"] = False
    window.undo_current()
    assert "La console a changé depuis cet envoi" in calls["confirm"][-1]
    assert "EQ bande 2" in calls["confirm"][-1]
    assert len(fake.pushed) == before and window.console.undo_depth(1) == 1  # rien envoyé


def test_annuler_un_vieux_kit_previent_meme_en_pro(setup, tmp_path) -> None:
    window, fake, calls = setup
    window.connect_console("192.0.2.41")
    window.toggle_mode()
    dialog = open_kit(window)
    window.push_kit()
    channels = window.last_kit_channels()
    age_snapshots(tmp_path, channels)
    fake.pushed.append((f"/ch/{channels[0]:02d}/config/name", "Mon travail"))
    before = len(fake.pushed)
    calls["answer"] = False
    dialog.undo_requested.emit()
    text = calls["confirm"][-1]
    assert "Envoi ancien : 15/12/2026" in text
    assert "La console a changé depuis cet envoi" in text and "(1 réglage)" in text
    assert len(fake.pushed) == before and window.last_kit_channels() == channels
    assert "patientez" not in dialog.status.text() and "en cours" not in dialog.status.text()
    calls["answer"] = True
    dialog.undo_requested.emit()
    assert window.last_kit_channels() == []


def test_annuler_console_perdue_pendant_la_verification(setup) -> None:
    window, fake, calls = setup
    window.connect_console("192.0.2.41")
    open_snare(window)
    window.push_current()
    fake.online = False
    window.undo_current()
    assert calls["alert"] and window.console.undo_depth(1) == 1
    assert not window.console.is_connected and not window.console.busy


def test_annuler_en_arriere_plan_verifie_puis_restaure(tmp_path, monkeypatch) -> None:
    """Dans les vrais fils : en Pro, l'annulation suit la vérification sans se perdre."""
    import time

    from PySide6.QtCore import QCoreApplication, QThreadPool

    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    QSettings.setPath(QSettings.Format.NativeFormat, QSettings.Scope.UserScope, str(tmp_path / "qt"))
    QSettings("InspireAir", "InspireAir").clear()
    fake = FakeXR18("192.0.2.41")
    controller = ConsoleController(client_factory=lambda host: fake, snapshot_dir=tmp_path / "undo")
    window = InspireAirWindow(console=controller)
    window.alert = lambda title, text: pytest.fail(text)
    window.confirm = lambda *args: pytest.fail("aucune confirmation attendue en Pro")

    def wait(predicate) -> None:
        deadline = time.monotonic() + 5
        while not predicate() and time.monotonic() < deadline:
            QThreadPool.globalInstance().waitForDone(20)
            QCoreApplication.processEvents()
        assert predicate()

    window.connect_console("192.0.2.41")
    wait(lambda: controller.is_connected and not controller.busy)
    open_snare(window)
    if window.mode != "pro":
        window.toggle_mode()
    window.push_current()
    wait(lambda: controller.undo_depth(1) == 1 and not controller.busy)
    window.undo_current()
    wait(lambda: controller.undo_depth(1) == 0 and not controller.busy)
    window.close()
