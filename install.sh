#!/bin/sh
# Puts `xray` on your PATH by linking to this checkout, and lets the coding agents on this
# computer find it. Updating = `git pull` here.
# The one Python dependency (jsonschema) goes into a private .venv in this directory,
# so it works with Homebrew/distro Pythons that refuse system-wide pip installs.
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
BIN="${XRAY_BIN_DIR:-$HOME/.local/bin}"
# Python looks for modules in the current directory first, so every Python call below runs
# from this checkout, never from whatever directory the script was started in. The first one
# asks X-RAY's own rule whether this Python has a jsonschema of a supported version; an older
# one that merely imports is not enough.
if ! python3 "$HERE/tools/_bootstrap.py" 2>/dev/null; then
  [ -x "$HERE/.venv/bin/python" ] || (cd "$HERE" && python3 -m venv "$HERE/.venv")
  (cd "$HERE" && "$HERE/.venv/bin/python" -m pip install --quiet -r "$HERE/requirements.txt")
  echo "Installed jsonschema into $HERE/.venv"
fi
mkdir -p "$BIN"
ln -sf "$HERE/bin/xray" "$BIN/xray"
echo "Linked $BIN/xray -> $HERE/bin/xray"
# Coding agents other than Claude Code find X-RAY through a small skill in the folders they
# scan in your home directory (Codex, OpenCode, Pi, and Antigravity when it is installed).
# The command lists every file it writes; `xray agents --remove` takes them out again.
echo "Making X-RAY visible to the coding agents on this computer:"
(cd "$HERE" && python3 "$HERE/bin/xray" agents) ||
  echo "That step did not finish. Everything else is installed; run 'xray agents' to see why."
case ":$PATH:" in
  *":$BIN:"*) echo "Ready: cd <your repo> && xray init && xray next" ;;
  *) echo "Add this line to ~/.zshrc (or ~/.bash_profile), then open a new terminal:"
     echo "  export PATH=\"$BIN:\$PATH\""
     echo "Then: cd <your repo> && xray init && xray next" ;;
esac
