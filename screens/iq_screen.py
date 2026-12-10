from pathlib import Path

from kivy.metrics import dp, sp
from kivy.uix.image import Image
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

from screens.components import GOLD, MINT, MUTED, RAISED, SURFACE, TEXT, Meter, Page, button, card, label, row
from utils.iq_assessment import DOMAINS, QUESTIONS, ReasoningTest, age_reference, parse_age


DIAGRAM_DIR = Path(__file__).resolve().parents[1] / "assets" / "icar"


class IQScreen(Page):
    def on_pre_enter(self, *_):
        self._show_intro()

    def _show_intro(self):
        self.test = None
        begin = button("Начать тест", self._begin, True)
        begin.disabled = True
        body = self.layout(row(button("Главная", self.back), begin))
        body.add_widget(label("IQ-скрининг", 30, bold=True))
        body.add_widget(card(
            label("16 заданий ICAR-16", 20, bold=True),
            label("Словесное рассуждение, буквенные ряды, матрицы и поворот фигур.", 16, MUTED),
            label("Решай без подсказок и калькулятора. У теста нет таймера.", 15),
        ))
        self._age = TextInput(
            multiline=False, input_type="number", input_filter="int", size_hint_y=None,
            height=dp(49), font_size=sp(20), foreground_color=TEXT, hint_text_color=MUTED,
            background_normal="", background_active="", background_color=RAISED,
            padding=(dp(12), dp(12)), hint_text="Возраст в полных годах",
        )
        self._age.bind(text=lambda _, value: setattr(begin, "disabled", parse_age(value) is None))
        self._age.bind(on_text_validate=lambda *_: self._begin())
        body.add_widget(card(
            label("Возраст тестируемого", 19, bold=True),
            self._age,
            label("Возраст определяет группу сравнения. Возрастные данные доступны для 13–59 лет.", 14, MUTED),
        ))

    def _begin(self):
        age = parse_age(self._age.text)
        if age is not None:
            self._age.focus = False
            self.test = ReasoningTest(age)
            self._show_question()

    def back(self):
        if self.test is None or self.test.current is None:
            self.go("menu")
            return
        dialog = Popup(title="Выйти из IQ-скрининга?", size_hint=(0.9, None), height=dp(172),
                       background_color=SURFACE)

        def exit_test():
            dialog.dismiss()
            self.go("menu")

        dialog.content = card(
            label("Текущая попытка завершится без результата.", 15),
            row(button("Продолжить", dialog.dismiss), button("Выйти", exit_test, danger=True)),
        )
        dialog.open()

    def _show_question(self):
        question = self.test.current
        if question is None:
            self._show_result()
            return

        current = len(self.test.responses)
        body = self.layout(row(button("Выйти", self.back)))
        body.add_widget(label(DOMAINS[question.domain], 24, bold=True))
        body.add_widget(label(f"Задание {current + 1} из {len(QUESTIONS)}", 14, MUTED))
        body.add_widget(Meter(100 * current / len(QUESTIONS)))

        content = card(label(question.prompt, 19, bold=True))
        if question.diagram:
            path = str(DIAGRAM_DIR / question.diagram)
            diagram = Image(source=path, fit_mode="contain", size_hint_y=None)

            def fit(*_):
                width, height = diagram.texture_size
                diagram.height = min(dp(310), diagram.width * height / max(1, width))

            diagram.bind(width=fit, texture_size=fit)
            fit()
            content.add_widget(diagram)
            content.add_widget(button("Увеличить изображение", lambda: self._enlarge(path)))

        columns = 1 if any(len(option) > 14 for option in question.options) else 3
        for index in range(0, len(question.options), columns):
            content.add_widget(row(*(button(option, lambda value=option: self._choose(question, value))
                                     for option in question.options[index:index + columns])))
        body.add_widget(content)

    def _enlarge(self, path):
        preview = Image(source=path, fit_mode="contain", size_hint=(None, None), size=(dp(640), dp(460)))
        scroll = ScrollView(do_scroll_x=True, do_scroll_y=True)
        scroll.add_widget(preview)
        popup = Popup(title="Изображение · проведи для прокрутки", content=scroll, size_hint=(0.96, 0.9))
        popup.open()

    def _choose(self, question, option):
        if self.test.answer(question, option):
            self._show_question()

    def _show_result(self):
        scores = self.test.scores()
        total = sum(scores)
        result = age_reference(self.test.age, total)
        body = self.layout(row(button("Главная", self.back), button("Новый тест", self._show_intro)))
        body.add_widget(label("Результат ICAR-16", 30, bold=True))
        summary = card(
            label(f"{total} из {len(QUESTIONS)} верно", 26, MINT, True),
            label(f"Возраст: {self.test.age}", 15, MUTED),
        )
        if result is None:
            summary.add_widget(label("Для этого возраста данных для сравнения недостаточно.", 16, GOLD))
        else:
            summary.add_widget(label(f"≈ {result.approximate_score} на шкале IQ", 24, bold=True))
            summary.add_widget(label(
                f"Процентиль: {result.percentile:.1f}".replace(".", ",")
                + f"  ·  Группа: {result.group}  ·  {result.sample_size} участников", 15,
            ))
            summary.add_widget(label(
                "Ориентир пересчитан из результатов добровольцев SAPA. "
                "Для русской версии клинические возрастные нормы не установлены.", 14, MUTED,
            ))
        body.add_widget(summary)
        profile = card(label("Результаты по разделам", 20, bold=True))
        for domain, score in zip(DOMAINS, scores):
            profile.add_widget(label(f"{domain}  ·  {score} из 4", 15, MINT, True))
            profile.add_widget(Meter(score * 25))
        body.add_widget(profile)
