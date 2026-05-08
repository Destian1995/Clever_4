import sys

from kivy.uix.screenmanager import Screen
from kivy.uix.floatlayout import FloatLayout
from kivy.clock import Clock
from kivy.animation import Animation
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle, Ellipse
from kivy.utils import platform
from kivy.metrics import dp

from kivymd.uix.label import MDLabel
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.card import MDCard


# ── Design tokens ────────────────────────────────────────────────────────────
C_PURPLE = [0.55, 0.35, 1.00, 1]
C_CYAN   = [0.00, 0.85, 1.00, 1]
C_TEXT2  = [0.70, 0.70, 0.85, 1]

# Card colours: (normal, pressed)
BTN_COLORS = {
    'start':  ([0.42, 0.24, 0.90, 0.92], [0.55, 0.35, 1.00, 1]),
    'stats':  ([0.06, 0.55, 0.80, 0.92], [0.08, 0.70, 1.00, 1]),
    'exit':   ([0.70, 0.12, 0.22, 0.92], [0.90, 0.20, 0.30, 1]),
}
# ─────────────────────────────────────────────────────────────────────────────


class MenuScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._title_labels = []
        with self.canvas.before:
            Color(0.03, 0.03, 0.10, 1)
            self._bg = Rectangle(pos=self.pos, size=self.size)
            Color(0.55, 0.35, 1.0, 0.07)
            self._glow1 = Ellipse(
                size=(Window.width * 1.3, Window.width * 1.3),
                pos=(-Window.width * 0.2, Window.height * 0.3),
            )
            Color(0.0, 0.85, 1.0, 0.05)
            self._glow2 = Ellipse(
                size=(Window.width * 0.9, Window.width * 0.9),
                pos=(Window.width * 0.3, -Window.width * 0.15),
            )
        self.bind(pos=self._upd_bg, size=self._upd_bg)
        Clock.schedule_once(self._build_ui, 0.05)

    def _upd_bg(self, *_):
        self._bg.pos  = self.pos
        self._bg.size = self.size

    # ── UI ───────────────────────────────────────────────────────────────────
    def _build_ui(self, dt=None):
        root = FloatLayout()

        # ── title area ───────────────────────────────────────────────────────
        self._title_container = FloatLayout(
            size_hint=(1, None),
            height="90dp",
            pos_hint={"top": 0.97},
        )
        root.add_widget(self._title_container)
        Clock.schedule_once(lambda dt: self._animate_title("CLEVER 4"), 0.4)

        # Subtitle
        sub = MDLabel(
            text="Тренировка счёта в уме",
            halign="center",
            font_size="16sp",
            theme_text_color="Custom",
            text_color=C_TEXT2,
            size_hint=(1, None),
            height="24dp",
            pos_hint={"center_x": 0.5, "top": 0.83},
        )
        root.add_widget(sub)

        # ── buttons area ─────────────────────────────────────────────────────
        btn_box = MDBoxLayout(
            orientation="vertical",
            spacing="18dp",
            padding=["24dp", "0dp"],
            size_hint=(1, None),
            pos_hint={"center_x": 0.5, "center_y": 0.46},
        )
        btn_box.bind(minimum_height=btn_box.setter('height'))

        cards = [
            ("Начать тест",  "start", self._start_test),
            ("Статистика",   "stats", self._show_stats),
            ("Выход",        "exit",  self._exit_app),
        ]
        for text, key, callback in cards:
            card = self._make_btn_card(text, key, callback)
            btn_box.add_widget(card)

        root.add_widget(btn_box)

        # ── version label ────────────────────────────────────────────────────
        ver = MDLabel(
            text="v 1.3.0",
            halign="center",
            font_size="12sp",
            theme_text_color="Custom",
            text_color=[0.4, 0.4, 0.5, 0.6],
            size_hint=(1, None),
            height="20dp",
            pos_hint={"center_x": 0.5, "y": 0.01},
        )
        root.add_widget(ver)
        self.add_widget(root)

        # Staggered entrance animation for cards
        for i, child in enumerate(btn_box.children[::-1]):
            child.opacity = 0
            child.pos_hint = dict(child.pos_hint)
            Clock.schedule_once(
                lambda dt, w=child: Animation(opacity=1, duration=0.4).start(w),
                0.6 + i * 0.15,
            )

    # ── button card factory ──────────────────────────────────────────────────
    def _make_btn_card(self, text, key, callback):
        normal_color, pressed_color = BTN_COLORS[key]

        card = MDCard(
            size_hint=(1, None),
            height="70dp",
            radius=[18],
            elevation=8,
            ripple_behavior=True,
            md_bg_color=normal_color[:],
        )

        inner = MDBoxLayout(
            orientation="horizontal",
            padding=["20dp", "0dp"],
            size_hint=(1, 1),
        )
        lbl = MDLabel(
            text=text,
            halign="left",
            valign="middle",
            font_size="20sp",
            bold=True,
            theme_text_color="Custom",
            text_color=[1, 1, 1, 1],
            size_hint=(1, 1),
        )
        lbl.bind(size=lbl.setter('text_size'))
        inner.add_widget(lbl)
        card.add_widget(inner)

        def on_press(inst):
            (Animation(md_bg_color=pressed_color, duration=0.1) +
             Animation(md_bg_color=normal_color[:], duration=0.15)).start(inst)
            callback(inst)

        card.bind(on_press=on_press)
        return card

    # ── title animation ──────────────────────────────────────────────────────
    def _animate_title(self, text, interval=0.09):
        self._title_container.clear_widgets()
        self._title_labels = []

        n = len(text)
        spacing = min(Window.width / (n + 2), dp(42))
        start_x = Window.width / 2 - (n / 2.0) * spacing

        for i, char in enumerate(text):
            x = start_x + i * spacing

            # glow layer
            glow = MDLabel(
                text=char, halign="center", bold=True, font_size="44sp",
                theme_text_color="Custom",
                text_color=[0.0, 0.85, 1.0, 0],
                size_hint=(None, None), size=(dp(48), dp(72)),
                pos=(x - dp(4), dp(4)),
            )
            # main layer
            main = MDLabel(
                text=char, halign="center", bold=True, font_size="40sp",
                theme_text_color="Custom",
                text_color=[1, 1, 1, 0],
                size_hint=(None, None), size=(dp(44), dp(68)),
                pos=(x, dp(8)),
            )
            self._title_container.add_widget(glow)
            self._title_container.add_widget(main)
            self._title_labels.append((glow, main))

        def fade_in(idx):
            if idx < len(self._title_labels):
                glow, main = self._title_labels[idx]
                Animation(text_color=[0.0, 0.85, 1.0, 0.65], duration=0.3).start(glow)
                Animation(text_color=[1, 1, 1, 1], duration=0.25).start(main)
                Clock.schedule_once(lambda dt: fade_in(idx + 1), interval)
            else:
                Clock.schedule_once(self._fade_out_title, 3.5)

        fade_in(0)

    def _fade_out_title(self, dt):
        for glow, main in self._title_labels:
            Animation(text_color=[0.0, 0.85, 1.0, 0], duration=0.3).start(glow)
            Animation(text_color=[1, 1, 1, 0], duration=0.25).start(main)
        Clock.schedule_once(lambda dt: self._animate_title("CLEVER 4"), 1.2)

    # ── navigation ───────────────────────────────────────────────────────────
    def _start_test(self, *_):
        self.manager.current = 'difficulty'

    def _show_stats(self, *_):
        self.manager.current = 'result'

    def _exit_app(self, *_):
        if platform == 'android':
            try:
                from jnius import autoclass
                autoclass('org.kivy.android.PythonActivity').mActivity.finish()
            except Exception:
                pass
        else:
            Window.close()
            sys.exit()
