"""Run under a private virtualenv when the current Python lacks jsonschema.

Homebrew and distro Pythons refuse `pip install` (PEP 668), so the one dependency
lives in a private environment: `<framework>/.venv` (what `install.sh` creates) or a
per-user one outside the framework (what `xray setup` creates; needed when X-RAY is
installed as a plugin, because the plugin directory is replaced on every update).
Importing this module first makes every entry point (`xray`, `python3 tools/pipeline.py …`
as launch files give it to agents) work with any `python3` on PATH.
"""

import os
import sys
from pathlib import Path


def user_env():
    """Per-user environment directory; never inside a project or the framework."""
    home = os.environ.get("XRAY_HOME")
    if home:
        return Path(home).expanduser() / "venv"
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / "xray" / "venv"


def env_python(root):
    return Path(root) / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


# jsonschema >=4.21,<5 — the range in requirements.txt (a test keeps the two in step).
REQUIRED_FROM = (4, 21)
REQUIRED_BELOW = 5
REQUIRED_TEXT = ">=4.21,<5"


def parse_version(text):
    """Leading numbers of a version string as a tuple: "4.26.0rc1" -> (4, 26, 0)."""
    numbers = []
    for piece in str(text).split(".")[:3]:
        digits = ""
        for ch in piece:
            if not ch.isdigit():
                break
            digits += ch
        if not digits:
            break
        numbers.append(int(digits))
    return tuple(numbers) or None


def jsonschema_version():
    """Version of jsonschema this interpreter would use, as a tuple; None when there is none.

    Entry points are started as scripts, so the import path begins with X-RAY's own
    ``tools`` directory, never with the directory the command was run from.
    """
    try:
        import jsonschema  # noqa: F401
        from importlib import metadata

        return parse_version(metadata.version("jsonschema"))
    except Exception:
        return None


def usable(version):
    return (
        version is not None
        and len(version) >= 2
        and version[:2] >= REQUIRED_FROM
        and version[0] < REQUIRED_BELOW
    )


TRIED = "XRAY_BOOTSTRAP_TRIED"


def ensure():
    if usable(jsonschema_version()):
        return
    here = Path(sys.prefix).resolve()
    # Each private environment is tried once. Without the note, two environments that both
    # lack a usable jsonschema would hand the command to each other for ever.
    tried = [x for x in os.environ.get(TRIED, "").split(os.pathsep) if x]
    for root in (Path(__file__).resolve().parents[1] / ".venv", user_env()):
        python = env_python(root)
        where = str(root.resolve())
        if python.exists() and here != root.resolve() and where not in tried:
            os.environ[TRIED] = os.pathsep.join(tried + [where])
            os.execv(str(python), [str(python), *sys.argv])
    # No private environment either: carry on. Validation then fails loudly with
    # VALIDATION_UNAVAILABLE and names the fix, instead of the CLI refusing to start.


if __name__ == "__main__":
    # `python3 tools/_bootstrap.py`: exit 0 when this interpreter has a jsonschema X-RAY supports.
    # install.sh asks this way, so the rule is written once.
    sys.exit(0 if usable(jsonschema_version()) else 1)
ensure()
