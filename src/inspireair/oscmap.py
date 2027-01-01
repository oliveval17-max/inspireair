"""Traduction preset -> adresses OSC X-Air (cartographie communautaire, non officielle).

Constats établis par les outils de référence XAirGetScene/XAirSetScene
(P. Maillot / K. Mitchell) et une scène .scn authentique :
- le nœud du compresseur d'une tranche s'appelle **/dyn** et non /comp ;
- les feuilles EQ d'une bande sont /type, /f, /g, /q ;
- le HPF se trouve dans le nœud **preamp** (/ch/NN/preamp/hpon, /preamp/hpf) ;
- le gain d'entrée vit dans le nœud séparé **/headamp/NN**, jamais touché ;
- la configuration est {name, color, insrc, rtnsrc} : pas d'icône en OSC, et
  la source (insrc/rtnsrc) n'est jamais modifiée ;
- le mode du gate + sa clé (keysrc) ne sont pas écrasés par nos presets :
  on ne pousse que ce que le preset porte.

Garde-fous conservés : aucune adresse /headamp, /preamp/trim, /mix n'est émise,
et le gate est toujours le dernier bloc envoyé.
"""

from __future__ import annotations

from typing import Any

from .codecs import decode_value, encode_value
from .model import PUSH_ORDER, Preset

OscValue = str | float | int
OscItem = tuple[str, OscValue]

MAX_CHANNELS = 18

# Champ X-Air présents dans la captation de nœud, utilisés pour décoder les réponses.
NODE_FIELDS: dict[str, list[str]] = {
    "config": ["name", "color", "insrc", "rtnsrc"],
    "preamp": ["trim", "rtnsw", "invert", "hpon", "hpf"],
    "gate": ["on", "mode", "thr", "range", "attack", "hold", "release", "keysrc"],
    "dyn": ["on", "mode", "det", "env", "thr", "ratio", "knee", "mgain", "attack", "hold", "release", "mix", "keysrc", "auto"],
    "eq": ["on"],
    "eq/{band}": ["type", "f", "g", "q"],
}


SWITCH_FIELDS = frozenset({"on", "hpon"})
"""Seuls champs que la console peut rendre en texte ON/OFF. Surtout pas « name » :
une tranche peut s'appeler « ON » ou « Off » (revue Mistral n° 5, H1)."""

LAST_RESTORED_FIELD = {
    "config": "color",
    "preamp": "hpf",
    "gate": "release",
    "dyn": "mix",
    "eq": "on",
    "eq/{band}": "q",
}
"""Dernier champ de chaque nœud qu'Annuler rejoue. Ce qui suit (keysrc, auto…)
n'est jamais restauré : son absence ne rend pas une sauvegarde incomplète."""


AUX_RETURN_UNSUPPORTED = frozenset({"hpf", "gate", "comp"})
"""Blocs absents du retour aux (canaux 17-18, entrée stéréo /rtn/aux) :
ni coupe-bas (HPF), ni gate, ni compresseur sur cette tranche (confirmé sur
XR18 : l'onglet Input d'X-Air Edit n'y montre que source, Gain et USB Trim)."""


def is_aux_return(channel: int) -> bool:
    return channel in (17, 18)


def unsupported_blocks(channel: int) -> frozenset[str]:
    """Blocs qu'un canal ne possède pas (ignorés au push, jamais interrogés)."""
    return AUX_RETURN_UNSUPPORTED if is_aux_return(channel) else frozenset()


def channel_prefix(channel: int) -> str:
    """Préfixe OSC d'une tranche : 1-16 -> /ch/NN, 17-18 -> /rtn/aux."""
    if not 1 <= channel <= MAX_CHANNELS:
        raise ValueError(f"canal {channel} hors plage 1-{MAX_CHANNELS}")
    if channel <= 16:
        return f"/ch/{channel:02d}"
    return "/rtn/aux"


COMP_FIELDS = ("thr", "ratio", "attack", "hold", "release", "knee", "mgain", "mix")
GATE_FIELDS = ("thr", "range", "attack", "hold", "release")


def _switched(switch: str, on: bool, values: list[OscItem]) -> list[OscItem]:
    """Réglages d'un bloc et son interrupteur, dans l'ordre sûr en live.

    On allume en DERNIER (le bloc ne travaille jamais avec les anciens seuils)
    et on coupe en PREMIER.
    """
    return [*values, (switch, 1)] if on else [(switch, 0), *values]


def preset_to_osc(preset: Preset, channel: int, blocks: set[str] | None = None) -> list[OscItem]:
    """Construit la liste ordonnée (adresse, valeur) à envoyer à la console.

    Adressage niveau feuille, garantissant de ne toucher que les paramètres
    présents dans le preset. L'ordre suit PUSH_ORDER : gate en dernier.
    """
    wanted = set(blocks) if blocks else set(preset.blocks())
    wanted -= unsupported_blocks(channel)
    # Rien de poussable sur ce canal : keep_blocks(set()) garderait tout.
    scoped = preset.keep_blocks(wanted).validated() if wanted else None
    if scoped is None:
        return []
    prefix = channel_prefix(channel)
    items: list[OscItem] = []
    for block in PUSH_ORDER:
        obj = getattr(scoped, block)
        if block == "config" and obj is not None:
            # Nom vide = on l'efface (Tranche neutre, retour terrain du 12 décembre) ;
            # nom absent (None) = on n'y touche pas (revue Mistral n° 4).
            if obj.name is not None:
                items.append((f"{prefix}/config/name", obj.name))
            if obj.color is not None:
                items.append((f"{prefix}/config/color", obj.color))
        elif block == "hpf" and obj is not None:
            base = f"{prefix}/preamp"
            values = [(f"{base}/hpf", encode_value("preamp", "hpf", obj.freq))]
            items.extend(_switched(f"{base}/hpon", obj.on, values))
        elif block == "eq" and obj is not None:
            values = []
            for band in sorted(obj, key=lambda b: b.band):
                base = f"{prefix}/eq/{band.band}"
                values.append((f"{base}/type", encode_value("eq", "type", band.type)))
                values.append((f"{base}/f", encode_value("eq", "f", band.freq)))
                values.append((f"{base}/g", encode_value("eq", "g", band.gain)))
                values.append((f"{base}/q", encode_value("eq", "q", band.q)))
            items.extend(_switched(f"{prefix}/eq/on", scoped.eq_on is not False, values))
        elif block in ("comp", "gate") and obj is not None:
            node, fields = ("dyn", COMP_FIELDS) if block == "comp" else ("gate", GATE_FIELDS)
            base = f"{prefix}/{node}"
            values = [(f"{base}/{f}", encode_value(node, f, getattr(obj, f))) for f in fields]
            items.extend(_switched(f"{base}/on", obj.on, values))
    return items


def capture_nodes(channel: int) -> list[str]:
    """Nœuds à interroger pour « Aspirer la tranche » (une requête, plusieurs valeurs).

    Ordre = PUSH_ORDER assumé ; à l'arrivée, snapshot_values() décode chaque
    réponse par position via NODE_FIELDS.
    """
    prefix = channel_prefix(channel)
    nodes = [f"{prefix}/config"]
    # Le preamp du retour aux ne porte pas de HPF (seulement son gain, jamais
    # aspiré) : sa réponse ne suit pas l'ordre des champs des canaux 1-16.
    if not is_aux_return(channel):
        nodes.append(f"{prefix}/preamp")
    nodes.append(f"{prefix}/eq")
    nodes.extend(f"{prefix}/eq/{band}" for band in range(1, 5))
    if not is_aux_return(channel):
        nodes.append(f"{prefix}/dyn")
        nodes.append(f"{prefix}/gate")
    return nodes


def incomplete_nodes(replies: dict[str, list[Any]], channel: int) -> list[str]:
    """Nœuds absents ou trop courts pour restaurer le canal tel quel.

    Un réglage manquant serait remplacé par une valeur par défaut : « Annuler »
    rendrait alors autre chose que l'état d'avant (revue Mistral n° 5, H2).
    """
    prefix = channel_prefix(channel)
    incomplete = []
    for node in capture_nodes(channel):
        rel = node.removeprefix(f"{prefix}/")
        kind = "eq/{band}" if rel.startswith("eq/") else rel
        needed = NODE_FIELDS[kind].index(LAST_RESTORED_FIELD[kind]) + 1
        values = replies.get(node, [])
        if len(values) < needed or any(value is None for value in values[:needed]):
            incomplete.append(node)
    return incomplete


def _decode_rounded(node: str, field: str, wire: Any) -> float:
    """Valeur réelle arrondie, assez finement pour revenir au même cran.

    Le maintien (hold) descend à 0,02 ms, avec des crans plus serrés que 0,01 ms.
    """
    return round(float(decode_value(node, field, wire)), 3 if field == "hold" else 2)


def snapshot_to_preset_values(
    replies: dict[str, list[Any]], prefix: str, include_eq_on: bool = False
) -> dict[str, Any]:
    """Décode les réponses de nœud (listes positionnelles) en dictionnaire de preset.

    - le « trim » du preamp (position 1) est volontairement ignoré : c'est le
      gain d'entrée, jamais aspiré ni repoussé par InspireAir ;
    - le mode du gate, sa clef (keysrc), et les champs sources de config sont
      capturés à titre informatif mais n'entrent pas dans le preset ;
    - un EQ coupé (eq_on = False) est toujours retenu ; un EQ allumé, le cas
      normal, seulement pour le snapshot undo (include_eq_on).
    """
    preset_values: dict[str, Any] = {}
    eq_bands: list[dict[str, Any]] = []
    for node_address, values in sorted(replies.items()):
        rel = node_address.removeprefix(prefix).strip("/")
        if rel.startswith("eq/") and rel.count("/") == 1:
            band_no = int(rel.split("/")[1])
            fields = NODE_FIELDS["eq/{band}"]
            if len(values) < len(fields):
                continue
            band: dict[str, Any] = {
                "band": band_no,
                "type": decode_value("eq", "type", values[0]),
                "freq": round(float(decode_value("eq", "f", values[1])), 1),
                "gain": round(float(decode_value("eq", "g", values[2])), 2),
                "q": round(float(decode_value("eq", "q", values[3])), 2),
            }
            eq_bands.append(band)
            continue
        fields = NODE_FIELDS.get(rel)
        if fields is None:
            continue
        entry: dict[str, Any] = {}
        for name, value in zip(fields, values):
            if name in ("insrc", "rtnsrc", "trim", "rtnsw"):
                continue
            if name == "mode" and rel in ("gate", "dyn"):
                continue
            if name == "keysrc":
                continue
            if name == "auto":
                continue
            if name in SWITCH_FIELDS and isinstance(value, str) and value.upper() in ("ON", "OFF", "YES", "NO"):
                entry[name] = value.upper() in ("ON", "YES")
            else:
                entry[name] = value
        if rel == "config":
            # Pour l'undo (include_eq_on), une tranche SANS nom est aussi
            # mémorisée : sinon le nom posé par un preset ne serait jamais retiré.
            if include_eq_on or (entry.get("name", "") and entry["name"] != '"'):
                config = {"name": str(entry.get("name", "")).strip('"')}
                if entry.get("color") is not None:  # absente : on ne retient pas du noir
                    config["color"] = int(entry["color"])
                preset_values["config"] = config
        elif rel == "preamp":
            hpf_entry = {"on": bool(entry.get("hpon", False))}
            if entry.get("hpf") is not None:
                hpf_entry["freq"] = round(float(decode_value("preamp", "hpf", entry["hpf"])), 1)
            preset_values["hpf"] = hpf_entry
        elif rel == "gate":
            gate = {"on": bool(entry.get("on", False))}
            gate.update(
                {
                    key: _decode_rounded("gate", key, entry[key])
                    for key in ("thr", "range", "attack", "hold", "release")
                    if key in entry and entry[key] is not None
                }
            )
            preset_values["gate"] = gate
        elif rel == "dyn":
            comp = {
                "on": bool(entry.get("on", False)),
                "knee": round(float(decode_value("dyn", "knee", entry.get("knee", 0.0))), 2),
                "mgain": round(float(decode_value("dyn", "mgain", entry.get("mgain", 0.0))), 2),
                "mix": round(float(decode_value("dyn", "mix", entry.get("mix", 1.0))), 1),
            }
            comp.update(
                {
                    key: _decode_rounded("dyn", key, entry[key])
                    for key in ("thr", "attack", "hold", "release")
                    if key in entry and entry[key] is not None
                }
            )
            if entry.get("ratio") is not None:  # absent : défaut du modèle, pas 5:1 inventé
                comp["ratio"] = decode_value("dyn", "ratio", entry["ratio"])
            preset_values["comp"] = comp
        elif rel == "eq":
            eq_on = bool(entry.get("on", False))
            if include_eq_on or not eq_on:
                preset_values["eq_on"] = eq_on
    if eq_bands:
        preset_values["eq"] = sorted(eq_bands, key=lambda b: b["band"])
    return preset_values
