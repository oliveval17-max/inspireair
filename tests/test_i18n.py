"""Textes traduisibles : aucun texte d'interface ne doit rester « en dur ».

Pseudo-traduction (avec Qt ; la lecture du code est dans test_i18n_code.py) :
un traducteur de test transforme chaque texte en ⟦texte⟧, puis on parcourt les écrans d'une vraie séance. Tout
   texte d'interface resté en clair a été oublié par `tr()`. Les données
   (noms de presets, de styles, noms des tranches de la console) ne sont pas
   de l'interface : elles sont écartées.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess

import pytest

LETTERS = re.compile(r"[A-Za-zÀ-ÿ]{3,}")


# --- Pseudo-traduction --------------------------------------------------------

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets", exc_type=ImportError)

from PySide6.QtCore import QCoreApplication, QSettings, QTranslator
from PySide6.QtWidgets import QAbstractButton, QComboBox, QLabel, QWidget
from test_gui_console import INFO, FakeXR18

from inspireair.gui.app import InspireAirWindow
from inspireair.gui.connect_dialog import ConnectDialog
from inspireair.gui.console import ConsoleController
from inspireair.gui.grab_dialog import GrabDialog
from inspireair.gui.library import scan_library
from inspireair.kit import PAIR_SIDES, list_kits
from inspireair.taxonomy import ELEMENT_IDS, SECTIONS, STYLES, TESSITURES


class PseudoTranslator(QTranslator):
    """Traduit tout en ⟦texte⟧ (les emplacements {nom} restent intacts)."""

    def translate(self, context, source, disambiguation=None, n=-1):
        return f"⟦{source}⟧"

    def isEmpty(self) -> bool:
        return False


def visible_texts(widget: QWidget) -> list[str]:
    out = []
    for item in [widget, *widget.findChildren(QWidget)]:
        if isinstance(item, (QLabel, QAbstractButton)):
            out.append(item.text())
        if isinstance(item, QComboBox):
            out += [item.itemText(i) for i in range(item.count())]
        out.append(item.toolTip())
        if item.isWindow():
            out.append(item.windowTitle())
    return out


def data_texts(fake: FakeXR18) -> set[str]:
    data = {*SECTIONS, *STYLES, *TESSITURES, "Ma balance", *fake.names.values()}
    for section, items in scan_library().items():
        data.add(section)
        for _, p in items:
            for value in (p.element, p.variant, p.style, p.tessiture, p.notes):
                if value:
                    data.add(value)
            if p.config and p.config.name:
                data.add(p.config.name)
    for elements in ELEMENT_IDS.values():
        data.update(elements)
    for kit in list_kits():
        data.update({kit.name, kit.notes})
    # Paires stéréo coupées en deux par le kit : « Overhead G » / « OH G »,
    # « Chœurs L » / « Chœurs R » (tous les côtés que connaît le kit).
    sides = {side for _, left, right in PAIR_SIDES for side in (left, right)}
    data |= {f"{d} {side}" for d in list(data) if d for side in sides}
    return data


def oublis(texts, data: set[str]) -> set[str]:
    found = set()
    for text in texts:
        text = text.strip()
        if not text or "⟦" in text or not LETTERS.search(text):
            continue
        if text.startswith("InspireAir "):  # nom + numéro de version
            continue
        parts = [x.strip(" «»") for x in re.split(r" · |  ", text) if x.strip(" «»")]
        # Un texte d'interface qui serait par hasard un morceau d'une donnée courte
        # passerait au travers : seuls les longs textes (notes) tolèrent l'extrait.
        if text in data or any(text in d for d in data if d and len(d) > 80):
            continue
        if all(x in data or not LETTERS.search(x) for x in parts):
            continue
        found.add(text)
    return found


@pytest.fixture
def pseudo(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    QSettings.setPath(
        QSettings.Format.NativeFormat, QSettings.Scope.UserScope, str(tmp_path / "qt")
    )
    QSettings("InspireAir", "InspireAir").clear()
    translator = PseudoTranslator()
    app.installTranslator(translator)
    assert QCoreApplication.translate("", "Canal cible") == "⟦Canal cible⟧"
    yield tmp_path
    app.removeTranslator(translator)


def test_aucun_texte_d_interface_oublie(pseudo):
    fake = FakeXR18("192.0.2.41")
    fake.names = {1: "Kick", 3: "HiHat", 12: "Lead Guitar", 17: "Kybd G-D"}
    controller = ConsoleController(
        client_factory=lambda host: fake,
        discover_fn=lambda: [INFO],
        synchronous=True,
        snapshot_dir=pseudo / "snapshots",
    )
    window = InspireAirWindow(console=controller)
    messages: list[str] = []
    window.confirm = lambda title, text, yes_label=None: messages.extend([title, text]) or True
    window.alert = lambda title, text: messages.extend([title, text])
    window.inform = lambda title, text, details=None: messages.extend([title, text])
    texts: list[str] = []

    def scan(widget):
        texts.extend(visible_texts(widget))

    scan(window)
    window.connect_console("192.0.2.41")
    scan(window)
    path, preset = scan_library()["Batterie"][0]
    window.open_section("Batterie")
    scan(window)
    window.open_detail("Batterie", path, preset, "T")
    scan(window)
    window.push_current()
    texts.append(window.statusBar().currentMessage())
    window.undo_current()
    texts.append(window.statusBar().currentMessage())
    window.compare_current()
    window.toggle_mode()
    window.open_detail("Batterie", path, preset, "T")
    scan(window)
    window.toggle_mode()
    window.open_personal()
    scan(window)
    window.run_kit_dialog = lambda dialog: None
    window.open_section("Batterie")
    window.kit_button.click()
    scan(window.kit_dialog)
    dialog = ConnectDialog(controller, "", window)
    dialog.start_search()
    scan(dialog)
    scan(GrabDialog(preset, "12 · Lead Guitar", parent=window))
    texts.extend(messages)

    restants = oublis(texts, data_texts(fake))
    assert not restants, "Textes non traduisibles : " + " | ".join(sorted(restants))


# --- Chargement d'une vraie langue ----------------------------------------------


def test_langue_choisie_par_variable(monkeypatch):
    from inspireair.i18n import ui_language

    monkeypatch.setenv("INSPIREAIR_LANG", "EN_us")
    assert ui_language() == "en"


def test_langue_non_traduite_reste_en_francais(tmp_path):
    from inspireair.i18n import install_translation, tr

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    assert install_translation(app, "zz", tmp_path) == "fr"
    assert install_translation(app, "fr", tmp_path) == "fr"
    assert tr("Canal cible") == "Canal cible"


@pytest.mark.skipif(not shutil.which("pyside6-lrelease"), reason="outil lrelease absent")
def test_fichier_de_langue_compile_puis_charge(tmp_path):
    """Aller-retour complet : .ts → .qm → texte traduit, emplacements {nom} intacts."""
    from inspireair.i18n import install_translation, tr

    ts = tmp_path / "inspireair_en.ts"
    ts.write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE TS>\n'
        '<TS version="2.1" language="en" sourcelanguage="fr"><context><name></name>'
        "<message><source>Canal cible</source><translation>Target channel</translation></message>"
        "<message><source>{count} canaux</source><translation>{count} channels</translation></message>"
        "</context></TS>\n",
        encoding="utf-8",
    )
    subprocess.run(
        ["pyside6-lrelease", str(ts), "-qm", str(tmp_path / "inspireair_en.qm")],
        check=True,
        capture_output=True,
    )
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    before = set(app.findChildren(QTranslator))
    try:
        assert install_translation(app, "en", tmp_path) == "en"
        assert tr("Canal cible") == "Target channel"
        assert tr("{count} canaux").format(count=3) == "3 channels"
    finally:
        for translator in set(app.findChildren(QTranslator)) - before:
            app.removeTranslator(translator)
    assert tr("Canal cible") == "Canal cible"
