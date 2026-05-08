import math

from kivy.uix.screenmanager import Screen
from kivy.uix.floatlayout import FloatLayout
from kivy.clock import Clock
from kivy.animation import Animation
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp

from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDRaisedButton
from kivymd.uix.textfield import MDTextField
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.card import MDCard
from kivymd.uix.progressbar import MDProgressBar

from tasks.mental_math import generate_task as gen_math, check_math_answer
from database import save_scores
from utils.iq_calculator import calculate_iq


# ── Design tokens ────────────────────────────────────────────────────────────
C_BG      = (0.03, 0.03, 0.10, 1)
C_CARD    = [0.08, 0.08, 0.22, 0.97]
C_PURPLE  = [0.55, 0.35, 1.00, 1]
C_CYAN    = [0.00, 0.85, 1.00, 1]
C_GREEN   = [0.10, 0.80, 0.45, 1]
C_RED     = [0.90, 0.18, 0.25, 1]
C_ORANGE  = [1.00, 0.58, 0.00, 1]
C_GOLD    = [1.00, 0.82, 0.00, 1]
C_TEXT2   = [0.70, 0.70, 0.85, 1]

MATH_COLOR = [1.00, 0.82, 0.00, 1]   # gold for math category
# ─────────────────────────────────────────────────────────────────────────────


def _task_time(task_str):
    """
    Оценивает, сколько секунд дать на задание по содержимому выражения.
    Минимум 60 секунд.

    Логика:
      base = 60 s
      +20 s  за каждую пару скобок (вложенность)
      +20 s  если есть * или /
      +25 s  если есть sqrt, ^, % или ___ (нестандартная операция)
    Максимум — 180 s
    """
    t = 60
    t += task_str.count('(') * 20
    if '*' in task_str or '/' in task_str:
        t += 20
    if any(sym in task_str for sym in ('√', '^', '%', '___')):
        t += 25
    return min(t, 180)


def _calc_points(task_str, is_correct):
    if not is_correct:
        return 0
    if task_str.count('(') >= 2:
        return 15
    if '^' in task_str or '%' in task_str or '√' in task_str or '___' in task_str:
        return 12
    if '*' in task_str or '/' in task_str or 'x' in task_str:
        return 10
    return 8



class TestScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.difficulty = "medium"
        self.tasks = []
        self.current_index = 0
        self.answers_log = []
        self.streak = 0
        self._timer_event = None
        self._task_layout = None

    # ── background ───────────────────────────────────────────────────────────
    def _setup_bg(self):
        if not hasattr(self, '_bg'):
            with self.canvas.before:
                Color(*C_BG)
                self._bg = Rectangle(pos=self.pos, size=self.size)
            self.bind(pos=self._upd_bg, size=self._upd_bg)

    def _upd_bg(self, *_):
        self._bg.pos  = self.pos
        self._bg.size = self.size

    # ── lifecycle ─────────────────────────────────────────────────────────────
    def on_enter(self):
        self._setup_bg()
        self.clear_widgets()

        if getattr(self, '_do_countdown', False):
            self._do_countdown = False
            self._reset()
            self._generate()
            self._countdown(3)
        else:
            self._reset()
            self._generate()
            self._show_task()

    # ── countdown 3-2-1 ──────────────────────────────────────────────────────
    def _countdown(self, n):
        self.clear_widgets()
        overlay = FloatLayout()

        num_lbl = MDLabel(
            text=str(n),
            halign="center",
            bold=True,
            font_size="96sp",
            theme_text_color="Custom",
            text_color=[*C_CYAN[:3], 0],
            size_hint=(1, None),
            height="140dp",
            pos_hint={"center_x": 0.5, "center_y": 0.55},
        )
        overlay.add_widget(num_lbl)

        hint = MDLabel(
            text="Готовься считать!" if n == 3 else "",
            halign="center",
            font_size="18sp",
            theme_text_color="Custom",
            text_color=C_TEXT2,
            size_hint=(1, None),
            height="28dp",
            pos_hint={"center_x": 0.5, "center_y": 0.38},
        )
        overlay.add_widget(hint)
        self.add_widget(overlay)

        anim_in  = Animation(text_color=[*C_CYAN[:3], 1], duration=0.25)
        anim_out = Animation(text_color=[*C_CYAN[:3], 0], duration=0.45)
        (anim_in + anim_out).start(num_lbl)

        def _next(dt):
            if n > 1:
                self._countdown(n - 1)
            else:
                self.clear_widgets()
                self._show_task()

        Clock.schedule_once(_next, 0.85)

    # ── task generation ──────────────────────────────────────────────────────
    def _generate(self):
        d = self.difficulty
        # 7 математических заданий с прогрессирующей сложностью внутри сессии
        diff_seq = {
            'easy':   ['easy',   'easy',   'easy',   'medium', 'medium', 'medium', 'hard'],
            'medium': ['easy',   'medium', 'medium', 'medium', 'hard',   'hard',   'hard'],
            'hard':   ['medium', 'hard',   'hard',   'hard',   'hard',   'hard',   'hard'],
        }[d]
        self.tasks = [
            ('счет в уме',) + gen_math(lvl) for lvl in diff_seq
        ]

    def _reset(self):
        self.current_index = 0
        self.tasks = []
        self.answers_log.clear()
        self.streak = 0
        self._stop_timers()

    def _stop_timers(self):
        if self._timer_event:
            Clock.unschedule(self._timer_event)
            self._timer_event = None

    # ── show task ─────────────────────────────────────────────────────────────
    def _show_task(self):
        self._stop_timers()
        self.clear_widgets()

        total = len(self.tasks)
        if self.current_index >= total:
            self._finish_screen()
            return

        category, sequence, question, answer = self.tasks[self.current_index]

        root = FloatLayout()
        self._task_layout = root

        # ── header ───────────────────────────────────────────────────────────
        header = MDBoxLayout(
            orientation="horizontal",
            size_hint=(1, None),
            height="52dp",
            padding=["16dp", "8dp"],
            spacing="8dp",
            pos_hint={"top": 1},
            md_bg_color=[0.05, 0.05, 0.15, 1],
        )

        # "Счёт в уме" badge
        badge_card = MDCard(
            size_hint=(None, None),
            size=("160dp", "34dp"),
            radius=[17],
            elevation=0,
            md_bg_color=[*MATH_COLOR[:3], 0.2],
        )
        badge_lbl = MDLabel(
            text="СЧЁТ В УМЕ",
            halign="center",
            valign="middle",
            font_size="11sp",
            theme_text_color="Custom",
            text_color=MATH_COLOR,
            size_hint=(1, 1),
        )
        badge_card.add_widget(badge_lbl)
        header.add_widget(badge_card)

        header.add_widget(MDBoxLayout(size_hint=(1, 1)))

        # Task counter
        counter_lbl = MDLabel(
            text=f"{self.current_index + 1} / {total}",
            halign="right",
            valign="middle",
            font_size="14sp",
            theme_text_color="Custom",
            text_color=C_TEXT2,
            size_hint=(None, 1),
            width="64dp",
        )
        header.add_widget(counter_lbl)

        # Streak badge
        if self.streak >= 2:
            streak_card = MDCard(
                size_hint=(None, None),
                size=("70dp", "34dp"),
                radius=[17],
                elevation=0,
                md_bg_color=[*C_GOLD[:3], 0.2],
            )
            streak_lbl = MDLabel(
                text=f"x{self.streak}",
                halign="center",
                valign="middle",
                font_size="13sp",
                theme_text_color="Custom",
                text_color=C_GOLD,
                size_hint=(1, 1),
            )
            streak_card.add_widget(streak_lbl)
            header.add_widget(streak_card)

        root.add_widget(header)

        # ── progress bar ──────────────────────────────────────────────────────
        self._prog_bar = MDProgressBar(
            value=(self.current_index / total) * 100,
            color=MATH_COLOR,
            size_hint=(1, None),
            height="4dp",
            pos_hint={"top": 0.918},
        )
        root.add_widget(self._prog_bar)

        # ── timer bar ────────────────────────────────────────────────────────
        self._timer_bar = MDProgressBar(
            value=100,
            color=C_PURPLE,
            size_hint=(1, None),
            height="5dp",
            pos_hint={"top": 0.903},
        )
        root.add_widget(self._timer_bar)

        # ── main content card ─────────────────────────────────────────────────
        content_card = MDCard(
            orientation="vertical",
            size_hint=(0.94, None),
            height="210dp",
            radius=[24],
            elevation=12,
            md_bg_color=C_CARD,
            pos_hint={"center_x": 0.5, "top": 0.88},
            padding=["20dp", "16dp"],
            spacing="8dp",
        )

        q_lbl = MDLabel(
            text=question,
            halign="center",
            font_size="14sp",
            theme_text_color="Custom",
            text_color=C_TEXT2,
            size_hint=(1, None),
            height="22dp",
        )
        content_card.add_widget(q_lbl)

        self._seq_lbl = MDLabel(
            text=sequence,
            halign="center",
            font_size="42sp",
            theme_text_color="Custom",
            text_color=C_GOLD,
            size_hint=(1, 1),
        )
        content_card.add_widget(self._seq_lbl)

        self._time_lbl = MDLabel(
            text="",
            halign="right",
            valign="top",
            font_size="13sp",
            theme_text_color="Custom",
            text_color=[*C_GOLD[:3], 0.6],
            size_hint=(1, None),
            height="20dp",
        )
        content_card.add_widget(self._time_lbl)

        root.add_widget(content_card)

        # ── input area ────────────────────────────────────────────────────────
        input_card = MDCard(
            orientation="vertical",
            size_hint=(0.94, None),
            height="150dp",
            radius=[20],
            elevation=6,
            md_bg_color=[0.06, 0.06, 0.18, 0.98],
            pos_hint={"center_x": 0.5, "top": 0.56},
            padding=["16dp", "12dp"],
            spacing="10dp",
        )

        self._answer_input = MDTextField(
            hint_text="Введи ответ",
            multiline=False,
            font_size="22sp",
            line_color_focus=C_PURPLE,
            hint_text_color_focus=C_TEXT2,
            size_hint=(1, None),
            height="52dp",
        )
        input_card.add_widget(self._answer_input)

        self._submit_btn = MDRaisedButton(
            text="ПРОВЕРИТЬ",
            font_size="16sp",
            size_hint=(1, None),
            height="48dp",
            md_bg_color=C_PURPLE,
            elevation=6,
            on_press=self._submit,
        )
        input_card.add_widget(self._submit_btn)
        root.add_widget(input_card)

        self.add_widget(root)

        # ── start timer ───────────────────────────────────────────────────────
        total_time = _task_time(sequence)
        self._start_timer_bar(total_time, on_expire=self._time_expired)

    # ── timer bar ─────────────────────────────────────────────────────────────
    def _start_timer_bar(self, total, on_expire=None):
        self._timer_total = total
        self._timer_elapsed = 0.0
        self._timer_on_expire = on_expire

        def _tick(dt):
            self._timer_elapsed += dt
            pct = max(0.0, 1.0 - self._timer_elapsed / self._timer_total)
            self._timer_bar.value = pct * 100

            # Colour shift
            if pct > 0.5:
                self._timer_bar.color = C_PURPLE
            elif pct > 0.25:
                self._timer_bar.color = C_ORANGE
            else:
                self._timer_bar.color = C_RED

            # Update seconds display on math tasks
            try:
                remaining = max(0, int(self._timer_total - self._timer_elapsed) + 1)
                self._time_lbl.text = f"{remaining} s"
            except Exception:
                pass

            if pct <= 0:
                Clock.unschedule(self._timer_event)
                self._timer_event = None
                if callable(self._timer_on_expire):
                    Clock.schedule_once(lambda dt: self._timer_on_expire(), 0)
                return False

        self._timer_event = Clock.schedule_interval(_tick, 1 / 30)

    def _time_expired(self):
        """Auto-submit when math timer runs out."""
        self._record_answer("", self.tasks[self.current_index])

    # ── submit ────────────────────────────────────────────────────────────────
    def _submit(self, *_):
        if self._answer_input.disabled:
            return
        self._answer_input.disabled = True
        self._submit_btn.disabled = True
        self._stop_timers()

        user_text = self._answer_input.text.strip()
        self._record_answer(user_text, self.tasks[self.current_index])

    def _record_answer(self, user_text, task_tuple):
        self._stop_timers()
        category, task_str, question, correct = task_tuple

        is_correct = check_math_answer(user_text, correct)
        points = _calc_points(task_str, is_correct)
        self.streak = self.streak + 1 if is_correct else 0

        self.answers_log.append({
            'category': category,
            'is_correct': is_correct,
            'points': points,
            'task': task_str,
        })

        self.current_index += 1
        self._show_feedback(is_correct, correct, points)

    # ── feedback overlay ──────────────────────────────────────────────────────
    def _show_feedback(self, is_correct, correct_answer, points):
        """Slide-in banner at bottom — no dialog needed."""
        if is_correct:
            bg_color = [*C_GREEN[:3], 0.95]
            main_text = f"Верно!   +{points} очков"
            sub_text = "Отлично, серия продолжается!" if self.streak >= 3 else ""
        else:
            bg_color = [*C_RED[:3], 0.95]
            main_text = f"Неверно.   Ответ: {correct_answer}"
            sub_text = "Не сдавайся!"

        banner = MDCard(
            orientation="vertical",
            size_hint=(1, None),
            height="100dp",
            radius=[0, 0, 0, 0],
            elevation=0,
            md_bg_color=bg_color,
            pos_hint={"x": 0, "y": -0.2},
            padding=["20dp", "8dp"],
            spacing="2dp",
        )
        top_row = MDBoxLayout(orientation="horizontal", size_hint=(1, None), height="44dp")

        main_lbl = MDLabel(
            text=main_text,
            halign="center",
            valign="middle",
            font_size="20sp",
            theme_text_color="Custom",
            text_color=[1, 1, 1, 1],
            size_hint=(1, 1),
        )
        top_row.add_widget(main_lbl)
        banner.add_widget(top_row)

        if sub_text:
            sub_lbl = MDLabel(
                text=sub_text,
                halign="left",
                font_size="14sp",
                theme_text_color="Custom",
                text_color=[1, 1, 1, 0.75],
                size_hint=(1, None),
                height="22dp",
            )
            banner.add_widget(sub_lbl)

        if self._task_layout:
            self._task_layout.add_widget(banner)

        # Slide up
        Animation(pos_hint={"x": 0, "y": 0}, duration=0.22).start(banner)
        Clock.schedule_once(lambda dt: self._next_task(banner), 1.6)

    def _next_task(self, banner=None):
        if banner and banner.parent:
            banner.parent.remove_widget(banner)
        self._show_task()

    # ── finish screen ─────────────────────────────────────────────────────────
    def _finish_screen(self):
        self.clear_widgets()
        root = FloatLayout()

        card = MDCard(
            orientation="vertical",
            size_hint=(0.88, None),
            height="260dp",
            radius=[28],
            elevation=14,
            md_bg_color=C_CARD,
            pos_hint={"center_x": 0.5, "center_y": 0.58},
            padding="24dp",
            spacing="16dp",
        )

        done_lbl = MDLabel(
            text="Тест завершён!",
            halign="center",
            bold=True,
            font_size="26sp",
            theme_text_color="Custom",
            text_color=[1, 1, 1, 1],
            size_hint=(1, None),
            height="44dp",
        )
        card.add_widget(done_lbl)

        correct_count = sum(1 for e in self.answers_log if e['is_correct'])
        total_pts = sum(e['points'] for e in self.answers_log)

        stat_lbl = MDLabel(
            text=f"Правильных ответов: {correct_count} / {len(self.answers_log)}\nОчков: {total_pts}",
            halign="center",
            font_size="17sp",
            theme_text_color="Custom",
            text_color=C_TEXT2,
            size_hint=(1, 1),
        )
        card.add_widget(stat_lbl)

        result_btn = MDRaisedButton(
            text="ПОСМОТРЕТЬ РЕЗУЛЬТАТ",
            font_size="15sp",
            size_hint=(1, None),
            height="52dp",
            md_bg_color=C_PURPLE,
            elevation=8,
            on_press=self._finish,
        )
        card.add_widget(result_btn)
        root.add_widget(card)
        self.add_widget(root)

    def _finish(self, *_):
        iq = calculate_iq(self.answers_log, self.difficulty)
        save_scores(self.answers_log, iq)
        self.manager.current = 'result'

    # ── public helpers ────────────────────────────────────────────────────────
    def restart_test(self):
        self._reset()
        self._generate()
        self._do_countdown = True
        self.on_enter()

    def set_difficulty(self, difficulty):
        self.difficulty = difficulty
        self._do_countdown = True
        self.on_enter()
