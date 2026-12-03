"""capture.gpu backend: RenderDoc (MIT). The game runs under renderdoccmd; the user takes
captures with RenderDoc's in-game hotkey (F12 / PrtScn); every capture is harvested to PNG."""

import json
import threading
import time
from pathlib import Path

from viwo.contracts.slots import Backend
from viwo.contracts.types import CancelToken, DependencySpec, Outcome, OutcomeKind

RENDERDOCCMD = DependencySpec.of("renderdoccmd")
RD_PYTHON = DependencySpec.of("rdpython")
# outside the package: next to this module, `import renderdoc` would find ViWo's own module
SCRIPTS = Path(__file__).resolve().parent.parent.parent / "data" / "renderdoc"
HELPER, TRIGGER = SCRIPTS / "rd_harvest.py", SCRIPTS / "rd_trigger.py"


OFFLINE_ENV = {"VIWO_OFFLINE": "1"}  # doc 11.6: the hint runtime agents read; RenderDoc itself
# makes no network use (network = "none")


def ui_config(host) -> Path:
    """qrenderdoc keeps UI.config under the roaming config home on Windows and under the Qt
    data home (~/.local/share) on Linux."""
    base = host.config_home() if host.os_id == "windows" else host.data_home()
    return base / "qrenderdoc" / "UI.config"


def quiet_ui(host) -> str:
    """Answer qrenderdoc's first-run prompts (analytics, tips, update check) once: they are
    modal and would block `qrenderdoc --py` forever in an unattended run. A choice the user
    already made about analytics or update checks is kept."""
    path = ui_config(host)
    try:
        cfg = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        if not cfg.get("Analytics_ManualCheck"):
            cfg["Analytics_ManualCheck"] = cfg["Analytics_TotalOptOut"] = True
        cfg["Tips_HasSeenFirst"] = True
        cfg.setdefault("CheckUpdate_AllowChecks", False)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(cfg, indent=4), encoding="utf-8")
    except (OSError, ValueError) as exc:
        return f"RenderDoc's first-run answers not written ({exc}): a prompt may block it"
    return ""


ENDED = (
    "it may have crashed or closed, or it draws with an API RenderDoc does not capture "
    "(Direct3D 9, for one): a game that offers Direct3D 11, 12, OpenGL or Vulkan is captured"
)


def _watch(child, cancel, stop, ended: list) -> None:
    """Stop the trigger helper as soon as the game ends or the run is cancelled."""
    while not stop.cancelled:
        if (cancel is not None and cancel.cancelled) or not child.alive():
            if not child.alive():
                ended.append(time.monotonic())
            stop.cancel()
            return
        time.sleep(0.5)


def _tail(text: str) -> str:
    kept = [line.strip() for line in (text or "").splitlines() if line.strip()]
    return " | ".join(kept[-3:])


class RenderDocCapture(Backend):
    backend_id, license, isolation = "renderdoc", "MIT", "subprocess"
    self_check_args = ("--help",)  # renderdoccmd answers; qrenderdoc (rdpython) is never run here
    families = frozenset({"capture"})
    network = "none"  # doc 11.6 declaration: nothing is fetched or reported

    requires = (RENDERDOCCMD, RD_PYTHON)

    def capture(self, spec: dict, staging: Path, ctx) -> Outcome:
        """Launch, wait for the game to exit, then harvest every capture into staging."""
        cmd, py = ctx.os.tools.locate(RENDERDOCCMD), ctx.os.tools.locate(RD_PYTHON)
        if cmd is None or py is None:
            return Outcome(OutcomeKind.UNAVAILABLE, error=RENDERDOCCMD.hint)
        if problem := quiet_ui(ctx.os):
            ctx.log(problem, "warn", "capture")
        captures = staging / "captures"  # kept with the textures: the frame opens in qrenderdoc
        captures.mkdir(parents=True, exist_ok=True)
        argv = [*cmd.argv_prefix, "capture", "-w", "-d", spec["workdir"]]
        argv += ["-c", str(captures / "viwo"), spec["exe"], *spec.get("args", [])]
        env = {**OFFLINE_ENV, **spec.get("env", {})}
        after = float(spec.get("capture_after") or 0)
        if after > 0:
            error = self._auto(argv, env, after, py, ctx, Path(spec["exe"]).name)
        else:
            ctx.log(
                f"Launching {Path(spec['exe']).name} under RenderDoc: capture with F12 / PrtScn, "
                "then quit the game",
                stage="capture",
            )
            run = ctx.os.process.run(argv, timeout=12 * 3600, cancel=ctx.cancel, env=env)
            error = (run.stderr or "no capture was taken")[-300:]
        files = sorted(captures.glob("*.rdc"))
        if not files:
            return Outcome(OutcomeKind.FAILED, error=error)
        harvested = self._harvest(py, files, staging, ctx)
        return Outcome(OutcomeKind.OK, harvested, notes=(f"{len(files)} capture(s)",))

    @staticmethod
    def _auto(argv: list[str], env: dict, after: float, py, ctx, exe: str) -> str:
        """Unattended: the game runs as a tracked child, the trigger helper asks RenderDoc for
        one frame after `after` seconds, then the child is stopped (tree kill)."""
        ctx.log(
            f"Launching {exe} under RenderDoc; one frame captured after {after:.0f} s",
            stage="capture",
        )
        child, began = ctx.os.process.launch(argv, env=env), time.monotonic()
        stop, ended = CancelToken(), []
        watch = threading.Thread(target=_watch, args=(child, ctx.cancel, stop, ended), daemon=True)
        watch.start()
        try:
            done = ctx.os.process.run(
                [*py.argv_prefix, str(TRIGGER), str(after), str(after + 120)],
                timeout=after + 180,
                cancel=stop,
                env={"VIWO_RD_DELAY": str(after), "VIWO_RD_TIMEOUT": str(after + 120)},
            )
        finally:
            stop.cancel()
            child.kill()
        if ended and not (ctx.cancel is not None and ctx.cancel.cancelled):
            gone = ended[0] - began
            return f"{exe} ended {gone:.0f} s after its start, before a frame was captured: {ENDED}"
        ctx.log(f"Stopped {exe}", stage="capture")
        return _tail(done.stderr or done.stdout) or "the trigger helper took no capture"

    @staticmethod
    def _harvest(py, files: list[Path], staging: Path, ctx) -> int:
        """Every capture through the harvest helper; returns the PNG count."""
        harvested = 0
        for rdc in files:
            out = staging / rdc.stem
            done = ctx.os.process.run(
                [*py.argv_prefix, str(HELPER), str(rdc), str(out)],
                timeout=3600,
                cancel=ctx.cancel,
                env={"VIWO_RD_CAPTURE": str(rdc), "VIWO_RD_OUT": str(out)},
            )
            harvested += sum(1 for _ in out.glob("*.png")) if done.ok else 0
            ctx.log(f"Harvested {rdc.name}: {'ok' if done.ok else 'failed'}", stage="harvest")
        return harvested
