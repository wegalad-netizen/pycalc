"""Kivy interface for PyCalc.

Everything is built in Python — there is no .kv file.
"""

from __future__ import annotations

from kivy.config import Config

# Window defaults must be configured before Kivy creates its window.
Config.set("graphics", "width", "400")
Config.set("graphics", "height", "800")
Config.set("graphics", "resizable", "1")

from kivy.animation import Animation  # noqa: E402
from kivy.app import App  # noqa: E402
from kivy.core.window import Window  # noqa: E402
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle  # noqa: E402
from kivy.metrics import dp, sp  # noqa: E402
from kivy.properties import ListProperty, NumericProperty  # noqa: E402
from kivy.uix.boxlayout import BoxLayout  # noqa: E402
from kivy.uix.button import Button  # noqa: E402
from kivy.uix.floatlayout import FloatLayout  # noqa: E402
from kivy.uix.gridlayout import GridLayout  # noqa: E402
from kivy.uix.label import Label  # noqa: E402
from kivy.uix.scrollview import ScrollView  # noqa: E402
from kivy.uix.widget import Widget  # noqa: E402

from .engine import CalculatorEngine

# --------------------------------------------------------------------- theme

BG = (0.047, 0.053, 0.067, 1)
CARD = (0.082, 0.09, 0.11, 1)
PANEL = (0.075, 0.082, 0.10, 1)
SURFACE = (0.113, 0.123, 0.148, 1)
SURFACE_PRESSED = (0.17, 0.183, 0.215, 1)
FUNC = (0.142, 0.153, 0.18, 1)
FUNC_PRESSED = (0.20, 0.215, 0.25, 1)
TEXT = (0.96, 0.965, 0.975, 1)
TEXT_SOFT = (0.79, 0.81, 0.85, 1)
MUTED = (0.52, 0.55, 0.61, 1)
ACCENT = (0.98, 0.655, 0.196, 1)
ACCENT_PRESSED = (1.0, 0.735, 0.32, 1)
EQUALS = (1.0, 0.72, 0.28, 1)
EQUALS_PRESSED = (1.0, 0.79, 0.4, 1)
ON_ACCENT = (0.10, 0.075, 0.035, 1)
SOFT_RED = (1.0, 0.55, 0.53, 1)
ERROR = (1.0, 0.46, 0.44, 1)

BUTTON_STYLES = {
    "digit": {
        "bg": SURFACE, "press": SURFACE_PRESSED, "text": TEXT,
        "font": sp(27), "bold": True,
    },
    "func": {
        "bg": FUNC, "press": FUNC_PRESSED, "text": TEXT_SOFT,
        "font": sp(21), "bold": False,
    },
    "ac": {
        "bg": FUNC, "press": FUNC_PRESSED, "text": SOFT_RED,
        "font": sp(17), "bold": True,
    },
    "op": {
        "bg": ACCENT, "press": ACCENT_PRESSED, "text": ON_ACCENT,
        "font": sp(29), "bold": True,
    },
    "equals": {
        "bg": EQUALS, "press": EQUALS_PRESSED, "text": ON_ACCENT,
        "font": sp(31), "bold": True,
    },
    "ghost": {
        "bg": FUNC, "press": FUNC_PRESSED, "text": TEXT_SOFT,
        "font": sp(13), "bold": False, "radius": dp(13),
    },
}

KEYS = (
    ("AC", "AC", "ac"), ("±", "±", "func"),
    ("%", "%", "func"), ("÷", "÷", "op"),
    ("7", "7", "digit"), ("8", "8", "digit"),
    ("9", "9", "digit"), ("×", "×", "op"),
    ("4", "4", "digit"), ("5", "5", "digit"),
    ("6", "6", "digit"), ("−", "−", "op"),
    ("1", "1", "digit"), ("2", "2", "digit"),
    ("3", "3", "digit"), ("+", "+", "op"),
    ("0", "0", "digit"), (".", ".", "digit"),
    ("⌫", "⌫", "func"), ("=", "=", "equals"),
)


def _bind_text_box(label: Label) -> None:
    """Keep a label's text box in sync with its size (align/shorten)."""
    label.bind(size=lambda instance, value: setattr(instance, "text_size", value))
    label.text_size = label.size


class FramedBox(BoxLayout):
    """A layout that paints a rounded card behind its children."""

    bg_color = ListProperty(list(CARD))
    border_color = ListProperty([1, 1, 1, 0.045])
    radius = NumericProperty(dp(22))

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            self._fill = Color(*self.bg_color)
            self._card = RoundedRectangle(radius=[self.radius])
            self._border = Color(*self.border_color)
            self._card_border = Line(width=dp(1))
        self.bind(
            pos=self._sync_frame,
            size=self._sync_frame,
            bg_color=self._sync_colors,
            border_color=self._sync_colors,
            radius=self._sync_frame,
        )
        self._sync_frame()

    def _sync_frame(self, *_args):
        self._card.pos = self.pos
        self._card.size = self.size
        self._card.radius = [self.radius]
        self._card_border.rounded_rectangle = (
            self.x, self.y, self.width, self.height, self.radius,
        )

    def _sync_colors(self, *_args):
        self._fill.rgba = self.bg_color
        self._border.rgba = self.border_color


class DisplayCard(FramedBox):
    """Shows the expression and the big current value."""

    def __init__(self, engine: CalculatorEngine, **kwargs):
        super().__init__(
            orientation="vertical",
            size_hint_y=None,
            height=dp(178),
            padding=[dp(22), dp(15), dp(22), dp(17)],
            spacing=dp(0),
            bg_color=list(CARD),
            radius=dp(25),
            **kwargs,
        )
        self.engine = engine

        self.expression = Label(
            text="",
            font_size=sp(16),
            color=MUTED,
            halign="right",
            valign="middle",
            shorten=True,
            shorten_from="left",
            size_hint_y=None,
            height=dp(24),
        )
        _bind_text_box(self.expression)

        self.value = Label(
            text="0",
            font_size=sp(56),
            bold=True,
            color=TEXT,
            halign="right",
            valign="middle",
        )

        self.add_widget(self.expression)
        self.add_widget(self.value)
        self.bind(size=self._fit_value)
        self.refresh()

    def refresh(self) -> None:
        error = self.engine.error
        self.expression.text = self.engine.expression_text
        self.value.text = self.engine.main_text
        self.expression.color = ERROR if error else MUTED
        self.value.color = ERROR if error else TEXT
        self._fit_value()

    def _fit_value(self, *_args) -> None:
        if not hasattr(self, "value"):
            return
        available = max(dp(100), self.width - dp(44))
        label = self.value
        label.text_size = (None, None)
        size = sp(56)
        label.font_size = size
        label.texture_update()
        while size > sp(20) and label.texture_size[0] > available:
            size -= sp(2)
            label.font_size = size
            label.texture_update()
        # Lock to one line; because the text now fits, it won't wrap.
        label.text_size = (available, max(dp(40), label.height))


class CalcButton(Button):
    """Rounded calculator key with press feedback."""

    bg_color = ListProperty(list(SURFACE))
    pressed_color = ListProperty(list(SURFACE_PRESSED))
    text_color = ListProperty(list(TEXT))
    radius = NumericProperty(dp(19))

    def __init__(self, label="", kind="digit", action=None,
                 font_size=None, **kwargs):
        style = BUTTON_STYLES[kind]
        super().__init__(**kwargs)
        self.text = label
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.bg_color = list(style["bg"])
        self.pressed_color = list(style["press"])
        self.text_color = list(style["text"])
        self.color = self.text_color
        self.bold = style["bold"]
        self.font_size = font_size if font_size is not None else style["font"]
        self.radius = style.get("radius", dp(19))
        self.halign = "center"
        self.valign = "middle"

        with self.canvas.before:
            self._fill_color = Color(*self.bg_color)
            self._key = RoundedRectangle(radius=[self.radius])

        self.bind(pos=self._sync_key, size=self._sync_key, state=self._sync_state)
        self._sync_key()

        if action is not None:
            self.bind(on_release=lambda *_args: action())

    def _sync_key(self, *_args):
        self._key.pos = self.pos
        self._key.size = self.size
        self._key.radius = [self.radius]

    def _sync_state(self, *_args):
        self._fill_color.rgba = (
            self.pressed_color if self.state == "down" else self.bg_color
        )


class BackspaceButton(CalcButton):
    """A font-independent ⌫ icon drawn with Kivy graphics."""

    def __init__(self, action=None, **kwargs):
        super().__init__("", kind="func", action=action, **kwargs)
        with self.canvas.after:
            self._icon_color = Color(*self.text_color)
            self._icon_outline = Line(width=dp(1.7), joint="round", close=True)
            self._icon_slash_a = Line(width=dp(1.7), joint="round")
            self._icon_slash_b = Line(width=dp(1.7), joint="round")
        self.bind(pos=self._draw_icon, size=self._draw_icon)
        self._draw_icon()

    def _draw_icon(self, *_args):
        cx, cy = self.center
        s = min(self.width, self.height) * 0.115
        tip = (cx - s * 0.95, cy)
        notch = (cx - s * 0.22, cy + s * 0.63)
        right = (cx + s * 0.9, cy + s * 0.63)
        bottom = (cx + s * 0.9, cy - s * 0.63)
        lower_notch = (cx - s * 0.22, cy - s * 0.63)
        self._icon_outline.points = [
            *tip, *notch, *right, *bottom, *lower_notch,
        ]
        self._icon_slash_a.points = [
            cx, cy - s * 0.27, cx + s * 0.5, cy + s * 0.27,
        ]
        self._icon_slash_b.points = [
            cx, cy + s * 0.27, cx + s * 0.5, cy - s * 0.27,
        ]


class Logo(BoxLayout):
    """Small app mark: an amber tile with an equals sign."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            self._color = Color(*ACCENT)
            self._tile = RoundedRectangle(radius=[dp(12)])
        self.bind(pos=self._sync, size=self._sync)
        self.add_widget(Label(
            text="=",
            font_size=sp(24),
            bold=True,
            color=ON_ACCENT,
            halign="center",
            valign="middle",
        ))
        self._sync()

    def _sync(self, *_args):
        self._tile.pos = self.pos
        self._tile.size = self.size
        self._tile.radius = [dp(12)]


class HistoryRow(BoxLayout):
    def __init__(self, expression: str, result: str, **kwargs):
        super().__init__(
            orientation="vertical",
            size_hint_y=None,
            height=dp(60),
            padding=[dp(2), dp(6), dp(2), dp(6)],
            spacing=dp(0),
            **kwargs,
        )
        expression_label = Label(
            text=expression,
            font_size=sp(13),
            color=MUTED,
            halign="right",
            valign="middle",
            shorten=True,
            shorten_from="left",
            size_hint_y=None,
            height=dp(21),
        )
        _bind_text_box(expression_label)
        result_label = Label(
            text=result,
            font_size=sp(20),
            bold=True,
            color=TEXT,
            halign="right",
            valign="middle",
            size_hint_y=None,
            height=dp(27),
        )
        _bind_text_box(result_label)
        self.add_widget(expression_label)
        self.add_widget(result_label)

        with self.canvas.after:
            self._line_color = Color(1, 1, 1, 0.055)
            self._line = Rectangle()
        self.bind(pos=self._sync_line, size=self._sync_line)
        self._sync_line()

    def _sync_line(self, *_args):
        self._line.pos = (self.x + dp(2), self.y)
        self._line.size = (max(0, self.width - dp(4)), max(1, dp(0.8)))


class HistoryOverlay(FloatLayout):
    """A scrim + card showing previous calculations."""

    def __init__(self, engine: CalculatorEngine, on_close, **kwargs):
        super().__init__(**kwargs)
        self.engine = engine
        self.on_close = on_close
        self._closing = False
        self.opacity = 0

        with self.canvas.before:
            self._scrim_color = Color(0, 0, 0, 0.66)
            self._scrim = Rectangle()
        self.bind(pos=self._sync_scrim, size=self._sync_scrim)
        self._sync_scrim()

        self.card = FramedBox(
            orientation="vertical",
            size_hint=(0.92, 0.8),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
            padding=[dp(20), dp(16), dp(20), dp(14)],
            spacing=dp(10),
            bg_color=list(PANEL),
            radius=dp(26),
        )

        header = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(38),
            spacing=dp(8),
        )
        title = Label(
            text="History",
            font_size=sp(22),
            bold=True,
            color=TEXT,
            halign="left",
            valign="middle",
        )
        _bind_text_box(title)
        clear_button = CalcButton(
            label="Clear",
            kind="ghost",
            action=self._clear,
            size_hint=(None, 1),
            width=dp(62),
        )
        close_button = CalcButton(
            label="×",
            kind="ghost",
            action=self.close,
            font_size=sp(20),
            size_hint=(None, 1),
            width=dp(38),
        )
        header.add_widget(title)
        header.add_widget(clear_button)
        header.add_widget(close_button)

        subtitle = Label(
            text="Recent calculations",
            font_size=sp(12),
            color=MUTED,
            halign="left",
            valign="middle",
            size_hint_y=None,
            height=dp(18),
        )
        _bind_text_box(subtitle)

        self.body = BoxLayout(orientation="vertical", size_hint=(1, 1))

        self.card.add_widget(header)
        self.card.add_widget(subtitle)
        self.card.add_widget(self.body)
        self.add_widget(self.card)
        self._populate()

        Animation(opacity=1, duration=0.16).start(self)

    def _sync_scrim(self, *_args):
        self._scrim.pos = self.pos
        self._scrim.size = self.size

    def _populate(self) -> None:
        self.body.clear_widgets()
        entries = self.engine.history
        if not entries:
            empty = BoxLayout(orientation="vertical")
            empty.add_widget(Label(
                text="No calculations yet",
                font_size=sp(16),
                color=MUTED,
                halign="center",
                valign="middle",
            ))
            self.body.add_widget(empty)
            return

        scroll = ScrollView(
            size_hint=(1, 1),
            bar_width=dp(3),
            bar_color=(1, 1, 1, 0.16),
            bar_inactive_color=(1, 1, 1, 0.06),
            scroll_type=["bars", "content"],
        )
        grid = GridLayout(
            cols=1,
            size_hint=(1, None),
            spacing=dp(0),
            padding=[0, 0, 0, dp(4)],
        )
        grid.bind(minimum_height=grid.setter("height"))
        for expression, result in entries:
            grid.add_widget(HistoryRow(f"{expression} =", result))
        scroll.add_widget(grid)
        self.body.add_widget(scroll)

    def _clear(self) -> None:
        self.engine.clear_history()
        self._populate()

    def close(self) -> None:
        if self._closing:
            return
        self._closing = True
        animation = Animation(opacity=0, duration=0.12)
        animation.bind(on_complete=lambda *_args: self._finish_close())
        animation.start(self)

    def _finish_close(self) -> None:
        self.on_close()
        if self.parent is not None:
            self.parent.remove_widget(self)

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return False
        if self.card.collide_point(*touch.pos):
            super().on_touch_down(touch)
        else:
            self.close()
        return True


class CalculatorRoot(FloatLayout):
    def __init__(self, engine: CalculatorEngine, **kwargs):
        super().__init__(**kwargs)
        self.engine = engine
        self.history_overlay: HistoryOverlay | None = None

        with self.canvas.before:
            Color(*BG)
            self._background = Rectangle()
        self.bind(pos=self._sync_bg, size=self._sync_bg)
        self._sync_bg()

        content = BoxLayout(
            orientation="vertical",
            padding=[dp(16), dp(14), dp(16), dp(16)],
            spacing=dp(12),
        )

        header = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(42),
            spacing=dp(10),
        )
        logo = Logo(size_hint=(None, 1), width=dp(42))
        title = Label(
            text="PyCalc",
            font_size=sp(21),
            bold=True,
            color=TEXT,
            halign="left",
            valign="middle",
        )
        _bind_text_box(title)
        history_button = CalcButton(
            label="History",
            kind="ghost",
            action=self.open_history,
            size_hint=(None, 1),
            width=dp(86),
        )
        header.add_widget(logo)
        header.add_widget(title)
        header.add_widget(history_button)

        self.display = DisplayCard(engine)

        keypad = GridLayout(
            cols=4,
            spacing=dp(10),
            size_hint=(1, 1),
        )
        for label, action, kind in KEYS:
            if action == "⌫":
                button = BackspaceButton(
                    action=lambda: self.handle("⌫"),
                )
            else:
                button = CalcButton(
                    label=label,
                    kind=kind,
                    action=lambda a=action: self.handle(a),
                )
            keypad.add_widget(button)

        content.add_widget(header)
        content.add_widget(self.display)
        content.add_widget(keypad)
        self.add_widget(content)

        # A barely-there accent glow adds depth to the flat background.
        with self.canvas.before:
            Color(ACCENT[0], ACCENT[1], ACCENT[2], 0.03)
            self._glow = Ellipse()
        self.bind(pos=self._sync_glow, size=self._sync_glow)
        self._sync_glow()

    def _sync_bg(self, *_args):
        self._background.pos = self.pos
        self._background.size = self.size

    def _sync_glow(self, *_args):
        self._glow.pos = (self.width * 0.5 - dp(230), self.height - dp(380))
        self._glow.size = (dp(460), dp(460))

    def handle(self, action: str) -> None:
        if self.history_overlay is not None:
            return
        self.engine.press(action)
        self.display.refresh()

    def open_history(self) -> None:
        if self.history_overlay is not None:
            return
        overlay = HistoryOverlay(self.engine, on_close=self._history_closed)
        self.history_overlay = overlay
        self.add_widget(overlay)

    def close_history(self) -> None:
        if self.history_overlay is not None:
            self.history_overlay.close()

    def _history_closed(self) -> None:
        self.history_overlay = None

    def handle_key(self, key: int, codepoint: str) -> bool:
        if self.history_overlay is not None:
            if key == 27 or codepoint.lower() == "h":
                self.close_history()
            return True

        # Keys without a printable character (Return, Backspace, Esc) first.
        if key in (13, 271):
            self.handle("=")
        elif key in (8, 127):
            self.handle("⌫")
        elif key == 27:
            self.handle("AC")
        elif not codepoint:
            return False
        elif codepoint.isdigit():
            self.handle(codepoint)
        elif codepoint in ".,":
            self.handle(".")
        elif codepoint == "+":
            self.handle("+")
        elif codepoint in ("-", "−"):
            self.handle("−")
        elif codepoint in ("*", "x", "X", "×"):
            self.handle("×")
        elif codepoint in ("/", "÷"):
            self.handle("÷")
        elif codepoint == "%":
            self.handle("%")
        elif codepoint == "=":
            self.handle("=")
        elif codepoint.lower() == "c":
            self.handle("AC")
        elif codepoint.lower() == "h":
            self.open_history()
        else:
            return False
        return True


class CalculatorApp(App):
    title = "PyCalc"

    def build(self):
        Window.clearcolor = BG
        self.engine = CalculatorEngine()
        self.calc_root = CalculatorRoot(self.engine)
        return self.calc_root

    def on_start(self):
        Window.bind(on_key_down=self._on_key_down)

    def on_stop(self):
        Window.unbind(on_key_down=self._on_key_down)

    def _on_key_down(self, _window, key, _scancode, codepoint, _modifiers):
        return self.calc_root.handle_key(key, codepoint or "")


def run() -> None:
    CalculatorApp().run()
