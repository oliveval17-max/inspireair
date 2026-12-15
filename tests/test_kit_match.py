"""Kits : lecture des fichiers livrés, association par les noms, undo de kit."""

from __future__ import annotations

import pytest
from console_fakes import with_pushed

from inspireair import services
from inspireair.kit import (
    _tokens,
    auto_assign,
    list_kits,
    match_score,
    name_matches,
)

# Les noms réels de la console du mainteneur (XR18, décembre 2026).
CONSOLE = {
    1: "Kick 22", 2: "Snare 13", 3: "HiHat", 4: "Tom 12", 5: "Tom 13", 6: "Tom 14",
    7: "Tom 16", 8: "OH G/D", 9: "OH G/D", 10: "Bass Guitar", 11: "Rythm Guitar",
    12: "Lead Guitar", 13: "Lead Vox", 14: "Chorus Vox", 15: "Percus", 16: "Cuivres",
    17: "Kybd G-D",
}


@pytest.fixture
def rock_kit():
    return next(kit for kit in list_kits(section="Batterie") if "9 micros" in kit.name)


def test_kits_livres(rock_kit) -> None:
    assert rock_kit.sections == {"Batterie"}
    assert len(rock_kit.plan) == 9
    # Seul le kit complet d'exemple touche aux voix.
    assert [kit.name for kit in list_kits(section="Voix")] == [
        "Kit complet Studio MVM (exemple de plan de scène)"
    ]
    assert list_kits(section="Cuivres & Vents") == []


def test_association_sur_la_console_du_mainteneur(rock_kit) -> None:
    presets = [preset for _, preset in rock_kit.plan]
    current = [channel for channel, _ in rock_kit.plan]
    assert auto_assign(presets, CONSOLE, current) == list(range(1, 10))


def test_association_batterie_branchee_dans_le_desordre(rock_kit) -> None:
    presets = [preset for _, preset in rock_kit.plan]
    names = {1: "OH G", 2: "OH D", 3: "Tom 16", 4: "Snare", 5: "Kick", 6: "HH",
             7: "Tom12", 8: "Tom 13", 9: "Tom 14"}
    assigned = auto_assign(presets, names, [0] * 9)
    by_element = {p.element: ch for p, ch in zip(presets, assigned, strict=True)}
    assert by_element["Grosse caisse"] == 5
    assert by_element["Caisse claire"] == 4
    assert by_element["Charley"] == 6
    assert by_element["Tom alto 12"] == 7
    assert by_element["Tom basse 16"] == 3
    assert sorted(assigned[-2:]) == [1, 2]  # les deux overheads


def test_sans_correspondance_le_canal_actuel_reste(rock_kit) -> None:
    presets = [preset for _, preset in rock_kit.plan]
    assert auto_assign(presets, {1: "Lead Vox"}, list(range(11, 20))) == list(range(11, 20))


def test_les_tailles_se_contredisent(rock_kit) -> None:
    tom14 = next(p for _, p in rock_kit.plan if p.element == "Tom basse 14")
    assert name_matches(tom14, "Tom 14")
    assert not name_matches(tom14, "Tom 16")
    assert match_score(tom14, "Tom 14") > match_score(tom14, "Tom")
    snare = next(p for _, p in rock_kit.plan if p.element == "Caisse claire")
    assert name_matches(snare, "Snare 13") and not name_matches(snare, "Lead Guitar")
    assert not name_matches(snare, "")


def test_tokens() -> None:
    assert _tokens("Tom12 / OH G-D") == ["tom", "12", "oh", "g", "d"]
    assert _tokens("Grosse Caisse") == ["grosse", "caisse"]


class Fake:
    host = "x"

    def __init__(self) -> None:
        self.pushed = []

    def ping(self):
        return True

    def push(self, items):
        self.pushed.extend(items)
        return len(items)

    def capture(self, channel, nodes=None):
        prefix = f"/ch/{channel:02d}"
        replies = {f"{prefix}/config": [f"Ch{channel}", 1, 0, 0], f"{prefix}/eq": [1],
                   f"{prefix}/eq/1": [2, 0.5, 0.5, 0.5]}
        return with_pushed(replies, self.pushed, prefix)


def test_kit_puis_annulation_du_kit(rock_kit, tmp_path) -> None:
    console = Fake()
    report = services.apply_kit(console, rock_kit.plan[:3], snapshot_dir=tmp_path)
    console.pushed.clear()
    undo = services.undo_kit(console, [c.channel for c in report.channels], snapshot_dir=tmp_path)
    assert [c.channel for c in undo.channels] == [1, 2, 3]
    assert {a.split("/")[2] for a, _ in console.pushed} == {"01", "02", "03"}


def test_annulation_du_kit_tout_ou_rien(tmp_path) -> None:
    """Une sauvegarde manquante : aucun canal n'est restauré."""
    console = Fake()
    services.apply_kit(console, [(1, list_kits()[0].plan[0][1])], snapshot_dir=tmp_path)
    console.pushed.clear()
    with pytest.raises(services.ServiceError, match="canal 2"):
        services.undo_kit(console, [1, 2], snapshot_dir=tmp_path)
    assert console.pushed == []


def test_association_noms_sans_taille_capture_du_12_decembre(rock_kit) -> None:
    """Noms relevés sur la capture du mainteneur : toms sans taille, kick sur le 6."""
    names = {4: "Tom Medium", 5: "Tom Alto", 6: "Kick", 7: "Blabla", 8: "HiHat",
             9: "Overhd G", 10: "Overhd D", 11: "Rythm Guitar", 12: "Snare 13"}
    presets = [preset for _, preset in rock_kit.plan]
    by_element: dict[str, list[int]] = {}
    for preset, channel in zip(presets, auto_assign(presets, names, [0] * 9), strict=True):
        by_element.setdefault(preset.element, []).append(channel)
    assert by_element["Grosse caisse"] == [6]
    assert by_element["Caisse claire"] == [12]
    assert by_element["Charley"] == [8]
    assert by_element["Tom alto 12"] == [5]
    assert by_element["Tom médium 13"] == [4]
    assert by_element["Tom basse 14"] == [0] and by_element["Tom basse 16"] == [0]  # non placés
    assert sorted(by_element["Overhead"]) == [9, 10]


def test_paire_overheads_en_g_et_d(rock_kit) -> None:
    from inspireair.kit import expand_kit_plan, split_pair

    oh = next(p for _, p in rock_kit.plan if p.element == "Overhead")
    left, right = split_pair(oh)
    assert (left.config.name, right.config.name) == ("OH G", "OH D")
    assert left.eq == oh.eq and left.config.color == oh.config.color  # mêmes réglages
    assert oh.config.name == "OH G/D"  # l'original n'est pas modifié
    expanded = expand_kit_plan(rock_kit.plan)
    assert [p.config.name for _, p in expanded[-2:]] == ["OH G", "OH D"]
    # Avec des tranches nommées OH G / OH D sur la console, chaque côté trouve le sien.
    presets = [p for _, p in expanded]
    assigned = auto_assign(presets, {3: "OH D", 4: "OH G"}, [0] * 9)
    assert assigned[-2:] == [4, 3]


def test_style_du_kit(rock_kit) -> None:
    from inspireair.kit import free_kit

    assert rock_kit.style == "Standard"
    from inspireair.kit import KitInfo

    mixed = [(1, p) for p in {p.style: p for _, p in rock_kit.plan}.values()]
    from dataclasses import replace

    from inspireair.gui.library import scan_library

    kick = next(p for _, p in scan_library()["Batterie"] if p.element == "Grosse caisse")
    autre = replace(kick, style="Funk sec")  # un second style (réglage d'un ami, par ex.)
    exemple = KitInfo(None, "Mélange", "", [*mixed, (2, autre)])
    assert exemple.style is None  # Standard + Funk sec : styles mêlés
    assert free_kit().style is None and free_kit().plan == []


def test_paire_posee_trois_fois_refusee(rock_kit) -> None:
    """C4 (revue Mistral n° 3) : 1 fois = G, 2 fois = G puis D ; 3 fois = refus clair."""
    from inspireair.kit import expand_kit_plan

    oh = next(p for _, p in rock_kit.plan if p.element == "Overhead")
    assert [p.config.name for _, p in expand_kit_plan([(9, oh)])] == ["OH G"]
    assert [p.config.name for _, p in expand_kit_plan([(9, oh), (10, oh)])] == ["OH G", "OH D"]
    with pytest.raises(ValueError, match="trois fois"):
        expand_kit_plan([(9, oh), (10, oh), (11, oh)])


# --- Retour terrain du 13/12 : kit complet sur une console déjà nommée --------

CONSOLE_MVM = {
    1: "Bass", 2: "Rototoms", 3: "Kick 22", 4: "Tom 16", 5: "Tom 14", 6: "Tom 13",
    7: "Tom 12", 8: "Snare 13", 9: "Hi-Hat", 10: "OH G", 11: "OH D", 12: "Guitar Rhy",
    13: "Guitar Lead", 14: "Lead Vox H", 15: "Lead Vox F", 16: "Choeurs", 17: "Keys",
}


def studio_kit():
    from inspireair.kit import KITS_ROOT, expand_kit_plan, load_kit

    return expand_kit_plan(load_kit(KITS_ROOT / "kit-complet-studio-mvm.yaml"))


def test_kit_complet_reconnu_sur_la_console_deja_nommee() -> None:
    """Les tranches gardaient les anciens noms (Bass, Guitar Rhy, Keys…) : tout doit
    quand même se placer, y compris basse, guitares et clavier."""
    plan = studio_kit()
    presets = [preset for _, preset in plan]
    assert auto_assign(presets, CONSOLE_MVM, [0] * len(presets)) == [c for c, _ in plan]


def test_familles_basse_guitares_clavier_percussions() -> None:
    by_element = {(p.instrument, p.element): p for _, p in studio_kit()}
    basse = by_element[("Guitares", "Basse")]
    rythmique = by_element[("Guitares", "Rythmique")]
    lead_gtr = by_element[("Guitares", "Lead")]
    clavier = by_element[("Claviers", "Clavier polyvalent")]
    roto = by_element[("Percussions", "Rototoms")]
    lead_vox = by_element[("Voix", "Lead")]
    for name in ("Bass", "Basse", "BASS GTR", "Bass Guitar"):
        assert name_matches(basse, name), name
    assert not name_matches(basse, "Kick")
    for name in ("Keys", "Keyboard", "Clavier", "Synth", "Kybd G-D", "Piano"):
        assert name_matches(clavier, name), name
    for name in ("Rototoms", "Roto", "Percus"):
        assert name_matches(roto, name), name
    # Guitares : « Guitar Rhy » va à la rythmique, « Guitar Lead » à la lead.
    assert match_score(rythmique, "Guitar Rhy") > match_score(lead_gtr, "Guitar Rhy")
    assert match_score(lead_gtr, "Guitar Lead") > match_score(rythmique, "Guitar Lead")
    assert match_score(rythmique, "Rythm Guitar") > match_score(lead_gtr, "Rythm Guitar")
    choeurs = by_element[("Voix", "Chœurs")]
    for name in ("Choeurs", "Chœurs", "Chorus", "BV 1"):
        assert name_matches(choeurs, name), name
    assert match_score(choeurs, "Choeurs") > match_score(lead_vox, "Choeurs")
    # Pas de confusion entre guitare lead et voix lead.
    assert not name_matches(lead_gtr, "Lead Vox H")
    assert not name_matches(lead_vox, "Lead Guitar")
