from kivy.uix.screenmanager import Screen
from kivy.uix.floatlayout import FloatLayout
from kivy.clock import Clock
from kivy.animation import Animation
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle, Ellipse
from kivy.metrics import dp

from kivymd.uix.label import MDLabel
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.card import MDCard


# ── Design tokens ────────────────────────────────────────────────────────────
C_BG     = (0.03, 0.03, 0.10, 1)
C_TEXT2  = [0.70, 0.70, 0.85, 1]

DIFFICULTY_CONFIG = {
    'easy': {
        'label':   'ЛЁГКИЙ',
        'emoji':   'L',
        'desc':    'Простые вычисления\nОднозначные числа',
        'color':   [0.08, 0.60, 0.35, 0.92],
        'pressed': [0.12, 0.80, 0.45, 1],
        'badge':   [0.12, 0.80, 0.45, 0.25],
    },
    'medium': {
        'label':   'СРЕДНИЙ',
        'emoji':   'M',
        'desc':    'Многошаговые задачи\nДвузначные числа',
        'color':   [0.55, 0.35, 1.00, 0.92],
        'pressed': [0.65, 0.45, 1.00, 1],
        'badge':   [0.65, 0.45, 1.00, 0.25],
    },
    'hard': {
        'label':   'СЛОЖНЫЙ',
        'emoji':   'H',
        'desc':    'Цепочки операций\nПроценты и степени',
        'color':   [0.80, 0.15, 0.20, 0.92],
        'pressed': [1.00, 0.22, 0.28, 1],
        'badge':   [1.00, 0.22, 0.28, 0.25],
    },
}
# ─────────────────────────────────────────────────────────────────────────────


class DifficultyScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            Color(*C_BG)
            self._bg = Rectangle(pos=self.pos, size=self.size)
            Color(0.55, 0.35, 1.0, 0.06)
            self._glow = Ellipse(
                size=(Window.width * 1.2, Window.width * 1.2),
                pos=(-Window.width * 0.1, Window.height * 0.3),
            )
        self.bind(pos=self._upd_bg, size=self._upd_bg)
        Clock.schedule_once(self._build_ui, 0.05)

    def _upd_bg(self, *_):
        self._bg.pos  = self.pos
        self._bg.size = self.size

    def _build_ui(self, dt=None):
        self.clear_widgets()
        root = FloatLayout()

        # ── back arrow ───────────────────────────────────────────────────────
        back = MDCard(
            size_hint=(None, None),
            size=("52dp", "52dp"),
            radius=[26],
            elevation=4,
            ripple_behavior=True,
            md_bg_color=[0.12, 0.12, 0.25, 1],
            pos_hint={"x": 0.04, "top": 0.97},
        )
        back_lbl = MDLabel(
            text="<",
            halign="center",
            valign="middle",
            font_size="22sp",
            theme_text_color="Custom",
            text_color=[1, 1, 1, 0.85],
            size_hint=(1, 1),
        )
        back.add_widget(back_lbl)
        back.bind(on_press=self._go_back)
        root.add_widget(back)

        # ── title ────────────────────────────────────────────────────────────
        title = MDLabel(
            text="Уровень сложности",
            halign="center",
            bold=True,
            font_size="26sp",
            theme_text_color="Custom",
            text_color=[1, 1, 1, 1],
            size_hint=(0.85, None),
            height="48dp",
            pos_hint={"center_x": 0.5, "top": 0.96},
        )
        root.add_widget(title)

        sub = MDLabel(
            text="Выбери уровень для теста",
            halign="center",
            font_size="15sp",
            theme_text_color="Custom",
            text_color=C_TEXT2,
            size_hint=(1, None),
            height="24dp",
            pos_hint={"center_x": 0.5, "top": 0.87},
        )
        root.add_widget(sub)

        # ── difficulty cards ─────────────────────────────────────────────────
        cards_box = MDBoxLayout(
            orientation="vertical",
            spacing="18dp",
            padding=["20dp", "0dp"],
            size_hint=(1, None),
            pos_hint={"center_x": 0.5, "center_y": 0.48},
        )
        cards_box.bind(minimum_height=cards_box.setter('height'))

        for key in ('easy', 'medium', 'hard'):
            card = self._make_diff_card(key)
            cards_box.add_widget(card)

        root.add_widget(cards_box)
        self.add_widget(root)

        # Staggered entrance
        for i, child in enumerate(cards_box.children[::-1]):
            child.opacity = 0
            Clock.schedule_once(
                lambda dt, w=child: Animation(opacity=1, duration=0.35).start(w),
                0.1 + i * 0.12,
            )

    def _make_diff_card(self, key):
        cfg = DIFFICULTY_CONFIG[key]

        card = MDCard(
            size_hint=(1, None),
            height="96dp",
            radius=[20],
            elevation=10,
            ripple_behavior=True,
            md_bg_color=[0.08, 0.08, 0.22, 0.95],
        )

        row = MDBoxLayout(
            orientation="horizontal",
            padding=["16dp", "12dp"],
            spacing="14dp",
            size_hint=(1, 1),
        )

        # Coloured badge square
        badge = MDCard(
            size_hint=(None, None),
            size=("64dp", "64dp"),
            radius=[16],
            elevation=0,
            md_bg_color=cfg['badge'],
        )
        badge_lbl = MDLabel(
            text=cfg['emoji'],
            halign="center",
            valign="middle",
            font_size="30sp",
            size_hint=(1, 1),
        )
        badge.add_widget(badge_lbl)
        row.add_widget(badge)

        # Text column
        text_col = MDBoxLayout(orientation="vertical", size_hint=(1, 1), spacing="4dp")
        name_lbl = MDLabel(
            text=cfg['label'],
            bold=True,
            font_size="18sp",
            theme_text_color="Custom",
            text_color=cfg['color'],
            halign="left",
            size_hint=(1, None),
            height="28dp",
        )
        name_lbl.bind(size=name_lbl.setter('text_size'))
        desc_lbl = MDLabel(
            text=cfg['desc'],
            font_size="13sp",
            theme_text_color="Custom",
            text_color=C_TEXT2,
            halign="left",
            size_hint=(1, 1),
        )
        desc_lbl.bind(size=desc_lbl.setter('text_size'))
        text_col.add_widget(name_lbl)
        text_col.add_widget(desc_lbl)
        row.add_widget(text_col)

        # Arrow
        arr = MDLabel(
            text="›",
            halign="right",
            valign="middle",
            font_size="28sp",
            theme_text_color="Custom",
            text_color=[1, 1, 1, 0.4],
            size_hint=(None, 1),
            width="30dp",
        )
        row.add_widget(arr)

        card.add_widget(row)

        difficulty_key = key  # closure capture

        def on_press(inst):
            norm = [0.08, 0.08, 0.22, 0.95]
            hi   = cfg['color'][:]
            hi[3] = 0.25
            (Animation(md_bg_color=hi, duration=0.1) +
             Animation(md_bg_color=norm, duration=0.15)).start(inst)
            Clock.schedule_once(lambda dt: self._select(difficulty_key), 0.15)

        card.bind(on_press=on_press)
        return card

    def _select(self, difficulty):
        test_screen = self.manager.get_screen('test')
        test_screen.difficulty = difficulty
        test_screen._do_countdown = True
        self.manager.current = 'test'

    def _go_back(self, *_):
        self.manager.current = 'menu'
