"""`viwo report` (static arm, doc 6.8): what a workspace's newest extraction found, what can go
back into the game and how, what is one way and why, what can be read as code or patched, and
what stopped. It only reads the run record, the provenance map and the bindings; the text is
saved in the workspace's `.reports/` unless --no-save."""

import sys
from pathlib import Path

from viwo.contracts.errors import Envelope, ViwoError


def report_command(command) -> None:
    rp = command("report", "what an extraction found, what can go back, what stopped")
    rp.add_argument("workspace", type=Path, help="a workspace ViWo extracted into")
    rp.add_argument("--no-save", action="store_true", help="print only; write nothing")


def report(rt, args) -> Envelope:
    from viwo.core import report as core

    from .cli_lock import held

    if not args.workspace.is_dir():
        raise ViwoError("not_found", f"workspace not found: {args.workspace}")
    if args.no_save:
        return Envelope.success(core.build(rt, args.workspace))
    core.newest_run(args.workspace)  # no record: said as that, before anything else
    with held(args.workspace):  # its file goes into the workspace
        return Envelope.success(core.write(rt, args.workspace))


def text(data: dict) -> str:
    from viwo.core.report_text import text as shown

    saved = f"\nSaved: {data['report']}" if data.get("report") else ""
    return shown(data).rstrip("\n") + saved


def survey_command(rt, args) -> Envelope:
    """`viwo survey`: one line a game, each step's progress, a file given for a folder said."""
    from viwo.core.survey import survey

    from .cli_extra import event_printer

    if args.folder.is_file():
        hint = f"a game folder or a folder of games, e.g. {args.folder.parent}"
        raise ViwoError("invalid_request", f"{args.folder} is a file: survey takes a folder", hint)
    if not args.folder.is_dir():
        raise ViwoError("not_found", f"folder not found: {args.folder}")
    quiet = getattr(args, "quiet", False)
    note = None if quiet else (lambda g, i, n: print(f"[SURVEY] {i}/{n} {g}", file=sys.stderr))
    games = survey(rt, args.folder, args.deep, note, None, event_printer(args))
    return Envelope.success({"games": games})
