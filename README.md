# PyCalc

A polished calculator app written entirely in Python with
[Kivy](https://kivy.org). No KV language, no JavaScript, no web view — just
Python classes for the whole interface and a safe `decimal`-based engine.

<p align="center">
  <img src="screenshot.png" width="360" alt="PyCalc calculator">
  <img src="screenshot-history.png" width="360" alt="PyCalc history panel">
</p>

## Features

- Big, phone-friendly dark UI with rounded keys and press feedback
- Correct operator precedence (`2 + 3 × 4 = 14`)
- Exact decimal math (`0.1 + 0.2 = 0.3`, using `Decimal`)
- Safe expression evaluation — no `eval()` / `exec()`
- Percent, sign flip, backspace and clear
- Calculation history panel (in memory) with one-tap clearing
- Full keyboard support
- Automatic scientific notation for tiny/huge results
- Every widget, color and even the backspace icon is defined in Python

## Run it

Requirements: Python 3.10+ and Kivy.

```bash
cd ~/calculator
python3 main.py
```

Kivy needs a graphical display:

- On a desktop/Linux machine this just works.
- In Termux, launch it from [Termux:X11](https://github.com/termux/termux-x11),
  or use a VNC desktop, so `DISPLAY` is set.
- This checkout lives in a Debian proot under Termux. There, Kivy is installed
  for Debian's `python3` (3.13), so use **`python3 main.py`** — not the native
  Termux `python` (3.14), which does not have Kivy installed.
- Headless (for testing builds):

  ```bash
  Xvfb :99 -screen 0 480x900x24 &
  DISPLAY=:99 python3 main.py
  ```

If Kivy is not installed:

```bash
# Debian / proot-distro
sudo apt install python3-kivy

# Many other systems
python3 -m pip install kivy
```

## Keyboard shortcuts

| Key | Action |
| --- | --- |
| `0`–`9`, `.` | Enter a number |
| `+`, `-`, `*`, `/` | Operators |
| `Enter` or `=` | Evaluate |
| `%` | Percent |
| `Esc` | AC (or close history) |
| `Backspace` | Delete last digit |
| `C` | Clear |
| `H` | Toggle history |

## Tests

```bash
python3 -m unittest discover -s tests -v
```

There are 35 tests covering precedence, decimals, percent semantics,
error recovery, formatting, history and the public key API.

## Layout

```
calculator/
├── main.py               # app entry point
├── requirements.txt
├── calcapp/
│   ├── engine.py         # pure-Python calculator state and math
│   └── ui.py             # Kivy widgets, all defined in Python
├── tests/
│   └── test_engine.py
├── screenshot.png
├── screenshot-history.png
└── README.md
```

## Notes on the math

Expressions are evaluated by a small hand-written two-pass evaluator: `×` and
`÷` are applied first, then `+` and `−`, left to right. Numbers are
`Decimal`s, so common decimal sums don't produce binary floating-point
surprises. Ordinary results are rounded to 12 decimal places; very large or
small values switch to scientific notation with up to 15 significant digits.

`AC` clears the current calculation only. History is cleared from inside the
history panel.
