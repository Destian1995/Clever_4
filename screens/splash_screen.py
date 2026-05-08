from kivy.uix.screenmanager import Screen
from kivy.uix.floatlayout import FloatLayout
from kivy.clock import Clock
from kivy.animation import Animation
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle, Ellipse

from kivymd.uix.label import MDLabel
from kivymd.uix.boxlayout import MDBoxLayout


# ── Design tokens ────────────────────────────────────────────────────────────
C_BG      = (0.03, 0.03, 0.10, 1)
C_PURPLE  = [0.55, 0.35, 1.00, 1]
C_CYAN    = [0.00, 0.85, 1.00, 1]
C_TEXT2   = [0.70, 0.70, 0.85, 1]
# ─────────────────────────────────────────────────────────────────────────────


class SplashScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            Color(*C_BG)
            self._bg = Rectangle(pos=self.pos, size=self.size)
            Color(0.55, 0.35, 1.0, 0.07)
            self._glow1 = Ellipse(
                size=(Window.width * 1.1, Window.width * 1.1),
                pos=(-Window.width * 0.05, Window.height * 0.35))
            Color(0.0, 0.85, 1.0, 0.05)
            self._glow2 = Ellipse(
                size=(Window.width * 0.9, Window.width * 0.9),
                pos=(Window.width * 0.1, -Window.width * 0.2))
        self.bind(pos=self._upd_bg, size=self._upd_bg)

    def _upd_bg(self, *_):
        self._bg.pos  = self.pos
        self._bg.size = self.size

    # ── enter ────────────────────────────────────────────────────────────────
    def on_enter(self, *args):
        self._build_ui()
        Clock.schedule_once(self._go_to_menu, 3.0)

    def _build_ui(self):
        self.clear_widgets()
        root = FloatLayout()

        # Floating decorative chars (only ASCII-safe)
        symbols = ["÷", "×", "∑", "√", "%", "²", "³", "+"]
        positions = [0.06, 0.18, 0.30, 0.42, 0.54, 0.66, 0.78, 0.90]
        for sym, xp in zip(symbols, positions):
            lbl = MDLabel(
                text=sym,
                font_size="22sp",
                theme_text_color="Custom",
                text_color=[0.55, 0.35, 1.0, 0.18],
                size_hint=(None, None),
                size=("32dp", "32dp"),
                pos_hint={"center_x": xp, "center_y": 0.88},
                halign="center",
            )
            root.add_widget(lbl)

        # "CLEVER" — big purple
        self.lbl_clever = MDLabel(
            text="CLEVER",
            halign="center",
            bold=True,
            font_size="54sp",
            theme_text_color="Custom",
            text_color=[0.55, 0.35, 1.0, 0],
            size_hint=(1, None),
            height="80dp",
            pos_hint={"center_x": 0.5, "center_y": 0.62},
        )
        root.add_widget(self.lbl_clever)

        # "4" — cyan, huge
        self.lbl_four = MDLabel(
            text="4",
            halign="center",
            bold=True,
            font_size="96sp",
            theme_text_color="Custom",
            text_color=[0.00, 0.85, 1.0, 0],
            size_hint=(1, None),
            height="130dp",
            pos_hint={"center_x": 0.5, "center_y": 0.46},
        )
        root.add_widget(self.lbl_four)

        # Subtitle
        self.lbl_sub = MDLabel(
            text="Тренировка счёта в уме",
            halign="center",
            font_size="17sp",
            theme_text_color="Custom",
            text_color=[0.70, 0.70, 0.85, 0],
            size_hint=(1, None),
            height="30dp",
            pos_hint={"center_x": 0.5, "center_y": 0.28},
        )
        root.add_widget(self.lbl_sub)

        # Tagline dots
        self.lbl_dots = MDLabel(
            text=". . .",
            halign="center",
            font_size="18sp",
            theme_text_color="Custom",
            text_color=[0.55, 0.35, 1.0, 0],
            size_hint=(1, None),
            height="24dp",
            pos_hint={"center_x": 0.5, "center_y": 0.14},
        )
        root.add_widget(self.lbl_dots)

        self.add_widget(root)

        # Staggered fade-in
        Clock.schedule_once(
            lambda dt: Animation(text_color=[0.55, 0.35, 1.0, 1], duration=0.9).start(self.lbl_clever), 0.2)
        Clock.schedule_once(
            lambda dt: Animation(text_color=[0.00, 0.85, 1.0, 1], duration=0.9).start(self.lbl_four), 0.5)
        Clock.schedule_once(
            lambda dt: Animation(text_color=[0.70, 0.70, 0.85, 1], duration=0.8).start(self.lbl_sub), 0.8)
        Clock.schedule_once(
            lambda dt: Animation(text_color=[0.55, 0.35, 1.0, 0.7], duration=0.6).start(self.lbl_dots), 1.1)

    def _go_to_menu(self, dt):
        self.manager.current = 'menu'
