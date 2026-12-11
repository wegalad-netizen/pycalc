#!/data/data/com.termux/files/usr/bin/bash
# Launch PyCalc with native Termux Python + Kivy.
set -eu

cd "$(dirname "$0")"

if ! command -v python >/dev/null 2>&1; then
    echo "python not found. Install it with: pkg install python" >&2
    exit 1
fi

if ! python -c 'import kivy' >/dev/null 2>&1; then
    cat >&2 <<'EOF'
Kivy is not installed for native Termux Python.

Install it from TUR:
  pkg install tur-repo
  pkg install python-kivy
  pip install filetype docutils pygments Kivy-Garden
EOF
    exit 1
fi

if [ -z "${DISPLAY:-}" ]; then
    cat >&2 <<'EOF'
DISPLAY is not set.

Open the Termux:X11 app first, then run this script again. If you start
the X server from the terminal, use for example:
  termux-x11 :0 &
  DISPLAY=:0 ./run-termux.sh
EOF
    exit 1
fi

exec python main.py
