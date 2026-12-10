from kivy.graphics import Color, Line, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget
from kivy.utils import get_color_from_hex


def rgb(code):
    return get_color_from_hex(code)


BG = rgb("#0D1523")
SURFACE = rgb("#152235")
RAISED = rgb("#1D3047")
BORDER = rgb("#30445C")
TEXT = rgb("#F0F6FF")
MUTED = rgb("#ACBFD5")
MINT = rgb("#70E8CE")
INK = rgb("#102829")
GOLD = rgb("#FFD18A")
PINK = rgb("#FEB3BA")
SKILL_COLORS = tuple(map(rgb, ("#70E8CE", "#ACB5FF", "#FFD18A", "#80C8FF", "#FEB3BA")))


def label(text, size=16, color=TEXT, bold=False, align="left"):
    value = Label(text=text, font_size=sp(size), color=color, bold=bold, halign=align,
                  valign="middle", size_hint_y=None)
    value.bind(width=lambda instance, width: setattr(instance, "text_size", (width, None)))
    value.bind(texture_size=lambda instance, size: setattr(instance, "height", size[1]))
    return value


def stack(spacing=10, padding=0):
    layout = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(spacing),
                       padding=[dp(padding)] * 4)
    layout.bind(minimum_height=layout.setter("height"))
    return layout


def row(*widgets, height=48):
    layout = BoxLayout(size_hint_y=None, height=dp(height), spacing=dp(8))
    for widget in widgets:
        layout.add_widget(widget)
    return layout


def fill(widget, color, radius=18):
    with widget.canvas.before:
        Color(*color)
        rect = RoundedRectangle(radius=[dp(radius)])

    def position(*_):
        rect.pos, rect.size = widget.pos, widget.size

    widget.bind(pos=position, size=position)
    position()


def card(*widgets, color=SURFACE):
    layout = stack(padding=18)
    fill(layout, color)
    for widget in widgets:
        layout.add_widget(widget)
    return layout


def button(text, action, primary=False, danger=False):
    color = MINT if primary else RAISED
    control = Button(text=text, size_hint_y=None, height=dp(48), font_size=sp(15),
                     bold=True, color=INK if primary else (PINK if danger else TEXT),
                     background_normal="", background_down="", background_color=(0, 0, 0, 0),
                     halign="center", valign="middle")
    control.bind(size=lambda instance, size: setattr(instance, "text_size", (size[0] - dp(12), size[1])))
    fill(control, color, 12)
    control.disabled_color = INK if primary else MUTED

    def update_opacity(*_):
        control.opacity = 0.5 if control.disabled else 0.78 if control.state == "down" else 1

    control.bind(state=update_opacity, disabled=update_opacity)
    control.bind(on_release=lambda *_: action())
    return control


class Meter(Widget):
    def __init__(self, value=0, color=MINT, **kwargs):
        super().__init__(size_hint_y=None, height=dp(6), **kwargs)
        self.value = value
        with self.canvas:
            Color(*BORDER)
            self.track = RoundedRectangle(radius=[dp(3)])
            Color(*color)
            self.bar = RoundedRectangle(radius=[dp(3)])
        self.bind(pos=self._draw, size=self._draw)
        self._draw()

    def update(self, value):
        self.value = max(0, min(100, value))
        self._draw()

    def _draw(self, *_):
        self.track.pos = self.bar.pos = self.pos
        self.track.size = self.size
        self.bar.size = (self.width * self.value / 100, self.height)


class ScoreDial(AnchorLayout):
    def __init__(self, value):
        super().__init__(size_hint=(None, None), size=(dp(94), dp(94)))
        self.value = value
        self.add_widget(label(str(value) if value is not None else "—", 27, MINT, True, "center"))
        self.bind(pos=self._draw, size=self._draw)
        self._draw()

    def _draw(self, *_):
        self.canvas.before.clear()
        ring = (*self.center, self.width / 2 - dp(6))
        with self.canvas.before:
            Color(*BORDER)
            Line(circle=ring, width=dp(2))
            if self.value:
                Color(*MINT)
                Line(circle=(*ring, 0, self.value * 3.6), width=dp(2), cap="round")


class TrendChart(Widget):
    def __init__(self, values, goal):
        super().__init__(size_hint_y=None, height=dp(112))
        self.values = values
        self.goal = goal
        self.bind(pos=self._draw, size=self._draw)
        self._draw()

    def _draw(self, *_):
        self.canvas.clear()
        left, right = self.x + dp(5), self.right - dp(5)
        bottom, top = self.y + dp(6), self.top - dp(6)

        def at(value):
            return bottom + (top - bottom) * value / 100

        points = [(left + i * (right - left) / max(1, len(self.values) - 1), at(score))
                  for i, score in enumerate(self.values)]
        if len(points) == 1:
            points = [(self.center_x, points[0][1])]
        with self.canvas:
            Color(*BORDER)
            for level in (0, 50, 100):
                Line(points=(left, at(level), right, at(level)), width=dp(0.7))
            Color(*GOLD)
            Line(points=(left, at(self.goal), right, at(self.goal)), dash_length=dp(5), dash_offset=dp(4))
            Color(*MINT)
            if len(points) > 1:
                Line(points=[coordinate for point in points for coordinate in point], width=dp(1.7))
            for x, y in points:
                Line(circle=(x, y, dp(3)), width=dp(1.5))


class Page(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        fill(self, BG, 0)

    def layout(self, footer=None):
        self.clear_widgets()
        frame = BoxLayout(orientation="vertical")
        self.add_widget(frame)
        scroll = ScrollView(do_scroll_x=False, bar_width=dp(3), scroll_type=["bars", "content"])
        center = AnchorLayout(anchor_y="top", size_hint_y=None)
        body = stack(spacing=14, padding=18)
        body.size_hint_x = None
        center.bind(width=lambda instance, width: setattr(body, "width", min(width, dp(680))))
        body.bind(height=center.setter("height"))
        center.add_widget(body)
        scroll.add_widget(center)
        frame.add_widget(scroll)

        if footer is not None:
            dock = AnchorLayout(size_hint_y=None, height=dp(66), padding=dp(8))
            footer.size_hint_x = None
            dock.bind(width=lambda instance, width: setattr(footer, "width", min(width - dp(16), dp(644))))
            fill(dock, BG, 0)
            dock.add_widget(footer)
            frame.add_widget(dock)
        return body

    def go(self, screen):
        self.manager.current = screen

    def start(self, mode, focus=None):
        test = self.manager.get_screen("test")
        test.mode, test.focus = mode, focus
        self.go("test")
