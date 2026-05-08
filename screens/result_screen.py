from kivy.uix.screenmanager import Screen
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.scrollview import ScrollView
from kivy.clock import Clock
from kivy.animation import Animation
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle, Ellipse
from kivy.metrics import dp
from kivy.properties import NumericProperty

from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDRaisedButton, MDFlatButton
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.card import MDCard
from kivymd.uix.progressbar import MDProgressBar

from database import get_progress, reset_all_scores


# ── Design tokens ────────────────────────────────────────────────────────────
C_BG     = (0.03, 0.03, 0.10, 1)
C_CARD   = [0.08, 0.08, 0.22, 0.97]
C_PURPLE = [0.55, 0.35, 1.00, 1]
C_CYAN   = [0.00, 0.85, 1.00, 1]
C_GOLD   = [1.00, 0.82, 0.00, 1]
C_GREEN  = [0.10, 0.80, 0.45, 1]
C_TEXT2  = [0.70, 0.70, 0.85, 1]

# Max points per category (matches iq_calculator)
# 7 math tasks max 15 pts each
MATH_MAX = 7 * 15  # 105

MATH_COLOR = [1.00, 0.82, 0.00, 1]
# ─────────────────────────────────────────────────────────────────────────────


class _IQCounter(MDLabel):
    """MDLabel whose displayed number counts up from 0 to target."""
    _val = NumericProperty(0)

    def on__val(self, *_):
        self.text = f"IQ: {int(self._val)}"

    def count_to(self, target, duration=1.8):
        Animation(_val=target, duration=duration, t='out_cubic').start(self)


class StatsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._setup_bg()

    # ── background ───────────────────────────────────────────────────────────
    def _setup_bg(self):
        with self.canvas.before:
            Color(*C_BG)
            self._bg = Rectangle(pos=self.pos, size=self.size)
            Color(0.55, 0.35, 1.0, 0.06)
            self._glow = Ellipse(
                size=(Window.width * 1.1, Window.width * 1.1),
                pos=(-Window.width * 0.05, Window.height * 0.28),
            )
        self.bind(pos=self._upd_bg, size=self._upd_bg)

    def _upd_bg(self, *_):
        self._bg.pos  = self.pos
        self._bg.size = self.size

    # ── lifecycle ─────────────────────────────────────────────────────────────
    def on_pre_enter(self, *_):
        self._build_ui()

    # ── UI ───────────────────────────────────────────────────────────────────
    def _build_ui(self):
        self.clear_widgets()
        progress = get_progress()

        scroll = ScrollView(size_hint=(1, 1))
        content = MDBoxLayout(
            orientation="vertical",
            padding=["16dp", "20dp"],
            spacing="14dp",
            size_hint=(1, None),
        )
        content.bind(minimum_height=content.setter('height'))

        # ── Title ─────────────────────────────────────────────────────────────
        title = MDLabel(
            text="РЕЗУЛЬТАТЫ",
            halign="center",
            bold=True,
            font_size="22sp",
            theme_text_color="Custom",
            text_color=C_TEXT2,
            size_hint=(1, None),
            height="36dp",
        )
        content.add_widget(title)

        if not progress:
            no_data = MDLabel(
                text="Нет данных.\nПройди тест хотя бы один раз.",
                halign="center",
                font_size="17sp",
                theme_text_color="Custom",
                text_color=C_TEXT2,
                size_hint=(1, None),
                height="80dp",
            )
            content.add_widget(no_data)
        else:
            # ── IQ card ───────────────────────────────────────────────────────
            iq_card = MDCard(
                orientation="vertical",
                size_hint=(1, None),
                height="140dp",
                radius=[24],
                elevation=14,
                md_bg_color=[0.12, 0.06, 0.28, 1],
                padding=["20dp", "16dp"],
                spacing="4dp",
            )

            iq_value = int(progress.get('iq_score', 85))

            self._iq_counter = _IQCounter(
                text="IQ: 0",
                halign="center",
                bold=True,
                font_size="52sp",
                theme_text_color="Custom",
                text_color=C_GOLD,
                size_hint=(1, 1),
            )
            iq_card.add_widget(self._iq_counter)

            total_tests = progress.get('total_tests', 0)
            tests_lbl = MDLabel(
                text=f"Тестов пройдено: {total_tests}",
                halign="center",
                font_size="13sp",
                theme_text_color="Custom",
                text_color=[*C_GOLD[:3], 0.55],
                size_hint=(1, None),
                height="22dp",
            )
            iq_card.add_widget(tests_lbl)
            content.add_widget(iq_card)

            # Animate counter after a short delay
            Clock.schedule_once(
                lambda dt: self._iq_counter.count_to(iq_value), 0.4)

            # ── Math score card ───────────────────────────────────────────────
            score = progress.get('math_score', 0)
            pct = min(100, int(score / MATH_MAX * 100)) if MATH_MAX else 0

            math_card = MDCard(
                orientation="vertical",
                size_hint=(1, None),
                height="110dp",
                radius=[20],
                elevation=10,
                md_bg_color=[0.10, 0.08, 0.25, 1],
                padding=["18dp", "12dp"],
                spacing="8dp",
            )

            score_row = MDBoxLayout(
                orientation="horizontal",
                size_hint=(1, None),
                height="30dp",
                spacing="8dp",
            )
            score_name = MDLabel(
                text="Счёт в уме",
                halign="left",
                valign="middle",
                font_size="16sp",
                theme_text_color="Custom",
                text_color=MATH_COLOR,
                size_hint=(1, 1),
            )
            score_name.bind(size=score_name.setter('text_size'))

            score_val = MDLabel(
                text=f"{score} / {MATH_MAX}  ({pct}%)",
                halign="right",
                valign="middle",
                font_size="14sp",
                theme_text_color="Custom",
                text_color=[1, 1, 1, 0.85],
                size_hint=(None, 1),
                width="160dp",
            )
            score_row.add_widget(score_name)
            score_row.add_widget(score_val)
            math_card.add_widget(score_row)

            math_bar = MDProgressBar(
                value=0,
                color=MATH_COLOR,
                size_hint=(1, None),
                height="10dp",
            )
            math_card.add_widget(math_bar)

            tasks_lbl = MDLabel(
                text="7 заданий на счёт в уме",
                halign="left",
                font_size="12sp",
                theme_text_color="Custom",
                text_color=[*MATH_COLOR[:3], 0.55],
                size_hint=(1, None),
                height="18dp",
            )
            math_card.add_widget(tasks_lbl)

            content.add_widget(math_card)
            Clock.schedule_once(
                lambda dt: Animation(value=pct, duration=1.0, t='out_cubic').start(math_bar),
                0.5,
            )

        # ── Action buttons ────────────────────────────────────────────────────
        content.add_widget(MDBoxLayout(size_hint=(1, None), height="8dp"))  # spacer

        retry_btn = MDRaisedButton(
            text="ПРОЙТИ СНОВА",
            font_size="16sp",
            size_hint=(1, None),
            height="56dp",
            md_bg_color=C_PURPLE,
            elevation=8,
            on_press=self._restart,
        )
        content.add_widget(retry_btn)

        back_btn = MDRaisedButton(
            text="Главное меню",
            font_size="15sp",
            size_hint=(1, None),
            height="48dp",
            md_bg_color=[0.08, 0.08, 0.22, 1],
            elevation=4,
            on_press=self._go_back,
        )
        content.add_widget(back_btn)

        clear_btn = MDRaisedButton(
            text="Очистить историю",
            font_size="14sp",
            size_hint=(1, None),
            height="44dp",
            md_bg_color=[0.45, 0.08, 0.10, 1],
            elevation=4,
            on_press=self._confirm_clear,
        )
        content.add_widget(clear_btn)

        content.add_widget(MDBoxLayout(size_hint=(1, None), height="16dp"))  # bottom pad

        scroll.add_widget(content)
        self.add_widget(scroll)

        # Entrance animation for the card section
        content.opacity = 0
        Animation(opacity=1, duration=0.4).start(content)

    # ── navigation ───────────────────────────────────────────────────────────
    def _restart(self, *_):
        self.manager.get_screen('test').restart_test()
        self.manager.current = 'test'

    def _go_back(self, *_):
        self.manager.current = 'menu'

    def _confirm_clear(self, *_):
        """Показываем подтверждающую карточку поверх экрана."""
        if hasattr(self, '_confirm_overlay') and self._confirm_overlay.parent:
            return  # уже открыта

        overlay = MDCard(
            orientation="vertical",
            size_hint=(0.82, None),
            height="220dp",
            radius=[24],
            elevation=20,
            md_bg_color=[0.08, 0.05, 0.18, 1],
            pos_hint={"center_x": 0.5, "center_y": 0.5},
            padding=["24dp", "20dp"],
            spacing="14dp",
        )

        title = MDLabel(
            text="Очистить историю?",
            halign="center",
            font_size="18sp",
            theme_text_color="Custom",
            text_color=[1, 1, 1, 1],
            size_hint=(1, None),
            height="28dp",
        )
        overlay.add_widget(title)

        sub = MDLabel(
            text="Все результаты и статистика\nбудут удалены.",
            halign="center",
            font_size="14sp",
            theme_text_color="Custom",
            text_color=C_TEXT2,
            size_hint=(1, 1),
        )
        overlay.add_widget(sub)

        btn_row = MDBoxLayout(
            orientation="horizontal",
            size_hint=(1, None),
            height="48dp",
            spacing="12dp",
        )

        cancel_btn = MDRaisedButton(
            text="Отмена",
            font_size="14sp",
            size_hint=(1, 1),
            md_bg_color=[0.15, 0.15, 0.30, 1],
            elevation=4,
            on_press=lambda *_: self._close_confirm(),
        )
        confirm_btn = MDRaisedButton(
            text="Удалить",
            font_size="14sp",
            size_hint=(1, 1),
            md_bg_color=[0.75, 0.10, 0.15, 1],
            elevation=6,
            on_press=lambda *_: self._clear_history(),
        )
        btn_row.add_widget(cancel_btn)
        btn_row.add_widget(confirm_btn)
        overlay.add_widget(btn_row)

        self._confirm_overlay = overlay
        self.add_widget(overlay)

        overlay.opacity = 0
        Animation(opacity=1, duration=0.2).start(overlay)

    def _close_confirm(self):
        if hasattr(self, '_confirm_overlay') and self._confirm_overlay.parent:
            anim = Animation(opacity=0, duration=0.15)
            anim.bind(on_complete=lambda *_: (
                self._confirm_overlay.parent.remove_widget(self._confirm_overlay)
                if self._confirm_overlay.parent else None
            ))
            anim.start(self._confirm_overlay)

    def _clear_history(self):
        self._close_confirm()
        reset_all_scores()
        Clock.schedule_once(lambda dt: self._build_ui(), 0.25)
