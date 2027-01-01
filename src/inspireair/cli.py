"""CLI InspireAir : show, validate, push, grab, import, export, undo, compare, kit.

Sécurités actives dans toutes les commandes de push :
- headamp (trim d'entrée) et fader jamais envoyés ;
- gate toujours en dernier ;
- état du canal sauvegardé avant chaque envoi (undo) ;
- `--dry-run` pour prévisualiser sans émettre.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

from . import services
from .client import DEFAULT_PORT, XAirClient, XAirError
from .codecs import ConsoleDataError
from .kit import expand_kit_plan, load_kit
from .model import BLOCKS, Preset, PresetError
from .storage import load_preset, save_preset, schema_errors
from .taxonomy import TESSITURES
from .version import version_label
from .xae_import import preset_to_chn_lines

SEPARATION = "  "


def _parse_blocks(raw: str | None) -> set[str] | None:
    if not raw:
        return None
    blocks = {b.strip().lower() for b in raw.split(",") if b.strip()}
    unknown = blocks - set(BLOCKS)
    if unknown:
        raise SystemExit(f"bloc(s) inconnu(s) : {', '.join(sorted(unknown))} (attendus : {', '.join(BLOCKS)})")
    return blocks


def _print_preset(preset: Preset) -> None:
    print(f"Instrument : {preset.instrument}")
    print(f"Élément    : {preset.element}" + (f" ({preset.variant})" if preset.variant else ""))
    print(f"Style      : {preset.style}")
    if preset.tessiture:
        print(f"Tessiture  : {preset.tessiture}")
    print(f"Blocs      : {', '.join(sorted(preset.blocks())) or '(vide)'}")
    if preset.notes:
        print(f"Notes      : {preset.notes}")
    print()
    print(preset.describe())


def cmd_show(args: argparse.Namespace) -> int:
    preset = load_preset(args.path, validate=not args.lax)
    _print_preset(preset)
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    errors = schema_errors(args.path)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    load_preset(args.path, validate=False).validated()
    print(f"{args.path} : preset valide.")
    return 0


def _print_skipped(report) -> None:
    if report.skipped:
        print(
            f"Canal {report.channel} (retour aux) : pas de {', '.join(report.skipped)} "
            "sur cette tranche — bloc(s) ignoré(s)."
        )


def _print_unconfirmed(report) -> int:
    """Réglages que la console n'a pas pris, même renvoyés ; code de sortie."""
    if not report.unconfirmed:
        return 0
    print("Réglages non confirmés par la console, malgré plusieurs envois :", file=sys.stderr)
    for setting in report.unconfirmed:
        print(f"{SEPARATION}{setting}", file=sys.stderr)
    return 1


def _print_items(items) -> None:
    for address, value in items:
        print(f"{SEPARATION}{address} {value}")


def cmd_push(args: argparse.Namespace) -> int:
    preset = load_preset(args.path)
    blocks = _parse_blocks(args.blocks)
    if args.dry_run:
        report = services.plan_push(preset, args.channel, blocks)
        _print_skipped(report)
        print(f"[dry-run] {len(report.items)} messages vers {args.host} (canal {args.channel}) :")
        _print_items(report.items)
        return 0
    client = XAirClient(args.host, port=args.port)
    report = services.push_preset(
        client,
        preset,
        args.channel,
        blocks,
        undo=not args.no_undo,
        check=not args.assume_on,
        verify=not (args.assume_on and args.no_undo),  # les deux = envoi à l'aveugle voulu
    )
    _print_skipped(report)
    if report.undo_file:
        print(f"Undo sauvegardé : {report.undo_file}")
    print(f"{report.sent} messages envoyés vers {args.host} (canal {args.channel}).")
    if report.gate_last:
        print("Gate envoyé en dernier ; vérifie le rendu avant de rejouer la tranche.")
    return _print_unconfirmed(report)


def cmd_grab(args: argparse.Namespace) -> int:
    client = XAirClient(args.host, port=args.port)
    preset = services.grab_channel(
        client,
        args.channel,
        instrument=args.instrument,
        element=args.element,
        style=args.style,
        variant=args.variant,
        tessiture=args.tessiture,
        notes=args.notes,
    )
    out = save_preset(preset, args.output, fmt=args.fmt)
    print(f"Tranche du canal {args.channel} aspirée → {out}")
    return 0


def cmd_undo(args: argparse.Namespace) -> int:
    if args.dry_run:
        report = services.plan_undo(args.channel)
        print(f"[dry-run] {len(report.items)} messages pour restaurer le canal {args.channel} :")
        _print_items(report.items)
        return 0
    client = XAirClient(args.host, port=args.port)
    if not args.assume_on:
        services.ensure_reachable(client)  # retient aussi le nom de la console
        warning = services.origin_warning(services.undo_origin(args.channel), client.console_name)
        if warning:
            print(warning, file=sys.stderr)
    check = services.check_undo(client, [args.channel], check=False)
    if check.saved_at:
        print(f"Envoi à annuler : {check.saved_at.astimezone():%d/%m/%Y à %H:%M}.")
    if check.risky and not args.force:
        if check.changed:
            print("La console a changé depuis cet envoi. Seraient perdus :", file=sys.stderr)
            for setting in check.changed[args.channel]:
                print(f"{SEPARATION}{setting}", file=sys.stderr)
        else:
            print(
                "Sauvegarde d'une version précédente : impossible de vérifier si la console a "
                "changé depuis.",
                file=sys.stderr,
            )
        print("Rien n'a été envoyé. Pour restaurer quand même : --force.", file=sys.stderr)
        return 1
    report = services.undo_channel(client, args.channel, check=False)
    if not report.restored:
        _print_unconfirmed(report)
        print("Sauvegarde gardée : relancez « inspireair undo » pour réessayer.", file=sys.stderr)
        return 1
    print(f"Canal {args.channel} restauré depuis {report.undo_file} ({report.sent} messages).")
    if report.remaining:
        print(f"Encore {report.remaining} retour(s) possible(s) : relancez « inspireair undo ».")
    else:
        print("C'était le plus ancien retour : le canal est à son état d'origine.")
    return _print_unconfirmed(report)


def cmd_compare(args: argparse.Namespace) -> int:
    preset = load_preset(args.path)
    client = XAirClient(args.host, port=args.port)
    diffs = services.compare_channel(
        client, preset, args.channel, _parse_blocks(args.blocks), check=not args.assume_on
    )
    if not diffs:
        print(f"Canal {args.channel} conforme à {args.path} (tolérance : demi-cran console).")
        return 0
    print(f"Canal {args.channel} ≠ {args.path} ({len(diffs)} écart(s) au-delà d'un demi-cran) :")
    for diff in diffs:
        print(f"{SEPARATION}{diff}")
    return 1


def cmd_desktop(args: argparse.Namespace) -> int:
    from . import desktop

    if args.remove:
        removed = desktop.remove()
        print("InspireAir retiré du menu des applications." if removed else "Rien à retirer.")
        return 0
    entry, _icon = desktop.install()
    print(f"InspireAir ajouté au menu des applications ({entry}).")
    print("Il peut falloir quelques secondes (ou une reconnexion) pour qu'il apparaisse.")
    return 0


def cmd_kit(args: argparse.Namespace) -> int:
    plan = expand_kit_plan(load_kit(Path(args.path)))  # paire « OH G/D » -> OH G + OH D
    blocks = _parse_blocks(args.blocks)
    if args.dry_run:
        report = services.plan_kit(plan, blocks)
        for channel in report.channels:
            _print_skipped(channel)
            print(f"[dry-run] canal {channel.channel} ← {channel.label} ({len(channel.items)} messages)")
        print(f"[dry-run] {len(report.channels)} canaux, {report.planned} messages vers {args.host}.")
        return 0
    client = XAirClient(args.host, port=args.port)
    report = services.apply_kit(
        client,
        plan,
        blocks,
        undo=not args.no_undo,
        check=not args.assume_on,
        verify=not (args.assume_on and args.no_undo),
    )
    for channel in report.channels:
        _print_skipped(channel)
        undo = f" (undo : {channel.undo_file})" if channel.undo_file else ""
        print(f"canal {channel.channel} ← {channel.label} : {channel.sent} messages{undo}")
    code = _print_unconfirmed(report)
    if report.interrupted:
        print(
            f"Envoi interrompu ({report.interrupted}) : seuls {len(report.channels)} canaux sur "
            f"{len(plan)} ont été touchés, le dernier peut-être en partie. "
            "« inspireair undo » les remet comme avant, canal par canal.",
            file=sys.stderr,
        )
        return 1
    print(f"Kit complet : {report.sent} messages sur {len(report.channels)} canaux.")
    return code


def cmd_import(args: argparse.Namespace) -> int:
    text = Path(args.path).read_text(encoding="utf-8", errors="replace")
    from .xae_import import chn_to_preset_values, finalize_preset

    values = chn_to_preset_values(text, args.channel)
    if not values:
        print("Aucun paramètre exploitable trouvé (format de scène agrégée non supporté ?).", file=sys.stderr)
        return 1
    preset = finalize_preset(values)
    out = save_preset(preset, args.output, fmt=args.fmt)
    print(f"{args.path} importé → {out} ({', '.join(sorted(preset.blocks()))}).")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    preset = load_preset(args.path)
    lines = preset_to_chn_lines(preset.keep_blocks(_parse_blocks(args.blocks)), args.channel)
    Path(args.output).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{args.path} exporté → {args.output} ({len(lines)} lignes OSC).")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="inspireair", description="Bibliothèque de presets X-Air")
    parser.add_argument("--version", action="version", version=f"InspireAir {version_label()}")
    sub = parser.add_subparsers(dest="command", required=True)

    show = sub.add_parser("show", help="affiche un preset en langage humain")
    show.add_argument("path")
    show.add_argument("--lax", action="store_true", help="tolère les écarts de schéma")
    show.set_defaults(func=cmd_show)

    validate = sub.add_parser("validate", help="valide un preset contre le schéma")
    validate.add_argument("path")
    validate.set_defaults(func=cmd_validate)

    push = sub.add_parser("push", help="applique un preset sur un canal de la console")
    push.add_argument("path")
    push.add_argument("--host", required=True, help="IP de la console")
    push.add_argument("--port", type=int, default=DEFAULT_PORT)
    push.add_argument("--channel", type=int, required=True, help="1-18")
    push.add_argument("--blocks", help="ex. hpf,eq,comp (défaut : tous les blocs du preset)")
    push.add_argument("--dry-run", action="store_true", help="prévisualise sans envoyer")
    push.add_argument("--assume-on", action="store_true", help="ne teste pas la console avec /info avant l'envoi")
    push.add_argument("--no-undo", action="store_true", help="ne sauvegarde pas l'état du canal avant l'envoi (déconseillé)")
    push.set_defaults(func=cmd_push)

    grab = sub.add_parser("grab", help="aspire la tranche courante du canal")
    grab.add_argument("--host", required=True)
    grab.add_argument("--port", type=int, default=DEFAULT_PORT)
    grab.add_argument("--channel", type=int, required=True)
    grab.add_argument("-o", "--output", required=True)
    grab.add_argument("--fmt", choices=("yaml", "json"), default="yaml")
    grab.add_argument("--notes", default="Capturée depuis la console")
    grab.add_argument("--instrument", default="Capture", help="section taxonomie (ex. Batterie)")
    grab.add_argument("--element", default=None, help="élément (défaut : Canal N)")
    grab.add_argument("--style", default="Balance capturée", help="caractère (ex. Standard)")
    grab.add_argument("--variant", default=None, help="variante (ex. Top, Top+Bottom)")
    grab.add_argument("--tessiture", default=None, choices=TESSITURES)
    grab.set_defaults(func=cmd_grab)

    und = sub.add_parser("undo", help="restaure l'état du canal sauvegardé avant le dernier push")
    und.add_argument("--host", required=True)
    und.add_argument("--port", type=int, default=DEFAULT_PORT)
    und.add_argument("--channel", type=int, required=True)
    und.add_argument("--dry-run", action="store_true")
    und.add_argument("--assume-on", action="store_true")
    und.add_argument(
        "--force", action="store_true", help="restaure même si la console a changé depuis l'envoi"
    )
    und.set_defaults(func=cmd_undo)

    cmp = sub.add_parser("compare", help="compare un preset à l'état réel du canal")
    cmp.add_argument("path")
    cmp.add_argument("--host", required=True)
    cmp.add_argument("--port", type=int, default=DEFAULT_PORT)
    cmp.add_argument("--channel", type=int, required=True)
    cmp.add_argument("--blocks")
    cmp.add_argument("--assume-on", action="store_true")
    cmp.set_defaults(func=cmd_compare)

    kit = sub.add_parser("kit", help="applique un kit multi-canaux (undo par canal)")
    kit.add_argument("path", help="fichier kit (clée 'entries')")
    kit.add_argument("--host", required=True)
    kit.add_argument("--port", type=int, default=DEFAULT_PORT)
    kit.add_argument("--blocks")
    kit.add_argument("--dry-run", action="store_true")
    kit.add_argument("--assume-on", action="store_true")
    kit.add_argument("--no-undo", action="store_true", help="pas de sauvegarde avant l'envoi (déconseillé)")
    kit.set_defaults(func=cmd_kit)

    imp = sub.add_parser("import", help="convertit un .chn / .scn X-Air Edit en preset")
    imp.add_argument("path")
    imp.add_argument("--channel", type=int, default=1)
    imp.add_argument("-o", "--output", required=True)
    imp.add_argument("--fmt", choices=("yaml", "json"), default="yaml")
    imp.set_defaults(func=cmd_import)

    desk = sub.add_parser(
        "desktop", help="ajoute InspireAir au menu des applications (Linux, sans sudo)"
    )
    desk.add_argument("--remove", action="store_true", help="retire l'entrée du menu")
    desk.set_defaults(func=cmd_desktop)

    exp = sub.add_parser("export", help="exporte un preset en lignes OSC (.chn)")
    exp.add_argument("path")
    exp.add_argument("--channel", type=int, required=True)
    exp.add_argument("-o", "--output", required=True)
    exp.add_argument("--blocks")
    exp.set_defaults(func=cmd_export)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except PresetError as exc:
        print(f"Preset invalide : {exc}", file=sys.stderr)
        return 1
    except services.ServiceError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except (XAirError, ConsoleDataError) as exc:
        print(f"Erreur console : {exc}", file=sys.stderr)
        return 1
    except (json.JSONDecodeError, yaml.YAMLError, TypeError, ValueError) as exc:
        print(f"Fichier illisible : {exc}", file=sys.stderr)
        return 1
    except OSError as exc:  # fichier absent, illisible, dossier protégé…
        print(f"Fichier inaccessible : {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
