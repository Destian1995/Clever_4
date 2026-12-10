from math import ceil
from sqlite3 import Error
from time import monotonic

from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput

from database import practice_summary, save_session
from screens.components import (
    GOLD, MINT, MUTED, PINK, RAISED, SURFACE, TEXT,
    Meter, Page, button, card, label, row, stack,
)
from utils.cognition import ASSESSMENT, LEVEL_LABELS, PRACTICE, SKILLS, Session, explanation


class TestScreen(Page):
    mode = ASSESSMENT
    focus = None

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._event = None
        self._exit = None
        self._input = None
        self._phase = None

    def on_pre_enter(self, *_):
        recent = practice_summary()[1] if self.mode == PRACTICE else ()
        self.session = Session(self.mode, self.focus, recent)
        self._saved_session_id = None
        self._next_task()

    def on_pre_leave(self, *_):
        self._cancel_timer()
        self._blur_input()
        if self._exit:
            self._exit.dismiss()

    def _cancel_timer(self):
        if self._event is not None:
            self._event.cancel()
            self._event = None

    def _blur_input(self):
        if self._input is not None:
            self._input.focus = False
            self._input = None

    def _task_layout(self, footer):
        task = self.session.task
        mode = "КОНТРОЛЬНЫЙ ЗАМЕР" if self.mode == ASSESSMENT else "ТРЕНИРОВКА"
        completed = len(self.session.answers)
        body = self.layout(footer)
        body.add_widget(label(mode, 14, MINT, True))
        body.add_widget(label(SKILLS[task.skill].title, 28, bold=True))
        body.add_widget(label(
            f"Задание {completed + 1} из {self.session.length}  ·  {LEVEL_LABELS[task.level]}", 14, MUTED,
        ))
        body.add_widget(Meter(completed / self.session.length * 100))
        return body

    def _next_task(self):
        task = self.session.next_task()
        if task is None:
            self._finish()
        elif task.exposure or task.options:
            self._prepare()
        else:
            self._show_answer()

    def _prepare(self):
        self._phase = "ready"
        task = self.session.task
        if task.exposure:
            heading = "Приготовься запомнить"
            details = f"Цифры появятся на {task.exposure} сек. {task.prompt}"
            begin = self._memorize
        else:
            heading = task.prompt
            details = f"На выбор будет {task.seconds} сек."
            begin = self._show_answer
        body = self._task_layout(row(
            button("Выйти", self.confirm_exit),
            button("Показать", begin, True),
        ))
        body.add_widget(card(label(heading, 22, bold=True), label(details, 17, MUTED)))

    def _start_timer(self, seconds):
        self._cancel_timer()
        self._duration = seconds
        self._started = monotonic()
        self._timer_text.text = f"Осталось {seconds} сек."
        self._event = Clock.schedule_interval(self._tick, 0.1)

    def _tick(self, _dt):
        left = max(0, self._duration - (monotonic() - self._started))
        self._timer_text.text = f"Осталось {ceil(left)} сек."
        self._timer_meter.update(left / self._duration * 100)
        if left <= 0:
            if self._phase == "memory":
                self._show_answer()
            elif self._phase == "answer":
                self._submit(None)
            return False
        return True

    def _stimulus(self, body, prompt, stimulus="", options=None):
        content = card(label(prompt, 17, TEXT, True, "center"))
        if stimulus:
            content.add_widget(label(stimulus, 26, MINT, True, "center"))
        if options:
            content.add_widget(row(*(button(value, lambda answer=value: self._submit(answer), True)
                                     for value in options)))
        self._timer_text = label("", 14, GOLD, False, "center")
        self._timer_meter = Meter(100, GOLD)
        content.add_widget(self._timer_text)
        content.add_widget(self._timer_meter)
        body.add_widget(content)

    def _memorize(self):
        if self._phase != "ready":
            return
        self._phase = "memory"
        task = self.session.task
        body = self._task_layout(row(button("Выйти", self.confirm_exit)))
        self._stimulus(body, f"Запомни цифры. {task.prompt}", task.stimulus)
        self._start_timer(task.exposure)

    def _show_answer(self):
        self._phase = "answer"
        task = self.session.task
        body = self._task_layout(row(
            button("Выйти", self.confirm_exit),
            button("Пропустить", lambda: self._submit(None)),
        ))
        stimulus = "" if task.exposure or task.options else task.stimulus
        self._stimulus(body, task.prompt, stimulus, task.options)
        if not task.options:
            memory = task.skill == "memory"
            self._input = TextInput(
                multiline=False, input_type="text" if memory or task.skill == "math" else "number",
                font_size=sp(21), size_hint_y=None,
                height=dp(50), foreground_color=TEXT, hint_text_color=MUTED,
                cursor_color=MINT, background_color=RAISED, background_normal="", background_active="",
                padding=(dp(12), dp(12)), hint_text="Твой ответ",
            )
            self._input.bind(on_text_validate=lambda instance: self._submit(instance.text))
            body.add_widget(self._input)
            if memory:
                body.add_widget(label("Можно вводить цифры слитно или через пробелы.", 14, MUTED))
            submit = button("Ответить", self._submit_text, True)
            submit.disabled = True
            self._input.bind(text=lambda _, value: setattr(submit, "disabled", not value.strip()))
            body.add_widget(submit)
        self._start_timer(task.seconds)

    def _submit_text(self):
        if self._input is not None:
            self._submit(self._input.text)

    def _submit(self, response):
        if self._phase != "answer" or (response is not None and not response.strip()):
            return
        self._phase = "feedback"
        elapsed = monotonic() - self._started
        self._cancel_timer()
        self._blur_input()
        task = self.session.task
        result = self.session.submit(response, elapsed)
        if self.mode == ASSESSMENT:
            self._next_task()
            return
        final = len(self.session.answers) == self.session.length
        body = self.layout(row(
            button("Выйти", self.confirm_exit),
            button("Итоги" if final else "Следующее", self._next_task, True),
        ))
        body.add_widget(label("РАЗБОР ОТВЕТА", 14, MINT, True))
        caption = "Верно" if result.correct else "Время вышло" if elapsed >= task.seconds else (
            "Пропущено" if response is None else "Ошибка"
        )
        body.add_widget(label(caption, 28, MINT if result.correct else GOLD, True))
        feedback = card(
            label(SKILLS[task.skill].title, 15, MUTED),
            label(task.prompt, 17, bold=True),
            label(task.stimulus, 21, align="center"),
            label(f"Ответ: {task.answer}", 19, TEXT, True),
            label(explanation(task), 16, MUTED),
        )
        body.add_widget(feedback)
        body.add_widget(Meter(len(self.session.answers) / self.session.length * 100))

    def _finish(self):
        self._phase = "finished"
        if self._saved_session_id is None:
            try:
                self._saved_session_id = save_session(self.session)
            except Error:
                body = self.layout(row(button("Повторить сохранение", self._finish, True)))
                body.add_widget(label("Не удалось сохранить результат", 24, PINK, True))
                body.add_widget(label("Попробуй ещё раз. Ответы сохранены до выхода из этой сессии.", 16, MUTED))
                return
        if self.mode == ASSESSMENT:
            self.manager.get_screen("review").open(self._saved_session_id)
            return
        stats = self.manager.get_screen("result")
        stats.practice_result = self.session
        self.go("result")

    def confirm_exit(self):
        if self._exit is not None:
            return
        if self._input:
            self._input.focus = False
        content = stack(padding=12)
        content.add_widget(label("При выходе текущая сессия завершится без сохранения.", 16))
        content.add_widget(row(
            button("Продолжить", lambda: dialog.dismiss()),
            button("Выйти", lambda: self.go("menu"), danger=True),
        ))
        dialog = Popup(title="Выйти из сессии?", content=content, size_hint=(0.90, None),
                       height=dp(200), background_color=SURFACE)
        self._exit = dialog
        dialog.bind(on_dismiss=lambda *_: setattr(self, "_exit", None))
        dialog.open()

    def suspend(self):
        if self._phase not in ("memory", "answer"):
            return
        self._phase = "paused"
        self._cancel_timer()
        self._blur_input()
        if self._exit:
            self._exit.dismiss()
        body = self._task_layout(row(
            button("Выйти", self.confirm_exit),
            button("Продолжить", self._resume, True),
        ))
        body.add_widget(card(
            label("Сессия на паузе", 22, bold=True),
            label("После паузы появится новый пример того же уровня.", 16, MUTED),
        ))

    def _resume(self):
        if self._phase == "paused":
            self.session.discard_task()
            self._next_task()
